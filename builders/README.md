# Builders

Gate-enforced renderers for the Studio Agent workflow. They render supplied
assets only; image/video/voice generation is a provider step. Nothing is
published by these tools.

## Master builder

Character packs x render modes:

- `workplace` pack: cover-first frame, fixed intro/outro (intro title =
  project title, <=1.4s, hook <=2s), speaker pill, attribution required
  (voice gender = visual gender, distinct visual_id), one-sentence irony.
- `regional` pack: signature ribbon, cover hook first frame,
  `caption_language: local|english`, no series intro unless
  `series_intro: true`, attribution required when captions have speakers.
- `static` mode: full-span image plates with zoom/pan.
- `gemini-clips` mode: supplied clip files only; missing clip is refused,
  never faked.

```bash
python3 builders/master_builder.py --pack regional --mode static \
  --project builders/examples/regional-character-story --validate-only
python3 builders/master_builder.py --pack workplace --mode static \
  --project <project-dir> [--out-name fresh-name] [--override "reason"]
python3 builders/master_builder.py feedback --match <sha-prefix|title> \
  --from reviewer|producer --text "..." [--lesson "..."]
```

Gate: script/animatic scores each >=7.0, final each >6.0; no scores =
refused (builders never self-score); fail-registry entries cannot be
override-bypassed; overrides are logged. Renders archive hash/scores/gate
to `registry/archive.jsonl` and write `reviews/render-QA.json` plus a
contact sheet. Loudness target -16 LUFS. Voices are cast only, never
pitch-shifted.

Environment: `HYPERFRAMES_BIN` (default `hyperframes` on PATH),
`GSAP_PATH` (default `gsap.min.js`), `HYPERFRAMES_CACHE_DIR`.
Requires ffmpeg/ffprobe.

## Reel / long-video builders

```bash
python3 builders/reel_builder.py <project-dir> [--validate-only]
python3 builders/long_video_builder.py <project-dir> [--validate-only]
```

Reel: 9:16, intro >2s refused, full-span plates, narrow bottom ribbon.
Long: 16:9 or 9:16, pauses preserved, no reel tightening.

## Example fixture

`examples/regional-character-story/` is a validate-only fixture (generic
Kashmir uncle character, "Kaka"): project.json, story, attribution,
scores, scene plan and render manifest. Its asset files are placeholders;
replace them with real plates/voice/music before any render. No media was
built from this fixture.
