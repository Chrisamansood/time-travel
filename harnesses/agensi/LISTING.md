# Agensi listing: time-travel

Draft copy for the Agensi creator form. Nothing here has been submitted.
Keep any GitHub / personal-site links out of the listing (Agensi rule 6.3a);
the zip and this copy contain none.

## Title

Time Travel: Multi-Agent Premortem for Any Plan

## Short description (one line)

Stress-test a plan before it ships: stakeholder personas look back from 3, 6 and 12 months out, and an offline script sorts the risks into Confirmed, Inflated and Buried.

## Long description

Most plan reviews ask "what could go wrong?" once and get a generic list. Time Travel runs a structured premortem instead. Your agent plays 5-7 stakeholder personas, each reporting back from T+3, T+6 and T+12 months to explain how the plan failed. A bundled Python script (standard library only, no installs, no network) then does the judging, so results are consistent and not a matter of the model's mood.

What it does:

- **Picks the right personas.** Uses `references/persona-library.md` to choose 2-3 universal and 3-4 domain-specific stakeholders (plus an AI-optimism check when the plan itself was AI-generated).
- **Scores every risk on six lenses.** Technical, financial, trust, user pain, ops load and strategic, 0-3 each (`references/severity-lenses.md`), with a concrete tripwire and a "what would change my mind" for each claim.
- **Sorts risks into Confirmed / Inflated / Buried.** `scripts/run.py synthesize` merges near-duplicate claims across personas, keeps only the risks backed by a citation, an internal signal in the plan or cross-persona agreement as Confirmed, downgrades scary-but-weak ones to Inflated, and surfaces the politically unspoken ones as Buried.
- **Gives a confidence band, not fake precision.** Low / Guarded / Moderate / High, with a one-line driver ("driven by: 3 confirmed risks, 1 at Block tier").
- **Writes the report for you.** `report.html` (exec summary first, full detail collapsed), `report.md`, `exec.html` (a one-page summary of 300 words or fewer) and `report.json`.
- **Fails loudly.** Too few claims, a malformed field or all-zero severity stops the run with a message naming the problem instead of rendering a hollow report.

Works on pure Python 3.10+ with no pip installs and no network calls. If Python can't run in your environment, the skill carries a manual fallback procedure using the bundled reference docs.

Good for: launch plans, migrations, roadmaps, vendor decisions, reorganisations, and anything an AI drafted for you that deserves a second, adversarial look.

## Suggested tags

premortem, risk-analysis, planning, project-management, strategy, product-management, decision-making, review, red-team, stakeholder-analysis

## Category

Productivity / Planning (or Project Management if offered)

## Pricing note

Recommend **free** to start.
- The full source is already public under the MIT licence, so a paid listing invites "why pay for what is on GitHub" friction and gives nothing back for a skill whose value is the method.
- A free listing builds installs and reviews, which is the useful signal for Agensi's search ranking, and Chris keeps the option to raise the price later.
- If a paid tier is wanted later: Agensi takes cards only from $5 up, creators keep 70%, minimum price $1. A paid v2 (calibrated confidence, more persona packs) would justify $5+; the current version does not.
- Note for the form: Agensi's pay-per-call tool fees give creators no share, so only the listing price matters for income.
