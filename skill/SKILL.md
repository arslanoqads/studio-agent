---
name: studio-agent
description: Studio Agent — generic, character-customizable short-video workflow. User supplies character prompts or photos plus a short screenplay/story; the agent improves the story (funny, irony, second turn), cold-scores Clarity/Comedy/Watchability, builds only if every metric is ≥7, runs two Gemini feedback rounds on the built cut, and releases only if every metric is >6 — otherwise it fail-logs the story so it is never reprocessed. Use whenever Arslan or Bolta asks to run a story through the Studio Agent or this gated improve-score-build loop.
---

# Studio Agent

Arslan's spec (2026-12-30): a generic workflow, customizable per
characters. The user gives character prompts **or** photos and a short
screenplay or story. The workflow improves it — make it funny, add irony
or whatever — and scores it on three metrics: **Clarity, Comedy,
Watchability**. Only if it passes does it proceed. It has the power to
improve a bad story **if it can be brought up to a 7**. Once the story
is good: build it, put the output on Gemini, get feedback, incorporate
it, get feedback again, score the three metrics. If all metrics are
**above 6**, release it. Else call it a fail and log which story and
what score, so it is not processed again in future.

Workflow home: `~/workspace/movie-upstream/studio-agent/` (README,
templates, prompts, registry, `studio_agent.py` CLI). Build pipeline:
`~/workspace/movie-upstream/run_pipeline.py` + `writers_room.py` +
`brand/intro_outro.py` — read `~/workspace/movie-upstream/README.md`
and `REPORT.md` for pipeline detail; do not duplicate them here.

## Gates (hard rules, no silent pass)

| Stage | Rule | If failed |
|---|---|---|
| Script cold audit (before plates/render) | Clarity, Comedy, Watchability **each ≥ 7.0** | Improvement loop (max 3 rewrite passes, re-score each). Still <7 on any metric → fail-log at `script` stage, stop, never reprocess. |
| Animatic audit (rough timed cut, before polish) | **each ≥ 7.0** | Fix listed problems, re-audit once. Still <7 → fail-log at `animatic`, stop. |
| Final, after 2 Gemini feedback rounds | **each > 6.0** | Fail-log at `final` with scores; do not release, do not reprocess. |

Only override: an explicit Arslan/Bolta test-build order for a named
story. Note the override in the score log; it does not waive the
fail registry for other stories.

"Release" = deliver the finished video + final scores to the
requester. **Publishing still needs Bolta/Arslan approval** per
standing rules; Studio Agent never posts on its own.

## Step 0 — Fail-registry check FIRST

Before any creative work:

```bash
cd ~/workspace/movie-upstream/studio-agent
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
and generate a reference sheet via Gemini (front / three-quarter /
expression row, same wardrobe) from the photo. From **prompts**:
expand into the same bible fields, then generate the reference sheet.
QA the sheet against the bible/photo; regenerate drift before any
scene work. Every later plate prompt attaches the reference sheet and
says "preserve these characters exactly."

Per-instance layout (one folder per user/series):
`~/workspace/movie-upstream/instances/<name>/` with `characters/`,
`episodes/`, `queue/`, `brand/`, `instance.json`.
Each user/series gets a new
instance folder; characters and brand never bleed across instances.

## Step 2 — Intake: story → bible.json

Convert the screenplay/story into the pipeline story bible
(schema: `~/workspace/movie-upstream/schemas/story-bible.schema.json`;
example: `examples/ep06-apology-tax.bible.json`). Beats carry
`function` (hook/setup/escalation/reveal/gag/payoff/button), dialogue,
action, state. Target 15–35s unless the requester says otherwise.
Keep the user's premise and characters; wording may change in the
improvement loop (unless the requester locked dialogue verbatim — then
improve staging/timing only and say so).

## Step 3 — Improvement loop + script gate (≥7 each)

Score the script cold (prompt: `prompts/script-audit.md` — Gemini or
GPT, zero context, half-attention scroller, beat-by-beat confusion,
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

- Static scenes via **Gemini**; where it fits, one massive master
  image with multiple beat areas, then pan across areas or crop-cut
  regions per shot. Preserve characters via reference sheets + QA;
  regenerate drift.
- **Full-span/full-bleed plates** in the 9:16 frame (1080×1920).
  Never a middle band with blurred fill.
- **Motion or a cut at least every 2.5s** — punch-ins, pans,
  micro-reactions, UI gags synced to dialogue. No static holds.
- **Hook-first**: frame 1 is the gag, dialogue starts immediately;
  brand folded into the first beat (corner mark / brief title pill),
  no bumper card before the hook, no dead-air outro — end on the
  punchline with at most a sub-second brand sting on the same plate.
  `brand/intro_outro.py` is available when a series explicitly wants
  the wrapper.
- Captions lower-third, speaker chip integrated, never covering
  faces, never overflowing. Text/counters are builder overlays, not
  baked into generated images.
- Voices up front; music bed subordinate and ducking under voice
  (only music ducks). SFX from artlist.io/sfx when needed
  (credentials via Secure Vault, never in chat); synth SFX otherwise.
  Final ≈ −16 LUFS.
- Render finished video in chat, fresh filename every re-render.

```bash
cd ~/workspace/movie-upstream
python3 run_pipeline.py <bible.json> --asset-map <map.json> \
  --outdir <episode-dir> --output <episode-dir>/<slug>-v1.mp4 \
  --render --finish
```

## Step 6 — Gemini feedback round 1 → incorporate → rebuild

Upload the built cut to Gemini (signed-in browser; nothing published
or shared) with the finished-cut cold prompt
(`prompts/finished-audit.md`). Incorporate the ranked fixes that
serve clarity/comedy/watchability — specific fixes to this short,
general lessons folded back into the workflow docs. Rebuild as a new
version (fresh filename). Log round-1 scores with `--stage final`
only for the *last* round; intermediate rounds still go in the score
log (stage `final`, note version in the title suffix if needed).

## Step 7 — Gemini feedback round 2 → final scores → release or fail

Upload the rebuilt cut, same cold prompt, fresh chat (zero context —
never let round 2 see round 1). Score the three metrics, log them,
gate:

```bash
python3 studio_agent.py gate --stage final --clarity X --comedy Y --watchability Z
```

- **All > 6 → RELEASE**: deliver finished video + scores + one-line
  summary of what changed across rounds to the requester. Publishing
  still needs Bolta/Arslan approval.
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
  Arslan/Bolta can order a named exception, and it gets noted.

## Reference run: Banana Bread (Story 192)

Built before this gate existed, as an explicit test: v2 scored
Clarity 5 / Comedy 2 / Watchability 3, v3 5 / 5.5 / 4.5, v5 7 / 5 /
3.5. Under Studio Agent rules it would never have been built: the
script gate would have looped the narrator-heavy draft, and the
animatic gate would have caught the 8s static opening and dead tag
before polish. It proceeded only as Arslan's named test override —
exactly the exception path above.
