# Talking-Head Reel (Studio sub-project)

Production edit workflow for raw talking-head video into a finished
vertical reel: cover-first frame, anchored framing, tight silence-cut
pacing, overlays that never cover the face, and a voice that always
stays up front.

## Workflow

1. **Transcribe** — clean caption segments; extract hook, numbered
   concepts, stats. Correct ASR wording contextually where uncertain.
2. **Silence-cut** — trim pauses (small pads, merge short gaps),
   dialogue ~1.1x pitch-preserved, retime every overlay/caption/music
   cue to the trimmed timeline. Target 30-60s. No transition holds.
3. **Cover first frame** — branded cover holds ~2.4s with slow zoom and
   a loud signature sting, then dissolves smoothly into speech (no hard
   cut, speech carries through the dissolve). Frame 0 must match the
   cover so platforms pick it as the thumbnail.
4. **Anchored framing** — one fixed crop for the whole episode, face
   centered, constant size, never stretched/squashed (uniform scale
   only; preserve natural face proportions). If the source background
   drifts/reframes, warp frames back to the first frame's geometry,
   then apply the one fixed crop. No per-frame tracking, no background
   removal in production.
5. **Design system** — one locked palette + circle/frame design across
   the series (example: deep forest/emerald/sage/copper on warm ivory).
   Topic header with progress chip/dots, captions center-aligned at a
   fixed level with side margins, overlays one at a time above the
   head, never covering face/captions/each other, no text overflow
   (auto-fit + verify). Premium, grown-up; never childish/corporate.
   Render the main video in a single encode to avoid flash frames at
   joins; frame-check every cut.
6. **Audio hierarchy** — voice steady, ungated, never ducked; no breath
   gate. Music in three acts: loud signature on cover, subordinate bed
   under voice, outro lift/resolve. Offer music options auditioned
   under the real voice at final balance. No childish SFX.
7. **Cover/thumbnail** — same standard face asset and template every
   episode; only title/episode/subtitle change. No avatar badge.
8. **Deliver** — finished MP4 + standalone cover image + post pack
   (caption, hashtags, pinned comment, alt text, checklist). Fresh
   filename every re-render. Verify audibility, timing, transitions,
   and framing in the actual file before claiming ready.

## Optional editor package

If an editor handoff is needed: versioned project file, graphics as
alpha video clips (verify alpha on every clip), every element separate
and movable with exact timings, cover as first clip, music connected
from t=0. Bump the project filename every rebuild (caches serve stale
files otherwise).

## Layout

- `SKILL.md` — agent skill definition for AI assistants
- `templates/episode-brief.md` — per-episode intake/QA template
