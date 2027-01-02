---
name: studio-agent
description: Studio Agent — generic, character-customizable short-video production workflow. User supplies characters, references, and a story; the agent improves and scores the story, produces a portable scene/render manifest, delegates asset generation and rendering to a capable provider, audits the actual video, and releases only after the hard gates pass.
---

# Studio Agent

A generic workflow (spec dated 2026-12-30), customizable per, customizable per
characters. The user gives character prompts **or** photos and a short
screenplay or story. The workflow improves it — make it funny, add irony
or whatever — and scores it on three metrics: **Clarity, Comedy,
Watchability**. Only if it passes does it proceed. It has the power to
improve a bad story **if it can be brought up to a 7**. Once the story
is good: build it, put the output on Gemini, get feedback, incorporate
it, get feedback again, score the three metrics. If all metrics are
**above 6**, release it. Else call it a fail and log which story and
what score, so it is not processed again in future.

Repo layout: `studio_agent.py` CLI, `prompts/`, `templates/`,
`registry/`, this skill in `skill/`. The renderer may be Muse, a local tool,
a browser agent, or another provider, but it must execute the render manifest
and return an actual video plus an asset/audio inventory. A storyboard,
contact sheet, still with overlays, or silent MP4 is not a finished video.

## Definition of done

Do not claim the video is rendered until all of these are true:

- The output is a playable MP4/WebM with the requested dimensions and duration.
- It has a real audio stream containing synchronized dialogue, SFX/room tone,
  and music where specified; a silent or placeholder tone track fails.
- The cut contains shot changes and/or intentional animation at the manifest
  timings. One still plate with captions is an asset preview, not an animatic.
- Every spoken line has a cast voice, matching caption, and matching speaker.
- The actual file was watched/listened to end-to-end and sent through the cold
  finished-cut audit.
- Final review scores and the gate result are logged before delivery.

If a preferred provider is unavailable, use the fallback ladder below. Do not
stop merely because Gemini, Muse, an API key, or a provider account is absent.
Never present a mockup as the deliverable.

## Fallback mode when no external agent is available

If Gemini, GPT, Muse, or another external reviewer/provider is unavailable,
continue in **self-fallback mode** instead of stopping.

In self-fallback mode, Studio Agent:

1. Performs the cold script audit itself with zero-context discipline and logs
   `source: self_fallback_script_audit`.
2. Improves and rescored the script up to three times using the same prompts and
   gates; it must not inflate scores to make the build pass.
3. Uses the available image-generation tool for character sheets and plates.
   If animated scene assets are unavailable, use static full-span plates with
   deliberate crops, cuts, overlays, and timing, and label the limitation.
4. Always solves narration through this fallback ladder: preferred voice/audio
   tool; local system TTS; another installed speech engine; then user-supplied
   audio as the last resort. Never leave a required narration track silent.
   Distinct voices may come from natural voices, but never pitch-shift or
   formant-process a voice.
5. Uses HyperFrames/FFmpeg for the render and performs the animatic and
   finished-cut audits itself, watching and listening
   to the actual rendered file, and logs `source: self_fallback_video_audit`.
6. Runs the same ≥7 script/animatic gates and >6 final gate. A self-audit is
   not permission to waive a failure.

Every self-fallback score and build must be labeled in the score log and final
report. When an external cold review becomes available later, it may replace
the self-fallback review before release; the external review must be fresh and
zero-context.

Human taste approval is the final authority. Studio Agent may deliver a gated
candidate, but it never treats its own approval as the user's approval to
publish.

## Character wrapper and audio hard gates

Every character or series with a defined intro/outro must provide those
wrapper assets in the project package before final render. The manifest must
contain explicit full-frame intro and outro timeline shots, with their exact
durations and asset paths. A signature ribbon or caption is not an intro/outro
and cannot satisfy this gate. If the official package is unavailable, create a
temporary wrapper only when clearly labelled, and report that it is not the
official brand treatment.

Narration is a deliverable, not an optional audio stream. Before release:

- Generate story-specific speech through the preferred voice tool, local TTS,
  another installed speech engine, or user audio in that order.
- Verify the narration file itself with `ffprobe`; a zero-byte, malformed,
  placeholder, unrelated, or music-only file fails.
- Listen to the final rendered file, and confirm the spoken words match the
  final script, captions, speaker labels, and timing. Do not count a technically
  present but unrelated sample voice as narration.
- Verify the final MP4 has video plus AAC audio, expected duration, and the
  normalized loudness target. Record the narration source and verification in
  `reviews/render-QA.json`.

## Independent evaluator protocol

The builder must review its own work as a fresh cold evaluator after rendering,
with no reliance on the authoring context. Use the retention and comedy timing
prompts and write a review artifact containing the top five timestamped fixes.
At minimum inspect:

1. Is the branded intro visibly present in the first frame?
2. Is the hook understandable within two seconds?
3. Does every beat change the situation, reaction, or comic meaning?
4. Is the payoff caused by the established rule rather than merely stated?
5. Is the branded outro a real end card with no dead air?
6. Is story-specific narration audible and synchronized?

If any critical item fails, the build is `REWORK_REQUIRED`, not final. Rebuild
with a fresh filename, rerun the evaluator, and only then apply the final gate.

## Gates (hard rules, no silent pass)

| Stage | Rule | If failed |
|---|---|---|
| Script cold audit (before plates/render) | Clarity, Comedy, Watchability **each ≥ 7.0** | Improvement loop (max 3 rewrite passes, re-score each). Still <7 on any metric → fail-log at `script` stage, stop, never reprocess. |
| Animatic audit (rough timed cut, before polish) | **each ≥ 7.0** | Fix listed problems, re-audit once. Still <7 → fail-log at `animatic`, stop. |
| Final, after 2 Gemini feedback rounds | **each > 6.0** | Fail-log at `final` with scores; do not release, do not reprocess. |

Only override: an explicit user test-build order for a named
story. Note the override in the score log; it does not waive the
fail registry for other stories.

"Release" = deliver the finished video + final scores to the
requester. **Publishing still needs the user's approval**;
Studio Agent never posts on its own.

## Step 0 — Fail-registry check FIRST

Before any creative work:

```bash
python3 studio_agent.py check --title "<Story Title>" --text-file <story.txt>
```

Exit 3 / `DO_NOT_REPROCESS` → stop. Report the prior failure (stage,
scores, date, reason) to the requester. Do not improve, rebuild, or
re-score it. Dedupe is by normalized title **or** story hash, so a
retitled resubmission of the same text is still caught.

## Step 1 — Intake: characters

Input is character prompts, photos, or both. Output is a **locked
character bible** per character (`templates/character.json`):

- identity: name, role, one-line personality, comedy function
  (straight man / oblivious engine / deadpan / chaos agent…);
- appearance: species/build, face, hair, signature wardrobe + colors,
  props that never change;
- voice: TTS voice id or description, pace, verbal tics;
- do / don't list (expressions, poses, things that break identity);
- reference: prompt text and/or photo paths.

From **photos**: describe what is actually visible, lock those traits,
and generate a reference sheet via an image model (front / three-quarter /
expression row, same wardrobe) from the photo. From **prompts**:
expand into the same bible fields, then generate the reference sheet.
QA the sheet against the bible/photo; regenerate drift before any
scene work. Every later plate prompt attaches the reference sheet and
says "preserve these characters exactly."

Per-instance layout (one folder per user/series):
`instances/<name>/` with `characters/`, `episodes/`, `queue/`,
`brand/`, `instance.json`. Characters and brand never bleed across
instances.

## Step 2 — Intake: story → bible.json

Convert the screenplay/story into a story bible (beats with
function, dialogue, action, state). Beats carry
`function` (hook/setup/escalation/reveal/gag/payoff/button), dialogue,
action, state. Target 15–35s unless the requester says otherwise.
Keep the user's premise and characters; wording may change in the
improvement loop (unless the requester locked dialogue verbatim — then
improve staging/timing only and say so).

## Step 3 — Improvement loop + script gate (≥7 each)

Score the script cold (prompt: `prompts/script-audit.md` — a cold
LLM audit, zero context, half-attention scroller, beat-by-beat confusion,
three scores). Log scores:

```bash
python3 studio_agent.py log-score --title "<Title>" --stage script \
  --clarity X --comedy Y --watchability Z
python3 studio_agent.py gate --stage script --clarity X --comedy Y --watchability Z
```

PASS (each ≥7) → Step 4. FAIL → improvement pass
(`prompts/improvement-pass.md` toolkit): hook + stakes inside 2s,
irony/second turn, physical gag over verbal/text jokes, kill the
narrator crutch (show it in UI/action), causal chain visible on
screen, impatient banter, end on the punchline not an explanation.
Re-score after each pass. **Cap: 3 rewrite passes.** A bad story gets
rescued only if it reaches 7 across all three; if pass 3 still fails:

```bash
python3 studio_agent.py log-fail --title "<Title>" --stage script \
  --clarity X --comedy Y --watchability Z \
  --reason "3 improvement passes; comedy stuck at Y: <why>" \
  --text-file <story.txt>
```

Stop. Report scores + what was tried. Do not build.

## Step 4 — Animatic + gate (≥7 each)

Cheap rough cut: plates or contact-sheet frames + scratch TTS +
captions, timed to the real edit, no polish. Audit cold
(`prompts/animatic-audit.md`), log scores, gate. This catches static
holds, dead tags, and hook delay at near-zero cost. Animatic
watchability underrates final motion — but the ≥7 rule stands: fix
the listed problems and re-audit; never wave it through. Second
failure → fail-log at `animatic`, stop.

## Step 5 — Build

Existing pipeline, standing rules:

- Static scenes via an **image model**; where it fits, one massive master
  image with multiple beat areas, then pan across areas or crop-cut
  regions per shot. Preserve characters via reference sheets + QA;
  regenerate drift.
- **Full-span/full-bleed plates** in the 9:16 frame (1080×1920).
  Never a middle band with blurred fill.
- **Micro-beats/reaction cuts at least every 2.5s.** Slow pans/zooms
  on stills are not motion. **Stills-only builds cap Comedy ~4–5.4**
  (field test below): animated plates/character motion is required
  to break that ceiling — warn the user before a stills build.
- **Hook-first, intro/outro without dead air**: brand moments are
  fine, but the gag must be legible inside 1–2s, logos never
  clipped, brand folded into the first beat. Outro = sting/loop
  back into the gag; never dead air or trailing black. Digestible
  pacing (pauses to process) yes; empty stretches no.
- Captions lower-third, speaker chip integrated, never covering
  faces, never overflowing. Voice ↔ caption ↔ speaker label match
  exactly. One clean UI card at a time. Text/counters are builder
  overlays, not baked into generated images.
- Voices up front; music bed subordinate and ducking under voice
  (only music ducks). Final ≈ −16 LUFS.
- **Voice casting (locked 2026-12-30, chipmunk-voice failure): NO
  pitch-shifting or formant processing on any voice, ever.** Distinct
  voices come from casting different natural voices; engine rate
  settings are fine, post pitch-shift is not. Robot character:
  slightly above neutral, warm/rounded, measured pace, micro-pause
  before the tag, earnest polite sincerity, deadpan/dry confidence,
  same voice every line, its own POV/payoff. Audition a directed
  performance per character before building — natural-but-generic
  TTS also fails. Retime the cut to natural line lengths; never
  squeeze voices to fit timing.
- Fresh filename every re-render.

## Step 6 — Feedback round 1 → incorporate → rebuild

Send the built cut to the cold-audit model (nothing published
or shared) with the finished-cut cold prompt
(`prompts/finished-audit.md`). Incorporate the ranked fixes that
serve clarity/comedy/watchability — specific fixes to this short,
general lessons folded back into the workflow docs. Rebuild as a new
version (fresh filename). Log round-1 scores with `--stage final`
only for the *last* round; intermediate rounds still go in the score
log (stage `final`, note version in the title suffix if needed).

## Step 7 — Feedback round 2 → final scores → release or fail

Upload the rebuilt cut, same cold prompt, fresh chat (zero context —
never let round 2 see round 1). Score the three metrics, log them,
gate:

```bash
python3 studio_agent.py gate --stage final --clarity X --comedy Y --watchability Z
```

- **All > 6 → RELEASE**: deliver finished video + scores + one-line
  summary of what changed across rounds to the requester. Publishing
  still needs the user's approval.
- **Any ≤ 6 → FAIL**: `log-fail --stage final` with scores + reason.
  Report honestly; the story is dead in this workflow and will be
  refused on resubmission (Step 0). Do not quietly run a third
  feedback round to chase the number.

## Registry discipline

- `registry/fail-log.json` — failed stories (title, hash, stage,
  scores, reason, date). Checked first, always.
- `registry/score-log.json` — every stage's scores, predicted vs
  actual, so the ≥7 gate calibrates instead of flattering.
- Never edit the registry by hand to resurrect a story; only
  the user can order a named exception, and it gets noted.

## Reference runs

**Banana Bread** (built before this gate existed, explicit test):
v2 5 / 2 / 3 → v3 5 / 5.5 / 4.5 → v5 7 / 5 / 3.5. Under these rules
it would never have been built; it proceeded only as a named test
override — exactly the exception path above.

**"Everyone Sent Their AI"** (2026-12-30 test override): below-gate
script 6.4 / 6.8 / 7.1 built to measure lift. v1 finished
6.1 / 3.8 / 4.4 (UI clutter, flat TTS, static crowd, too quick to
process). Slowed + intro/outro, v2 reached 7.6 / 5.4 / 5.2 but
pitch-shifted robot voices read as chipmunk (voice audit 6 / 3 / 4).
v3 recast natural voices, retimed to fit them: 6 / 4 / 3.5 —
generic under-directed TTS, slow pans on stills, clipped logo,
dead outro. Lessons: the gate works (execution subtracts, never
rescues); still plates cap comedy; cast/direct/audition voices,
never pitch-shift; hook inside 1–2s with brand folded in; outro
stings/loops, never dead air; micro-beats over slow zooms; cold-
audit variance ~±0.5–1.0, judge the trend not one score.
