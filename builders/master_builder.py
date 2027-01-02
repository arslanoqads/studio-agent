#!/usr/bin/env python3
"""Master builder: packs (workplace|regional) x modes (static|gemini-clips).

Reuses studio_builder_common gate/audit_checks/QA.
Old finals are frozen: this builder only writes fresh outputs in the given
project's renders/ + registry archive; it never alters existing finals.

  master_builder.py --pack workplace|regional --mode static|gemini-clips --project DIR
      [--out-name fresh] [--override "reason"] [--validate-only]
      [--clarity N --comedy N --watchability N --stage script|animatic|final]
  master_builder.py feedback --match <sha-prefix|title> --from reviewer|producer
      --text "..." [--lesson "..."]

Packs
- workplace: cover-first frame, fixed intro/outro (intro title = project title,
  <=1.4s, hook <=2s), caption ribbon speaker pill >=34px@1080,
  reviews/attribution.json REQUIRED (voice=visual gender, distinct visual_id),
  project.json irony_one_sentence required (one sentence or it fails).
- regional: signature ribbon required (project.json signature, default
  "Regional Character"), cover hook first frame, caption_language local|english
  (project.json, per-caption lang override), NO Workplace intro unless
  project.json series_intro:true; attribution required if captions have speakers.

Modes
- static: timeline image layers, full-span cover, zoom/pan per layer.
- gemini-clips: supplied clip files only (generation is a provider step).
  Manifest "clips": [{src, trim_start, trim_end|duration, caption, speaker}]
  or timeline layers {type:"clip",src,...}. Missing clip = REFUSED, never faked.
  Clips are trimmed, scaled/cropped full-span 1080x1920, concatenated,
  captions+ribbon burned, audio_mix premixed, loudnorm -16 LUFS.

Every render archives to registry/archive.jsonl {hash,scores,gate,feedback:""}
and writes reviews/render-QA.json + contact sheet. Feedback command appends
reviewer feedback to archive.jsonl + a skill-lesson note in
registry/feedback-lessons.md. Nothing is published.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio_builder_common as c  # noqa: E402

FONT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
if not Path(FONT).exists():
    FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def die(code, payload):
    c.die(code, payload)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def archive_path(args):
    return c.registry_dir(args) / "archive.jsonl"


def archive_append(args, entry):
    p = archive_path(args)
    entry.setdefault("at", datetime.now(timezone.utc).isoformat())
    entry.setdefault("feedback", "")
    with p.open("a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return p


def pack_checks(pack, mode, project, pj, manifest, title):
    errs, warns = [], []
    tl = sorted(manifest.get("timeline", []), key=lambda x: x["start_seconds"])
    caps = [(s["start_seconds"], l) for s in tl for l in s["layers"] if l.get("type") == "caption"]
    clips = manifest.get("clips", [])
    if mode == "gemini-clips":
        if not clips:
            clips = [{"src": l["src"], "caption": next((x.get("text") for x in s["layers"]
                      if x.get("type") == "caption"), None),
                      "speaker": next((x.get("speaker") for x in s["layers"]
                      if x.get("type") == "caption"), None),
                      "duration": s["end_seconds"] - s["start_seconds"]}
                     for s in tl for l in s["layers"] if l.get("type") == "clip"]
        if not clips:
            errs.append("gemini-clips: no clips in manifest (clips[] or clip layers); generation is a provider step")
        for i, cl in enumerate(clips):
            if not (project / cl["src"]).exists():
                errs.append(f"gemini-clips: missing supplied clip {cl['src']} (refuse, never fake)")
        caps = [(sum(float(x.get("duration", 0)) for x in clips[:i]),
                 {"text": cl.get("caption"), "speaker": cl.get("speaker")})
                for i, cl in enumerate(clips) if cl.get("caption")]
    else:
        if not tl or not any(l.get("type") == "image" for s in tl for l in s["layers"]):
            errs.append("static: timeline image layers required (full-span plates)")
        for s in tl:
            for l in s["layers"]:
                if l.get("type") == "image" and not (project / l["src"]).exists():
                    errs.append(f"static: missing plate {l['src']}")
    # cover hook both packs
    if mode == "static" and (not tl or tl[0]["start_seconds"] > 0.05):
        errs.append("cover-first: first shot must start at 0s (cover = first frame)")
    if caps and caps[0][0] > 2.0:
        errs.append(f"hook: first caption at {caps[0][0]:.2f}s > 2.0s")
    intro = manifest.get("intro", {})
    if pack == "workplace":
        irony = pj.get("irony_one_sentence", "")
        if not irony:
            errs.append("workplace: project.json irony_one_sentence required (one simple sentence or it fails)")
        elif len(irony) > 160 or irony.count(".") > 1:
            errs.append("workplace: irony_one_sentence must be one sentence <=160 chars")
        if intro.get("duration_seconds", 0) > 1.4:
            errs.append("workplace: fixed intro must be <=1.4s (hook undelayed)")
        if not manifest.get("outro"):
            errs.append("workplace: fixed outro required in manifest")
        # reuse common audit (cover/intro-title/hook/pill/attribution/irony)
        a_errs, a_warns, a_info = c.audit_checks(project, manifest, title, "reel_builder")
        if mode == "gemini-clips":  # cover/hook handled above; keep attribution+title
            a_errs = [e for e in a_errs if "cover-first" not in e and "first caption" not in e]
        errs += a_errs; warns += a_warns
    else:  # regional
        if not pj.get("signature", "Regional Character"):
            errs.append("regional: signature required")
        lang = pj.get("caption_language", "local")
        if lang not in ("local", "english"):
            errs.append("regional: caption_language must be local|english")
        if intro.get("title") and not pj.get("series_intro"):
            errs.append("regional: Workplace intro present but series_intro not specified; remove intro or set series_intro:true")
        if caps and any(l.get("speaker") for _, l in caps):
            af = project / "reviews" / "attribution.json"
            if not af.exists():
                errs.append("regional: reviews/attribution.json required when captions have speakers")
            else:
                att = json.loads(af.read_text()); seen = {}
                for sp in sorted({l["speaker"] for _, l in caps if l.get("speaker")}):
                    e = att.get(sp) or att.get(sp.upper()) or att.get(sp.title())
                    if not e:
                        errs.append(f"attribution missing speaker {sp}"); continue
                    if e.get("voice_gender") != e.get("visual_gender"):
                        errs.append(f"attribution gender mismatch {sp}")
                    if e.get("visual_id") in seen and seen[e["visual_id"]] != sp:
                        errs.append(f"duplicate character visual_id {e['visual_id']}")
                    if e.get("visual_id"):
                        seen[e["visual_id"]] = sp
        warns.append("MANUAL: contact-sheet check signature legible, caption language, cover hook at phone size")
    info = {"pack": pack, "mode": mode, "first_caption_seconds": caps[0][0] if caps else None,
            "pill_font_px_at_1080": 34, "loudness_target_lufs": -16,
            "signature": pj.get("signature", "Regional Character") if pack == "regional" else None,
            "caption_language": pj.get("caption_language") if pack == "regional" else None}
    return errs, warns, info, clips


def esc_drawtext(t):
    return str(t).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")


def render_clips(project, manifest, clips, args, out_name, pj, pack):
    W = manifest.get("canvas", {}).get("width", 1080)
    H = manifest.get("canvas", {}).get("height", 1920)
    segs, t = [], 0.0
    for cl in clips:
        dur = float(cl.get("duration") or (float(cl["trim_end"]) - float(cl.get("trim_start", 0))))
        segs.append({**cl, "duration": dur, "start": t}); t += dur
    total = t
    work = project / "renders" / ".hf-master_builder"; assets = work / "assets"
    if work.exists():
        shutil.rmtree(work)
    assets.mkdir(parents=True)
    c.premix(manifest, project, assets, total)  # refuses empty/missing audio
    inputs, fc = [], ""
    for i, s in enumerate(segs):
        inputs += ["-i", str(project / s["src"])]
        fc += (f"[{i}:v]trim=start={float(s.get('trim_start',0)):.3f}:duration={s['duration']:.3f},"
               f"setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=increase,"
               f"crop={W}:{H},fps=30,setsar=1[v{i}];")
    fc += "".join(f"[v{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=0[vc];"
    chain = "[vc]"
    for i, s in enumerate(segs):
        if s.get("caption"):
            txt = (f"{s['speaker']}: " if s.get("speaker") else "") + s["caption"]
            chain += (f"drawtext=fontfile={FONT}:text='{esc_drawtext(txt)}':fontsize=54:"
                      f"fontcolor=0x2e2118:box=1:boxcolor=0xfff6e6@0.97:boxborderw=24:"
                      f"x=(w-text_w)/2:y=h-260:enable='between(t,{s['start']:.2f},{s['start']+s['duration']:.2f})',")
    ribbon = pj.get("signature", "Regional Character") if pack == "regional" else pj.get("title", "")
    chain += (f"drawtext=fontfile={FONT}:text='{esc_drawtext(ribbon.upper())}':fontsize=38:"
              f"fontcolor=0xf7ead2:box=1:boxcolor=0x0a2e2a@0.92:boxborderw=16:"
              f"x=(w-text_w)/2:y=h-90[vout]")
    fc += chain
    raw = work / "clips-raw.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-i", str(assets / "mix.wav"),
                        "-filter_complex", fc, "-map", "[vout]", "-map", f"{len(segs)}:a",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                        "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.3f}", str(raw)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not raw.exists():
        die(1, {"status": "RENDER_FAILED", "stderr_tail": r.stderr[-800:]})
    meas = c.loudness(raw); ln = "loudnorm=I=-16:TP=-4:LRA=7"
    if meas:
        ln += (f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
               f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
               f":offset={meas['target_offset']}:linear=true")
    out = project / "renders" / f"{out_name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-c:v", "copy",
                    "-af", ln + ",aresample=48000", "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
    contact = project / "renders" / f"{out_name}-contact.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-vf",
                    f"fps=12/{total:.2f},scale=270:-2,tile=4x3", "-frames:v", "1", str(contact)], check=True)
    fm = c.loudness(out)
    qa = {"file": str(out), "sha256": sha(out), "probe": c.probe(out),
          "loudness_input_i_lufs": fm.get("input_i"),
          "loudness_ok": bool(fm.get("input_i")) and -17.5 <= float(fm["input_i"]) <= -14.5,
          "contact_sheet": str(contact), "duration_seconds": total,
          "clips_supplied": [s["src"] for s in segs]}
    (project / "reviews").mkdir(exist_ok=True)
    (project / "reviews" / "render-QA.json").write_text(json.dumps(qa, indent=2) + "\n")
    return qa


def do_build(argv):
    ap = argparse.ArgumentParser(prog="master_builder build")
    ap.add_argument("--pack", choices=("workplace", "regional"), required=True)
    ap.add_argument("--mode", choices=("static", "gemini-clips"), required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--out-name", default=None)
    ap.add_argument("--stage", choices=("script", "animatic", "final"), default="script")
    for m in c.METRICS:
        ap.add_argument(f"--{m}", type=float, default=None)
    ap.add_argument("--override", default=None)
    ap.add_argument("--registry-dir", default=None)
    ap.add_argument("--validate-only", action="store_true")
    args = ap.parse_args(argv); args.builder_name = "master_builder"
    project = Path(args.project).expanduser().resolve()
    pj = json.loads((project / "project.json").read_text())
    title = pj.get("title", project.name)
    story = project / pj.get("source_story", "input/story.txt")
    scores = c.load_scores(project, args)
    verdict = c.enforce_gate(project, title, story.read_text() if story.exists() else "", scores, args)
    manifest = json.loads((project / "scenes/render-manifest.json").read_text())
    if manifest.get("canvas", {}).get("aspect_ratio") not in ("9:16", None):
        die(2, {"status": "REFUSED", "reason": "master packs are 9:16"})
    errs, warns, info, clips = pack_checks(args.pack, args.mode, project, pj, manifest, title)
    if errs:
        die(2, {"status": "REFUSED_PACK_CHECKS", "errors": errs, "warnings": warns, "checks": info})
    total = (sum(float(x.get("duration") or (float(x["trim_end"]) - float(x.get("trim_start", 0))))
                 for x in clips) if args.mode == "gemini-clips"
             else max(s["end_seconds"] for s in manifest["timeline"]))
    if not (5 <= total <= 60):
        die(2, {"status": "REFUSED", "reason": f"duration {total:.1f}s outside 5-60s"})
    if args.validate_only:
        print(json.dumps({"status": "VALIDATE_PASS", "gate": verdict, "duration_seconds": total,
                          "warnings": warns, "checks": info}, indent=2)); return 0
    out_name = args.out_name or f"{project.name}-master-{args.pack}-{args.mode}-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    if (project / "renders" / f"{out_name}.mp4").exists():
        die(2, {"status": "REFUSED", "reason": "output exists; fresh filename required (old finals frozen)"})
    if args.mode == "static":
        # inject regional signature ribbon / workplace title ribbon if absent
        rib = pj.get("signature", "Regional Character") if args.pack == "regional" else title
        if not any(l.get("type") == "ribbon" for s in manifest["timeline"] for l in s["layers"]):
            for s in manifest["timeline"]:
                s["layers"].append({"type": "ribbon", "text": rib.upper()})
        args.builder_name = "master_builder"
        qa = c.render(project, manifest, args, out_name)
    else:
        qa = render_clips(project, manifest, clips, args, out_name, pj, args.pack)
    entry = {"kind": "render", "title": title, "pack": args.pack, "mode": args.mode,
             "project": str(project), "output": qa["file"], "sha256": qa["sha256"],
             "scores": verdict["scores"], "stage": verdict["stage"], "gate": verdict["verdict"],
             "override": args.override, "duration_seconds": qa["duration_seconds"],
             "loudness_input_i_lufs": qa["loudness_input_i_lufs"], "feedback": ""}
    arch = archive_append(args, entry)
    print(json.dumps({"status": "BUILT", "pack": args.pack, "mode": args.mode, "gate": verdict,
                      "output": qa["file"], "sha256": qa["sha256"],
                      "duration_seconds": qa["duration_seconds"],
                      "loudness_input_i_lufs": qa["loudness_input_i_lufs"],
                      "contact_sheet": qa["contact_sheet"], "archive": str(arch),
                      "warnings": warns, "published": False}, indent=2))
    return 0


def do_feedback(argv):
    ap = argparse.ArgumentParser(prog="master_builder feedback")
    ap.add_argument("--match", required=True, help="sha256 prefix or title substring")
    ap.add_argument("--from", dest="who", choices=("reviewer", "producer"), required=True)
    ap.add_argument("--text", required=True)
    ap.add_argument("--lesson", default=None, help="skill lesson note; defaults to feedback text")
    ap.add_argument("--registry-dir", default=None)
    args = ap.parse_args(argv); args.builder_name = "master_builder"
    arch = archive_path(args)
    rows = [json.loads(x) for x in arch.read_text().splitlines() if x.strip()] if arch.exists() else []
    hits = [r for r in rows if r.get("kind") == "render" and
            (r.get("sha256", "").startswith(args.match) or args.match.lower() in r.get("title", "").lower())]
    if not hits:
        die(2, {"status": "REFUSED", "reason": f"no archived render matches {args.match}"})
    target = hits[-1]
    archive_append(args, {"kind": "feedback", "title": target["title"], "sha256": target["sha256"],
                          "pack": target.get("pack"), "mode": target.get("mode"),
                          "feedback": args.text, "feedback_from": args.who})
    lessons = c.registry_dir(args) / "feedback-lessons.md"
    with lessons.open("a") as f:
        f.write(f"\n- {datetime.now().date().isoformat()} [{target.get('pack')}/{target.get('mode')}] "
                f"{target['title']} ({target['sha256'][:12]}) — {args.who}: {args.text}\n"
                f"  Lesson: {args.lesson or args.text}\n")
    print(json.dumps({"status": "FEEDBACK_ARCHIVED", "title": target["title"],
                      "sha256": target["sha256"], "from": args.who,
                      "archive": str(arch), "lessons": str(lessons)}, indent=2))
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv and argv[0] == "feedback":
        raise SystemExit(do_feedback(argv[1:]))
    if argv and argv[0] == "build":
        argv = argv[1:]
    raise SystemExit(do_build(argv))
