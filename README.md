# Studio Agent

 A character-customizable short-form video workflow with a hard quality gate.
Give it character prompts or photos plus a short story/screenplay. It improves
the story (funny, irony, second turn), cold-scores it, and only builds what
clears the bar.

## The gate

Every stage is scored by a cold viewer (an LLM briefed zero-context,
half-attention, like a scroller who has never seen your channel) on three
metrics: **Clarity, Comedy, Watchability**.

1. **Intake** — character prompts/photos lock into a character bible +
   reference sheet per series instance. Story/screenplay intake.
2. **Fail registry first** — a previously failed story is refused with its
   old scores, even if retitled. No reprocessing, ever.
3. **Improve + score loop** (max 3 rewrite passes) — build only when the
   script cold audit predicts **≥7.0 on all three**, then an animatic
   (rough timed cut) audit **≥7.0 on all three** before polish.
4. **Build** — full-span/full-bleed plates, hook legible inside 1–2s,
   micro-beats/reaction cuts at least every 2.5s, end on the punchline.
   Static scenes via an image model; one master image with multiple beat
   areas, pan/crop per shot, characters preserved via reference sheets.
   Voices are cast (distinct natural voices, directed performance,
   auditioned first) — never pitch-shifted. Intro/outro brand moments
   must not clip/delay the hook or end in dead air.
5. **Feedback loop** — finished cut gets a cold audit, feedback is
   incorporated, rebuilt, audited again (fresh zero-context each round).
6. **Release rule** — final scores **all >6** to release. Any metric ≤6:
   fail-logged with scores, never reprocessed.

## Lessons baked in

- Clarity is easy; **comedy is the wall**. Familiar premises cap comedy.
- Script scores overpredict finished cuts: still plates + UI cards + TTS
  cost real points. Log predicted vs actual every time.
- No narrator crutch — show the gag. Causal chain on screen. Stakes and
  claim in the first 2 seconds. One UI card at a time.
- Pacing must be digestible: pauses so viewers can process, not just fast.
  Digestible is not dead: empty stretches and slow zooms still kill it.

### Field test, 2026-12-30 ("Everyone Sent Their AI", test override)

A below-gate script (6.4 / 6.8 / 7.1) was built anyway to measure lift.
It did not lift: v1 finished 6.1 / 3.8 / 4.4 (UI clutter, flat TTS,
static crowd, too quick to process). Slowing down + adding intro/outro
lifted v2 to 7.6 / 5.4 / 5.2, but pitch-shifted robot voices read as
"chipmunk" and flattened the punchline (voice audit 6 / 3 / 4). v3
recast natural voices and retimed the cut to fit them: 6 / 4 / 3.5 —
chipmunk gone, but generic under-directed TTS and slow pans on stills
still capped it. Rules that came out of it:

- **The gate works.** Execution subtracts; it does not rescue a
  below-bar script. Overrides are for measuring, not releasing.
- **Still plates cap comedy** (~4–5.4 across three cuts here, whatever
  the script/voices). Animated plates and character motion are the
  lever; a stills-only build has a known ceiling — say so up front.
- **Voices: cast, direct, audition.** Never pitch-shift or formant-
  process a voice to make it distinct — that is the chipmunk failure.
  A robot character: slightly above neutral, warm and rounded, measured
  pace, micro-pause before the tag line, earnest polite sincerity with
  deadpan/dry confidence, same voice every line, its own POV/payoff.
  Natural-but-generic TTS is not enough either. Retime the cut to fit
  natural line lengths; never squeeze voices to fit timing. Sync
  voice, caption, and speaker label exactly.
- **Hook/intro/outro:** brand moments are fine, but the gag must land
  inside 1–2s, logos never clip, and the outro should sting/loop back
  into the gag — never dead air or trailing black.
- **Editing:** micro-beats and reaction cuts over slow pans/zooms;
  one clean UI card at a time; labels legible.
- **Audit variance** between cold audits runs ~±0.5–1.0. Judge the
  trend across rounds, not a single generous score.

## CLI

```bash
python3 studio_agent.py check --title "My Story"
python3 studio_agent.py gate --stage script --clarity 7 --comedy 7 --watchability 7
python3 studio_agent.py log-score --title "My Story" --stage final --clarity 7 --comedy 6.5 --watchability 7
python3 studio_agent.py log-fail --title "My Story" --clarity 7 --comedy 5 --watchability 6
python3 studio_agent.py list-fails
python3 studio_agent.py new-project --title "My Story" --text-file story.txt
python3 studio_agent.py validate-scenes projects/my-story/scenes/scene-plan.json
python3 studio_agent.py validate-render projects/my-story/scenes/render-manifest.json
```

## Sub-projects

The studio also holds the two sibling production workflows, each with
its own README, agent skill, and templates:

- [`projects/long-video-explainer/`](projects/long-video-explainer/) —
  audio-first long-form explainer: presenter bubble, digestible pauses,
  step-by-step reveals synced to speech. The opposite lane from reels;
  comprehension governs every cut.
- [`projects/talking-head-reel/`](projects/talking-head-reel/) —
  raw talking-head video to finished vertical reel: cover-first frame,
  anchored fixed crop, silence-cut pacing, face-safe overlays,
  voice-up-front three-act music.

`new-project` creates the episode workspace used by the end-to-end workflow.
See [`docs/WORKFLOW.md`](docs/WORKFLOW.md) and
[`docs/PROVIDER_CONTRACT.md`](docs/PROVIDER_CONTRACT.md) for the provider
handoff and definition of a real rendered deliverable.

## Layout

- `studio_agent.py` — gate/registry CLI (stdlib only)
- `studio_pipeline.py` — project scaffolding and scene-plan validation
- `schemas/` — machine-readable production contracts
- `docs/WORKFLOW.md` — end-to-end provider workflow
- `skill/DIRECTOR_BIBLE.md` — shot design, retention, and comedy timing rules
- `templates/shot-spec.json` — shot-level director handoff template
- `prompts/retention-audit.md` — cold viewer retention pass
- `prompts/comedy-timing.md` — physical gag and edit timing pass
- `prompts/` — cold-audit and improvement prompts (script, animatic, finished)
- `templates/` — character bible + story intake templates
- `registry/` — fail log + score log (start empty, yours fills in)
- `skill/SKILL.md` — agent skill definition for AI assistants
- `projects/` — sub-project workflows (long-video explainer, talking-head reel)
- `builders/` — gate-enforced master/reel/long-video renderers (character packs x static/clips modes) + validate-only example fixture; see `builders/README.md`

## License

MIT
