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

## Self-fallback mode

If no external creative/review/render agent is available, the Studio Agent
executes the provider role itself using local image, audio, browser,
HyperFrames, and FFmpeg tools. Accounts and API keys are not prerequisites.

Static image scenes are permitted when motion assets are unavailable. They
must be full-span, deliberately cropped/cut, paced with micro-beats, and the
delivery must clearly disclose that the scene is a static-plate build.

Narration is mandatory when the script calls for it. The fallback order is:

1. Available voice/audio tool
2. Local system TTS
3. Any other installed speech engine
4. User-supplied recording, only when the first three cannot produce the
   required language or performance

The final file must never silently substitute silence for required speech.

Self-fallback must label provenance explicitly:

- script scores: `self_fallback_script_audit`
- video scores: `self_fallback_video_audit`
- generated assets: `self_fallback_image`, `self_fallback_audio`, or
  `self_fallback_renderer`

Self-fallback cannot waive any gate or release an uninspected render. It may
use static plates, but must not describe them as character animation. The
self-reviewer watches/listens to the actual file and is labeled as such; an
external reviewer may replace it later. Human taste remains the final release
decision.
