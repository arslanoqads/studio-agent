# End-to-end workflow

Studio Agent is an orchestration contract, not a single model. Each provider
must read the current project artifacts and write the next artifact as JSON.
This makes API calls, Gemini browser sessions, local models, and human review
interchangeable.

## Run a project

```bash
python3 studio_agent.py new-project \
  --title "The Lost Remote" --text-file story.txt --projects-dir projects
```

The project contains the original story, character intake, story artifacts,
scene plan, assets, renders, and review history. The original story is never
overwritten.

The provider loop is:

1. Read `input/story.txt` and everything in `characters/`.
2. Run the fail-registry check before any creative work.
3. Produce `story/bible.json`, then improve it into `story/optimized.json`.
4. Run the director pre-production gates: spine, But/Therefore causality, hook
   contract, scope axe, and state continuity. Failures return to improvement.
5. Cold-score the optimized script. Log every attempt. Apply the ≥7 gate.
6. Produce `scenes/scene-plan.json` and shot specs from
   `templates/shot-spec.json`; every scene declares visual, duration,
   dialogue, audio, and optional SFX. Run `validate-scenes` before rendering.
7. Run the retention and comedy-timing passes before image generation.
8. Convert the shot specs into `scenes/render-manifest.json`. This is the
   portable handoff to Muse or any rendering agent. It must specify the 1080x1920
   canvas, exact shot times, layer order and placement, asset IDs, crop/scale,
   captions and speaker labels, transitions, voice/music/SFX tracks, ducking,
   intro/outro behavior, and delivery codec. Run `validate-render` before
   handing it off.
9. Generate or collect assets. For unknown spoken languages, set
   `audio_mode` to `user_supplied` and request one audio file per dialogue
   track/scene from the user; never synthesize a language the system cannot QA.
10. Render an animatic, audit it, fix once, and apply the animatic gate.
11. Render a polished cut, send it to a fresh zero-context reviewer twice,
   incorporate round-one fixes, and apply the final >6 gate.
12. Deliver the video, render manifest, asset inventory, and scores. Publishing
    always requires user approval.

Before delivery, the builder must also pass the character-wrapper and narration
hard gates in `skill/SKILL.md`: official or explicitly labelled temporary intro
and outro cards must appear as real full-frame timeline shots, and the final
file must contain verified story-specific narration. A technically valid audio
stream is insufficient if it is silent, placeholder, unrelated, or not synced
to the final captions.

The renderer must follow [`PROVIDER_CONTRACT.md`](PROVIDER_CONTRACT.md). A
static image with overlays, a silent export, or a technical MP4 containing
only a tone is not an acceptable animatic and must be reported as a provider
failure.

If no external agent is available, use the self-fallback path described in
[`skill/SKILL.md`](../skill/SKILL.md): the local agent performs the audits,
generates available assets, renders locally, and labels every score and asset
with fallback provenance. Narration must be generated or requested through the
fallback ladder; it must not be silently omitted. Static plates are allowed
when motion assets are unavailable, but must be disclosed. The gates do not
change, and human taste remains the final approval.

The repository does not pretend to implement image/video generation or browser
automation internally. Those are provider adapters. Their stable handoff is
the project directory and JSON contracts, so adding Gemini or another tool does
not change the quality rules.

## Render manifest requirements

The manifest is an instruction sheet, not a vague creative brief. Each timeline
shot should identify its exact time range and ordered layers. A layer should
include an asset ID and, when applicable, `x`, `y`, `width`, `height`, `crop`,
`opacity`, `caption`, `speaker`, and `animation`. Audio layers should identify
the file, start time, trim, gain, and whether they duck music. The renderer may
choose implementation details, but it must preserve the timing, composition,
dialogue sync, and delivery settings in the manifest.
