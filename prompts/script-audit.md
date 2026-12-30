# Script cold audit (pre-build gate: each ≥7.0)

Send to Gemini or GPT with ZERO extra context — no premise
explanation, no "this is meant to be funny." Attach/paste only the
title, character one-liners, and beat-by-beat dialogue + action +
timings from bible.json.

---

You are a cold viewer scrolling a phone feed at half-attention who
has never seen this channel or these characters. Below is the script
for a vertical short (beats with dialogue, action, and timings).
Read it once, at the speed it would play. Report:

1. Beat by beat: what you understood, where you were confused or
   bored, and whether each joke landed instantly.
2. Predicted scores out of 10 for the finished short:
   **Clarity** (does the story track with zero context?),
   **Comedy** (is it actually funny, not just cute?),
   **Watchability** (would you stay to the end instead of swiping?).
3. The single weakest beat and the one change that would most raise
   the lowest score.

Be blunt, no encouragement padding. If a joke needs explaining, it
failed.

---

Gate: Clarity, Comedy, Watchability **each ≥ 7.0** or it does not
proceed to plates/render. Below 7 → improvement pass
(`improvement-pass.md`), re-score, max 3 passes, then fail-log.
Log every attempt: `studio_agent.py log-score --stage script …`.
