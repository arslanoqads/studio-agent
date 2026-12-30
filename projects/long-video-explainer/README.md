# Long Video Explainer (Studio sub-project)

Audio-first long-form explainer workflow: supplied narration/lecture audio
becomes a taught topic video with the presenter in a bubble, step-by-step
reveals synced to speech, and pauses left in so viewers can digest.

This is the opposite lane from short-form reels. Comprehension governs
every cut; reel pacing (silence-cutting, speed-ups) is never applied here.

## Workflow

1. **Classify the lane** — explainer, not reel. One topic, taught from
   supplied audio. Name one owner/build so two lanes never produce
   competing cuts of the same audio.
2. **Transcribe + chapter** — transcript becomes title, hook question,
   agenda, numbered chapters, diagram slides, one big-stat/table slide
   where the topic earns it, closing question. Flag low-confidence
   transcribed terms instead of presenting guesses as settled captions.
3. **Digestible pacing** — preserve natural pauses; never tighten toward
   a runtime target. Reveal each visual element in sync with the words
   that introduce it; hold completed diagrams long enough to read.
4. **Locked template** — consistent series skeleton and visual identity
   (your own look, not a clone of a reference product). Presenter in a
   clear circular bubble that never covers text/diagrams. Audio-only
   input = still image, no lip movement — say so plainly.
5. **Voice hierarchy** — voice steady and up front; music bed subordinate,
   never competing, never ducking the voice.
6. **Verify every slide** — sample frames across every scene: no text
   overflow, no overlaps, captions legible and unduplicated, watermark
   fully visible. Play through at speaking speed; each reveal must land
   with its spoken cue.
7. **Deliver** — fresh filename every re-render (no cached old cuts);
   one version of record; confirm receipt against the file hash.

## Quality gate

Same Studio rule: cold-viewer audit before release. For explainers score
**Clarity / Retention / Watchability**; a viewer at half-attention must
be able to follow each chapter without rewinding. Confusion beats are
failures even if the slides look polished.

## Layout

- `SKILL.md` — agent skill definition for AI assistants
- `templates/episode-outline.md` — chapter/slide planning template
