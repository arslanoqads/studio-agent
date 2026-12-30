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
4. **Build** — full-span/full-bleed plates, hook in frame 1, motion or a UI
   beat at least every 2.5s, end on the punchline. Static scenes via an
   image model; one master image with multiple beat areas, pan/crop per
   shot, characters preserved via reference sheets.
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

## CLI

```bash
python3 studio_agent.py check --title "My Story"
python3 studio_agent.py gate --stage script --clarity 7 --comedy 7 --watchability 7
python3 studio_agent.py log-score --title "My Story" --stage final --clarity 7 --comedy 6.5 --watchability 7
python3 studio_agent.py log-fail --title "My Story" --clarity 7 --comedy 5 --watchability 6
python3 studio_agent.py list-fails
```

## Layout

- `studio_agent.py` — gate/registry CLI (stdlib only)
- `prompts/` — cold-audit and improvement prompts (script, animatic, finished)
- `templates/` — character bible + story intake templates
- `registry/` — fail log + score log (start empty, yours fills in)
- `skill/SKILL.md` — agent skill definition for AI assistants

## License

MIT
