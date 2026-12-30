---
name: talking-head-reel
description: Edit a raw talking-head video into a production-ready vertical reel with cover-first frame, anchored fixed crop, silence-cut pacing, face-safe overlays, and voice-up-front audio. Use whenever a raw talking-head video needs a reel edit, cover, overlay style, music, or post pack.
---

# Talking-Head Reel

## Workflow
1. Transcribe; clean captions; extract hook + numbered concepts + stats.
2. Silence-cut dialogue (pads ~0.05/0.07s, merge gap ~0.16s), ~1.12x
   pitch-preserved; retime all overlays/captions/music to the trimmed
   timeline. Target 30-60s, no transition holds.
3. First frame = cover: branded cover ~2.4s slow zoom with loud
   signature music, smooth dissolve into speech, no hard cut. Verify
   frame 0 matches the cover.
4. Render finished MP4; fresh filename on re-renders. Deliver cover
   image + post pack (caption, hashtags, pinned comment, alt text).

## Framing (non-negotiable)
- Face centered, constant size, never stretched/compressed; uniform
  scale only, preserve natural proportions.
- ONE fixed crop anchored to the first frame; no tracking/drift crop.
  Counteract source background drift by warping to first-frame
  geometry, then crop once. Verify a background landmark stays at the
  same pixels across the episode.
- Keep the original background; no background removal in production.

## Design
- One locked series palette/design; premium and grown-up, never
  childish, corporate, or tutorial-like. Show style samples as
  overlays on real footage before building a new style.
- Topic header + progress chip/dots; captions center-aligned, fixed
  level, side margins, slide in/out, keyword highlights.
- Overlays one at a time, never covering face/captions/each other;
  auto-fit text, zero overflow, verified before render.
- Single-encode main video; frame-check joins for flash frames.
- Subtle watermark only; no placeholder text, real content only.

## Audio
- Voice steady and up front: no breath gate, no voice ducking, music
  never affects voice level. Presence EQ, gentle compression, limiter;
  target ~-14 to -16 LUFS.
- Music three acts: loud signature sting on cover, subordinate bed
  under voice, outro lift/resolve with fade. Audition options under
  the real voice. No childish sound effects.

## Cover
- Same standard face asset + template every episode; only
  title/episode/subtitle change. No avatar badge. Frame-check face
  centering and title fit before delivery.
