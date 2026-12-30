# Provider contract

Studio Agent is the director and orchestrator. A provider is the executor. The
provider can be an API integration, a headless browser agent, Muse, a local
renderer, or a human-assisted tool, but the handoff is always the same.

## Inputs

The provider receives the entire episode directory:

- `project.json`
- `input/story.txt`
- `characters/*.json` and reference photos/sheets
- `story/optimized.json`
- `scenes/scene-plan.json`
- `scenes/render-manifest.json`
- all files in `assets/`

The render manifest is authoritative for timing, composition, layer order,
captions, speaker identity, transitions, audio mix, and delivery.

## Required outputs

1. `renders/<fresh-version>.mp4` or WebM with real video and audio streams.
2. `assets/asset-inventory.json`, mapping every asset ID to its file,
   provenance, license/source, and QA status.
3. `reviews/render-QA.json`, containing duration, dimensions, audio presence,
   missing/overflowing layers, sync issues, and pass/fail.
4. A change log describing generated assets, unavailable assets, and deviations.

## Failure conditions

Return `FAIL`, not a substitute, for a still image or slideshow presented as
animation; a video with no meaningful audio; unsynchronized dialogue/captions;
identity drift; clipped captions or faces; placeholder or unlicensed assets;
or a render that was not inspected end-to-end.

The orchestrator may fix and resubmit once at the animatic stage. A final
failure goes through the fail registry and is not secretly reprocessed.
