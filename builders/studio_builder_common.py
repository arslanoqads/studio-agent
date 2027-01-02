#!/usr/bin/env python3
"""Shared Studio Agent builder core: gate/registry enforcement + HyperFrames render.

Contract (docs/WORKFLOW.md + docs/PROVIDER_CONTRACT.md):
- Project dir: project.json, scenes/scene-plan.json, scenes/render-manifest.json,
  assets/, reviews/scores.json ({"stage":"script","clarity":..,"comedy":..,
  "watchability":..,"source":"Gemini cold audit"}) or CLI score flags.
- Gate: script/animatic each >=7.0; final release each >6.0. Below gate the
  builder REFUSES (exit 2) unless --override "reason" is given; the override
  is logged to registry/builder-log.json and reviews/override.json.
- Fail registry: a title/text in registry/fail-log.json is never reprocessed
  (exit 3), override does not bypass this.
- Render manifest timeline shots: layers of type image {src} (full-span
  object-fit:cover, never a middle band), caption {text,speaker,color},
  title {text,sub}. audio_mix.tracks: [{src,start_seconds,gain_db,loop}].
  Asset src paths are relative to the project dir.
- Voices: cast only, zero pitch-shift/formant processing (builder never
  alters pitch; it only delays/gains supplied voice files).
- Output: renders/<fresh-name>.mp4 + reviews/render-QA.json + asset
  inventory; loudness normalized to -16 LUFS; scores logged to registry.
"""
import argparse, hashlib, html, json, os, re, shutil, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path

BUILDERS = Path(__file__).resolve().parent
STUDIO = BUILDERS.parent
HF_BIN = Path(os.environ.get("HYPERFRAMES_BIN", "hyperframes"))
GSAP = Path(os.environ.get("GSAP_PATH", "gsap.min.js"))
METRICS = ("clarity", "comedy", "watchability")
sys.path.insert(0, str(STUDIO))
from studio_pipeline import validate_scene_plan, validate_render_manifest  # noqa: E402
import studio_agent as sa  # noqa: E402


def die(code, payload):
    print(json.dumps(payload, indent=2, ensure_ascii=False)); raise SystemExit(code)


def registry_dir(args):
    p = Path(args.registry_dir).expanduser() if args.registry_dir else STUDIO / "registry"
    p.mkdir(parents=True, exist_ok=True); return p


def load_scores(project, args):
    if args.clarity is not None:
        return {"stage": args.stage, "source": "CLI",
                **{m: float(getattr(args, m)) for m in METRICS}}
    f = project / "reviews" / "scores.json"
    if f.exists():
        d = json.loads(f.read_text())
        d.setdefault("stage", args.stage); return d
    die(2, {"status": "REFUSED", "reason": "no scores: pass --clarity/--comedy/"
            "--watchability or provide reviews/scores.json (cold audit, never self-scored)"})


def enforce_gate(project, title, story_text, scores, args):
    reg = registry_dir(args)
    # fail registry first — override never bypasses
    fails = sa.load_list(reg / "fail-log.json")
    h, tn = sa.story_hash(title, story_text), sa.normalize(title)
    for e in fails:
        if e.get("hash") == h or sa.normalize(e.get("title", "")) == tn:
            die(3, {"status": "DO_NOT_REPROCESS", "title": title, "prior_failure": e})
    passed, rule, failing = sa.gate_verdict(scores["stage"], scores)
    verdict = {"title": title, "stage": scores["stage"], "rule": rule,
               "scores": {m: scores[m] for m in METRICS},
               "source": scores.get("source", "unspecified"),
               "verdict": "PASS" if passed else "FAIL", "failing_metrics": failing}
    if not passed and not args.override:
        die(2, {"status": "REFUSED_BELOW_GATE", **verdict,
                "hint": "fix/re-audit, or explicit --override \"reason\" (logged)"})
    if not passed:
        verdict["override_reason"] = args.override
        (project / "reviews").mkdir(exist_ok=True)
        (project / "reviews" / "override.json").write_text(json.dumps(
            {**verdict, "at": datetime.now(timezone.utc).isoformat()}, indent=2) + "\n")
    # log score + builder event to registry
    log = sa.load_list(reg / "score-log.json")
    log.append({"title": title, "hash": h, "stage": scores["stage"],
                "scores": verdict["scores"], "date": datetime.now().date().isoformat(),
                "builder": args.builder_name, "override": args.override or None})
    sa.save_list(reg / "score-log.json", log)
    blog = sa.load_list(reg / "builder-log.json")
    blog.append({**verdict, "builder": args.builder_name,
                 "at": datetime.now(timezone.utc).isoformat()})
    sa.save_list(reg / "builder-log.json", blog)
    return verdict


CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{overflow:hidden;background:#10201c;font-family:'Noto Sans Display',system-ui,sans-serif}
#root{position:relative;overflow:hidden;background:#f7ead2}
.shot{position:absolute;inset:0;overflow:hidden}
.shot img{width:100%;height:100%;object-fit:cover;display:block;will-change:transform}
.cap{position:absolute;left:4%;right:4%;bottom:6%;background:rgba(255,246,230,.97);color:#2e2118;
 border-radius:28px;padding:22px 30px;font-weight:800;line-height:1.18;text-align:center;
 box-shadow:0 10px 30px rgba(60,35,10,.35);z-index:26}
.chip{display:inline-block;min-height:44px;line-height:1.5;vertical-align:middle;font-weight:900;letter-spacing:.1em;color:#fff;
 border-radius:999px;padding:5px 14px;margin-right:12px}
.titlecard{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;
 justify-content:center;background:linear-gradient(160deg,#0a2e2a,#123f36 60%,#1d5a4a);color:#f7ead2;
 text-align:center;padding:8% 20%;z-index:20}
.titlecard h1{font-weight:900;line-height:1.12}
.titlecard p{color:#9fd8cf;font-weight:700;margin-top:3%}
.bubble{position:absolute;right:4%;bottom:4%;border-radius:50%;object-fit:cover;
 border:6px solid #d9a45a;z-index:27;box-shadow:0 12px 32px rgba(0,0,0,.4)}
.ribbon{position:absolute;left:0;right:0;bottom:0;background:rgba(10,46,42,.92);color:#f7ead2;
 text-align:center;font-weight:800;padding:14px 20px;z-index:28}
"""


def audit_checks(project, manifest, title, builder_name):
    """2027-01-02 reel audit finetune. Returns (errors, warnings, info).
    Catches: wrong intro title (Story69 v1 'More Human'), attribution
    voice/visual gender mismatch + duplicate character (Story69 Ori/Yue),
    hook delayed >2s, missing cover-first frame, tiny speaker pill."""
    errs, warns = [], []
    tl = sorted(manifest.get("timeline", []), key=lambda x: x["start_seconds"])
    caps = [(sh["start_seconds"], l) for sh in tl for l in sh["layers"] if l.get("type") == "caption"]
    def norm(x):
        x = re.sub(r"[^a-z0-9]", "", str(x).lower().replace("(builder sample)", ""))
        return x[3:] if x.startswith("the") else x
    # intro/title must match project title
    intro = manifest.get("intro", {})
    for cand in [intro.get("title")] + [l.get("text") for sh in tl if sh["start_seconds"] < 2
                                        for l in sh["layers"] if l.get("type") == "title"]:
        if cand and norm(cand) not in norm(title) and norm(title) not in norm(cand):
            errs.append(f"intro/title '{cand}' does not match project title '{title}'")
    if builder_name == "reel_builder":
        if not tl or tl[0]["start_seconds"] > 0.05 or not any(l.get("type") == "image" for l in tl[0]["layers"]):
            errs.append("cover-first: first shot must start at 0s with a full-span image (cover = first frame)")
        if not manifest.get("cover_first_frame"):
            warns.append("cover_first_frame not declared in manifest; verify first frame is the cover")
        if caps and caps[0][0] > 2.0:
            errs.append(f"hook: first caption at {caps[0][0]:.2f}s > 2.0s")
        voices = [t for t in manifest.get("audio_mix", {}).get("tracks", []) if not t.get("loop")]
        if voices and min(t.get("start_seconds", 0) for t in voices) > 2.0:
            errs.append("hook: first voice track starts >2.0s")
        for _, l in caps:
            if not l.get("speaker"):
                errs.append(f"caption missing speaker pill: {l.get('text','')[:40]}")
        # attribution manifest required
        af = project / "reviews" / "attribution.json"
        if caps and not af.exists():
            errs.append("reviews/attribution.json required: per speaker {voice_gender, visual_gender, visual_id, voice}")
        elif caps:
            att = json.loads(af.read_text())
            seen_visual = {}
            for sp in sorted({l["speaker"] for _, l in caps}):
                e = att.get(sp) or att.get(sp.upper()) or att.get(sp.title())
                if not e:
                    errs.append(f"attribution missing speaker {sp}"); continue
                if e.get("voice_gender") != e.get("visual_gender"):
                    errs.append(f"attribution gender mismatch {sp}: voice {e.get('voice_gender')} vs visual {e.get('visual_gender')}")
                vid = e.get("visual_id")
                if vid and vid in seen_visual and seen_visual[vid] != sp:
                    errs.append(f"duplicate character: {sp} and {seen_visual[vid]} share visual_id '{vid}'")
                if vid: seen_visual[vid] = sp
        pj = json.loads((project / "project.json").read_text())
        irony = pj.get("irony_one_sentence", "")
        if not irony:
            warns.append("project.json irony_one_sentence missing (one simple sentence or it fails)")
        elif len(irony) > 160 or irony.count(".") > 1:
            warns.append("irony_one_sentence looks like more than one sentence")
    warns.append("MANUAL: contact-sheet check duplicate characters / speaker mouth+expression / pill readable at phone size")
    info = {"first_caption_seconds": caps[0][0] if caps else None,
            "speakers": sorted({l.get("speaker") for _, l in caps if l.get("speaker")}),
            "pill_font_px_at_1080": 34, "loudness_target_lufs": -16}
    return errs, warns, info


def build_html(manifest, assets_dir, project):
    W, H = manifest["canvas"]["width"], manifest["canvas"]["height"]
    total = max(s["end_seconds"] for s in manifest["timeline"])
    scale = W / 1080.0
    el, tl = [], []
    for i, shot in enumerate(manifest["timeline"]):
        st, dur = shot["start_seconds"], shot["end_seconds"] - shot["start_seconds"]
        for j, layer in enumerate(shot["layers"]):
            lid = f"s{i}l{j}"
            t = layer.get("type", "image")
            if t == "image":
                src = Path(layer["src"]); dst = assets_dir / f"{lid}{src.suffix}"
                shutil.copy(project / src, dst)
                el.append(f'<div class="shot clip" data-start="{st:.3f}" data-duration="{dur:.3f}">'
                          f'<img id="{lid}" src="assets/{dst.name}"></div>')
                zoom = layer.get("zoom", 1.08)
                px, py = layer.get("pan_x", 0), layer.get("pan_y", 0)
                tl.append(f'tl.fromTo("#{lid}",{{scale:1.02,x:{-px},y:{-py}}},'
                          f'{{scale:{zoom},x:{px},y:{py},duration:{dur:.3f},'
                          f'ease:"sine.out"}},{st:.3f});')
            elif t == "caption":
                chip = (f'<span class="chip" style="background:{layer.get("color","#0d7a6e")};'
                        f'font-size:{int(34*scale)}px">{html.escape(layer["speaker"])}</span>'
                        if layer.get("speaker") else "")
                el.append(f'<div class="cap clip" id="{lid}" data-start="{st:.3f}" '
                          f'data-duration="{dur:.3f}" style="font-size:{int(54*scale)}px">'
                          f'{chip}{html.escape(layer["text"])}</div>')
                tl.append(f'tl.fromTo("#{lid}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:.25,'
                          f'ease:"back.out(1.7)"}},{st:.3f});')
            elif t == "title":
                el.append(f'<div class="titlecard clip" id="{lid}" data-start="{st:.3f}" '
                          f'data-duration="{dur:.3f}"><h1 style="font-size:{int(84*scale)}px">'
                          f'{html.escape(layer["text"])}</h1>'
                          + (f'<p style="font-size:{int(42*scale)}px">{html.escape(layer["sub"])}</p>'
                             if layer.get("sub") else "") + "</div>")
                tl.append(f'tl.fromTo("#{lid} h1",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.4,'
                          f'ease:"power3.out"}},{st:.3f});')
            elif t == "bubble":
                src = Path(layer["src"]); dst = assets_dir / f"{lid}{src.suffix}"
                shutil.copy(project / src, dst)
                d = int(layer.get("diameter", 300) * scale)
                el.append(f'<img class="bubble clip" id="{lid}" src="assets/{dst.name}" '
                          f'data-start="{st:.3f}" data-duration="{dur:.3f}" '
                          f'style="width:{d}px;height:{d}px">')
            elif t == "ribbon":
                el.append(f'<div class="ribbon clip" id="{lid}" data-start="{st:.3f}" '
                          f'data-duration="{dur:.3f}" style="font-size:{int(38*scale)}px">'
                          f'{html.escape(layer["text"])}</div>')
    return f"""<!doctype html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width={W}, height={H}"><script src="assets/gsap.min.js"></script>
<style>{CSS}html,body{{width:{W}px;height:{H}px}}#root{{width:{W}px;height:{H}px}}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{''.join(el)}
<audio id="mix" class="clip" data-start="0" data-duration="{total:.3f}" src="assets/mix.wav"></audio>
</div><script>
window.__timelines=window.__timelines||{{}};
const tl=gsap.timeline({{paused:true}});
{chr(10).join(tl)}
window.__timelines["main"]=tl; tl.seek(0);
</script></body></html>""", total


def premix(manifest, project, assets_dir, total):
    tracks = manifest.get("audio_mix", {}).get("tracks", [])
    if not tracks:
        die(2, {"status": "REFUSED", "reason": "manifest audio_mix.tracks empty; "
                "a silent export is a provider failure"})
    inputs, fc, labels = [], "", []
    for idx, tr in enumerate(tracks):
        src = project / tr["src"]
        if not src.exists():
            die(2, {"status": "REFUSED", "reason": f"missing audio asset {tr['src']}"})
        inputs += ["-i", str(src)]
        chain = f"[{idx}:a]"
        if tr.get("loop"):
            chain += "aloop=loop=-1:size=2e9,"
        chain += f"atrim=0:{total:.2f},adelay={int(tr.get('start_seconds',0)*1000)}:all=1"
        if tr.get("gain_db"):
            chain += f",volume={tr['gain_db']}dB"
        fc += f"{chain}[a{idx}];"; labels.append(f"[a{idx}]")
    fc += (f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:normalize=0,"
           f"apad=whole_dur={total:.2f},atrim=0:{total:.2f}[mix]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc,
                    "-map", "[mix]", "-ar", "48000", str(assets_dir / "mix.wav")], check=True)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def loudness(path):
    err = subprocess.run(["ffmpeg", "-i", str(path), "-af",
                          "loudnorm=I=-16:TP=-4:LRA=7:print_format=json", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*input_i[^{}]*\}", err)
    return json.loads(m.group(0)) if m else {}


def render(project, manifest, args, out_name):
    work = project / "renders" / f".hf-{args.builder_name}"
    assets = work / "assets"
    if work.exists():
        shutil.rmtree(work)
    assets.mkdir(parents=True)
    shutil.copy(GSAP, assets / "gsap.min.js")
    html_text, total = build_html(manifest, assets, project)
    premix(manifest, project, assets, total)
    (work / "index.html").write_text(html_text)
    (work / "hyperframes.json").write_text(json.dumps(
        {"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
         "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
         "paths": {"blocks": "compositions", "components": "compositions/components",
                   "assets": "assets"}}))
    (work / "meta.json").write_text(json.dumps({"id": out_name, "name": out_name}))
    env = {**os.environ, "TMPDIR": os.environ.get("TMPDIR", "/tmp"),
           "HYPERFRAMES_CACHE_DIR": os.environ.get("HYPERFRAMES_CACHE_DIR", "/tmp/hyperframes-cache"),
           "HYPERFRAMES_EXTRACT_CACHE_DIR": str(work / ".hf-frames")}
    Path(env["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    chk = subprocess.run([str(HF_BIN), "check"], cwd=work, env=env,
                         capture_output=True, text=True)
    check_tail = (chk.stdout + chk.stderr).strip().splitlines()[-5:]
    raw = work / "render-raw.mp4"
    r = subprocess.run([str(HF_BIN), "render", "--output", str(raw)], cwd=work, env=env,
                       capture_output=True, text=True)
    if r.returncode != 0 or not raw.exists():
        die(1, {"status": "RENDER_FAILED", "check": check_tail,
                "stderr_tail": (r.stdout + r.stderr)[-800:]})
    meas = loudness(raw)
    ln = "loudnorm=I=-16:TP=-4:LRA=7"
    if meas:
        ln += (f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
               f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
               f":offset={meas['target_offset']}:linear=true")
    out = project / "renders" / f"{out_name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-c:v", "copy",
                    "-af", ln + ",aresample=48000", "-c:a", "aac", "-b:a", "192k",
                    str(out)], check=True)
    contact = project / "renders" / f"{out_name}-contact.jpg"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-vf",
                    f"fps=12/{total:.2f},scale=270:-2,tile=4x3", "-frames:v", "1",
                    str(contact)], check=True)
    final_meas = loudness(out)
    qa = {"file": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
          "probe": probe(out), "loudness_input_i_lufs": final_meas.get("input_i"),
          "loudness_ok": bool(final_meas.get("input_i")) and -17.5 <= float(final_meas["input_i"]) <= -14.5,
          "hyperframes_check_tail": check_tail, "contact_sheet": str(contact),
          "duration_seconds": total}
    (project / "reviews").mkdir(exist_ok=True)
    (project / "reviews" / "render-QA.json").write_text(json.dumps(qa, indent=2) + "\n")
    inv = [{"src": a.get("src"), "id": a.get("id")} for a in manifest.get("assets", [])]
    (project / "assets").mkdir(exist_ok=True)
    (project / "assets" / "asset-inventory.json").write_text(json.dumps(inv, indent=2) + "\n")
    return qa


def run(builder_name, default_canvas, min_dur, max_dur):
    ap = argparse.ArgumentParser(prog=builder_name, description=__doc__)
    ap.add_argument("project", help="project dir (project.json + scenes/ + assets/)")
    ap.add_argument("--out-name", default=None, help="fresh output basename (no .mp4)")
    ap.add_argument("--stage", choices=("script", "animatic", "final"), default="script")
    for m in METRICS:
        ap.add_argument(f"--{m}", type=float, default=None)
    ap.add_argument("--override", default=None,
                    help="explicit override reason for below-gate build (logged)")
    ap.add_argument("--registry-dir", default=None)
    ap.add_argument("--validate-only", action="store_true",
                    help="gate + validate checks only, no render")
    args = ap.parse_args()
    args.builder_name = builder_name
    project = Path(args.project).expanduser().resolve()
    pj = json.loads((project / "project.json").read_text())
    title = pj.get("title", project.name)
    story_file = project / pj.get("source_story", "input/story.txt")
    story_text = story_file.read_text() if story_file.exists() else ""
    scores = load_scores(project, args)
    verdict = enforce_gate(project, title, story_text, scores, args)
    errs = validate_scene_plan(project / "scenes/scene-plan.json")
    if errs:
        die(2, {"status": "REFUSED", "reason": "scene plan invalid", "errors": errs})
    manifest = json.loads((project / "scenes/render-manifest.json").read_text())
    aspect = manifest["canvas"].get("aspect_ratio")
    if builder_name == "reel_builder":
        if aspect != "9:16":
            die(2, {"status": "REFUSED", "reason": "reel canvas must be 9:16"})
        errs = validate_render_manifest(project / "scenes/render-manifest.json")
        if errs:
            die(2, {"status": "REFUSED", "reason": "render manifest invalid", "errors": errs})
    else:  # long-video: pipeline validator is 9:16-shaped; validate manually
        errs = []
        if aspect not in ("16:9", "9:16"):
            errs.append("long-video canvas aspect_ratio must be 16:9 or 9:16")
        if not manifest.get("timeline"):
            errs.append("timeline must contain at least one shot")
        for i, shot in enumerate(manifest.get("timeline", []), 1):
            for key in ("id", "start_seconds", "end_seconds", "layers", "transition"):
                if key not in shot:
                    errs.append(f"shot {i}: missing {key}")
            if shot.get("end_seconds", 0) <= shot.get("start_seconds", 0):
                errs.append(f"shot {i}: end_seconds must be greater than start_seconds")
            if not shot.get("layers"):
                errs.append(f"shot {i}: layers must contain at least one layer")
        for key in ("intro", "outro", "audio_mix", "delivery"):
            if key not in manifest:
                errs.append(f"manifest missing {key}")
        if errs:
            die(2, {"status": "REFUSED", "reason": "render manifest invalid", "errors": errs})
    total = max(s["end_seconds"] for s in manifest["timeline"])
    if not (min_dur <= total <= max_dur):
        die(2, {"status": "REFUSED", "reason":
                f"{builder_name} duration {total:.1f}s outside {min_dur}-{max_dur}s"})
    intro = manifest.get("intro", {})
    if builder_name == "reel_builder" and intro.get("duration_seconds", 0) > 2.0:
        die(2, {"status": "REFUSED", "reason": "intro must not delay hook >2s"})
    a_errs, a_warns, a_info = audit_checks(project, manifest, title, builder_name)
    if a_errs:
        die(2, {"status": "REFUSED_AUDIT_CHECKS", "errors": a_errs, "warnings": a_warns, "checks": a_info})
    if args.validate_only:
        print(json.dumps({"status": "VALIDATE_PASS", "gate": verdict,
                          "duration_seconds": total, "audit_warnings": a_warns,
                          "audit_checks": a_info}, indent=2)); return 0
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_name = args.out_name or f"{project.name}-{builder_name}-{stamp}"
    if (project / "renders" / f"{out_name}.mp4").exists():
        die(2, {"status": "REFUSED", "reason": "output exists; fresh filename required"})
    qa = render(project, manifest, args, out_name)
    print(json.dumps({"status": "BUILT", "builder": builder_name, "gate": verdict,
                      "output": qa["file"], "sha256": qa["sha256"],
                      "duration_seconds": qa["duration_seconds"],
                      "loudness_input_i_lufs": qa["loudness_input_i_lufs"],
                      "contact_sheet": qa["contact_sheet"],
                      "published": False}, indent=2))
    return 0
