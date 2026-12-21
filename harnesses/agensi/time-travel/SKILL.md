---
name: time-travel
description: Run a multi-agent premortem on a plan. Stakeholder personas look back from T+3, T+6 and T+12 months to name how the plan failed, then a bundled offline Python script sorts the risks into Confirmed, Inflated and Buried and writes an HTML/Markdown report. Use for "premortem", "stress test this plan", "what could go wrong", "kill this plan if you can", or an adversarial review of an AI-generated plan.
---

# Time Travel

A premortem harness. You do the persona reasoning. A small bundled script
(`scripts/run.py`, Python 3.10+ standard library only, fully offline) does the
deterministic classification, confidence banding and report rendering. Never
classify or score risks by hand; the script keeps results consistent.

Throughout this file, `<skill dir>` means the folder that contains this
SKILL.md (you know its path from having loaded it).

## Inputs

- The plan: a file path, quoted text, or omitted (then use the latest plan file
  in `./plans/`, else the last substantial plan in the conversation, else ask
  the user to paste it).
- Optional: "deep" (run each persona as a separate sub-agent, then a rebuttal
  round; roughly 5x the cost, only for high-stakes plans), custom horizons
  (default 3mo, 6mo, 12mo), custom output folder (default `./time-travel-reports/`).

Default mode reasons through all personas in one response. If unsure which mode
to use, ask the user once.

## The flow

**Phase 0 - Ingest.** Read the plan. Extract goal, timeline, stakeholders and
source type (human-written vs AI-generated). If there is not enough structure,
ask at most 2 clarifying questions.

**Phase 1 - User POV and blind spots.** About 150 words: what did users expect,
what would they forgive, what would feel untrustworthy, what complaints are
predictable? Then name 1-3 `blind_spot_candidates`: risks everyone privately
knows about but the plan does not name (see `references/anti-patterns.md`).

**Phase 2 - Roster and evidence.** Pick 5-7 personas from
`references/persona-library.md` (2-3 universal, 3-4 domain-specific, plus the
AI-Optimism persona if the plan is AI-generated). If you have a web search
tool, run 3-5 searches per `references/grounding.md` for real analogue
failures and keep an evidence pack (`E1`, `E2`, ...). If you have no search
tool, skip searching, use well-known analogues you are confident about, and
leave the `url` field empty. Never invent a source.

**Phase 3 - Persona claims.** Follow `references/timeline-prompts.md`. Score
each claim on the six lenses in `references/severity-lenses.md`.

**Phase 4 - Write `claims.json`.** One JSON file matching
`scripts/time_travel/schemas/claims-v1.json` (fields: `schema_version`, `plan`,
`mode`, `user_pov`, `blind_spot_candidates`, `evidence`, `personas`, `claims`,
and `rebuttals` for deep mode). Save it as `./time-travel-reports/claims.json`.

**Phase 5 - Synthesize.** Run the bundled script from the user's project folder:

```bash
python3 "<skill dir>/scripts/run.py" synthesize ./time-travel-reports/claims.json --output ./time-travel-reports
```

It prints the output folder and writes `report.html`, `report.md`, `report.json`
and `exec.html` there. It needs no installs and makes no network calls. If it
reports a schema or validation error (too few claims, all-zero severity, a
field too long), the message names the problem: fix `claims.json` and re-run.
Do not work around a failure by writing your own scoring.

**Phase 6 - Present.** Tell the user the output folder, then give the TL;DR,
the confidence band and the top 3 risks from `report.md`, and point them to
`report.html` (exec summary first, full detail collapsed).

## If Python cannot run here

If `python3` (3.10+) is missing or script execution is blocked, do the
synthesis by hand and say so in the report header:

1. Group near-duplicate claims across personas (same failure, similar name and
   mechanism) into one risk; merge severity by taking the highest score per lens.
2. Classify using `references/classification.md`: **Confirmed** (cited,
   or internal signal in the plan, or raised by several personas), **Inflated**
   (sounds scary but is downgraded on inspection), **Buried** (hedged or
   politically unspoken; always include blind-spot candidates).
3. Rank by urgency (Block, then Patch-fast, then Monitor), then severity.
4. Give confidence as a band only (Low, Guarded, Moderate, High), never a
   percentage, and state what drives it.
5. Write `report.md` with: TL;DR, confidence band, Confirmed risks (tripwire,
   change-my-mind, mitigation, owner), Inflated, Buried, user POV, evidence.

## Anti-patterns

Read `references/anti-patterns.md` before Phase 3. In short: generic
plan-agnostic risks, treating technical severity as the only lens, zero Buried
risks, vague tripwires, hedging instead of naming a risk plainly, letting every
persona agree.

## References (load per phase, not all at once)

- `references/persona-library.md` - roster and selection heuristics (Phase 2)
- `references/severity-lenses.md` - the six severity dimensions (Phase 3)
- `references/timeline-prompts.md` - claim template and schema shape (Phase 3)
- `references/grounding.md` - search heuristics, AI-pattern detection (Phases 0, 2)
- `references/anti-patterns.md` - failure modes to avoid (before Phase 3)
- `references/classification.md` - how Confirmed / Inflated / Buried are decided (Phase 5, fallback)
- `references/synthesis.md` - dedup, confidence and ranking semantics (fallback)
