"""Stdlib-only renderers: report.html, report.md, exec.html (string building, no template engine)."""
from __future__ import annotations

import re
from html import escape
from pathlib import Path

from time_travel.assets import CSS, JS
from time_travel.models import Report, Risk
from time_travel.synthesis import confidence_render_context, exec_summary_context

_MAX_WORDS = 300
_TAG_PAT = r"<[^>]+>"
_STYLE_PAT = r"<style\b[^>]*>.*?</style>"
_RULE = "─" * 72


class ExecPagerTooLongError(ValueError):
    pass


def _e(value: object) -> str:
    return escape(str(value))


def _ctx(report: Report) -> dict[str, object]:
    return exec_summary_context(
        report.unmitigated_confidence,
        report.mitigated_confidence,
        report.confirmed_risks,
        report.inflated_risks,
        report.buried_risks,
    )


def _dots(label: str, score: int) -> str:
    cells = []
    for i in range(3):
        if i < score:
            cls = "r" if score >= 2 else "a"
            cells.append(f'<span class="tt-d {cls}"></span>')
        else:
            cells.append('<span class="tt-d"></span>')
    return f'<div class="tt-si"><span class="tt-sl">{label}</span>{"".join(cells)}</div>'


def _risk_head(rid: int, name: str) -> str:
    return (
        '<div class="tt-risk-head">'
        f'<span class="tt-risk-num">{rid:02d}</span>'
        f'<span class="tt-risk-title">{_e(name)}</span></div>'
    )


def _confirmed_html(risk: Risk) -> str:
    s = risk.severity
    dots = "".join(
        _dots(lbl, val)
        for lbl, val in (
            ("Tc", s.technical), ("Fi", s.financial), ("Tr", s.trust),
            ("Up", s.user_pain), ("Op", s.ops_load), ("St", s.strategic),
        )
    )
    return (
        f'<div class="tt-risk">{_risk_head(risk.id, risk.name)}'
        f'<div class="tt-sev">{dots}</div>'
        f'<div class="tt-risk-meta"><span>{_e(risk.likelihood)}</span>'
        f"<span>{_e(risk.urgency)}</span><span>{_e(risk.owner_shape)}</span></div>"
        f'<div class="tt-risk-desc" style="margin-top:8px">{_e(risk.mitigation_summary)}</div>'
        "</div>"
    )


def render_html(report: Report) -> str:
    c = _ctx(report)
    ub, mb = _e(c["unmitigated_band"]), _e(c["mitigated_band"])
    drivers = _e(c["confidence_drivers"])
    p: list[str] = []
    p.append(
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>Time-Travel · {_e(report.plan_title)}</title>\n<style>\n{CSS}\n</style>\n"
        '</head>\n<body>\n<div class="tt-narrow">// BEST VIEWED AT ≥1200px WIDTH</div>\n'
        '<div class="tt-top"></div>\n'
    )
    dl = '<a href="report.md">↓ report.md</a>'
    if report.exec_pager_path:
        dl += '<a href="exec.md">↓ exec.md</a>' if report.exec_pager_path.endswith(".md") \
            else '<a href="exec.html">↓ exec.html</a>'
    p.append(
        '<div class="tt-header">\n'
        f'  <h1><span class="accent">&gt;</span> TIME-TRAVEL <span class="accent">·</span> '
        f"{_e(report.plan_title)}</h1>\n"
        '  <div class="tt-header-meta">\n'
        f"    <span>{report.generated_at.strftime('%Y-%m-%d %H:%M')} · "
        f"{len(report.personas)} PERSONAS</span>\n"
        f"    <span>T+{_e(', T+'.join(report.horizons))}</span>\n  </div>\n"
        f'  <div class="tt-dl-links">{dl}</div>\n</div>\n'
    )
    # exec summary zone
    top = c["top_risks"]
    buried = c["one_buried_risk"]
    ex = [
        '<div class="tt-exec">\n  <div class="tt-label">EXEC SUMMARY</div>\n'
        f'  <div class="tt-exec-tldr">{_e(c["tldr"])}</div>\n'
        '  <div class="tt-exec-conf">\n'
        f'    <span>Confidence: <strong style="color:var(--red)">{ub}</strong> unmitigated '
        f'&rarr; <strong style="color:var(--accent)">{mb}</strong> mitigated</span>\n'
        f'    <span class="tt-exec-drivers">{drivers}</span>\n  </div>\n'
    ]
    if top:
        items = "".join(
            f"<li><strong>{_e(r.name)}</strong> — {_e(r.likelihood)}, {_e(r.urgency)} — "
            f"{_e(r.mitigation_summary)}</li>\n"
            for r in top  # type: ignore[attr-defined]
        )
        ex.append(
            '  <div class="tt-exec-top">\n    <div class="tt-pov-label">TOP RISKS</div>\n'
            f"    <ol>\n{items}    </ol>\n  </div>\n"
        )
    if buried:
        ex.append(
            '  <div class="tt-exec-buried">\n    <div class="tt-pov-label">BURIED RISK</div>\n'
            f"    <div>{_e(buried.name)}: {_e(buried.why_unspoken)}</div>\n  </div>\n"  # type: ignore[attr-defined]
        )
    ex.append("</div>\n")
    p.append("".join(ex))

    p.append('<details class="tt-details">\n<summary>Full report (risk table, personas, '
             "mitigations, evidence)</summary>\n")
    p.append(
        '<div class="tt-confidence">\n  <div class="tt-conf-row">\n'
        '    <span class="tt-conf-label">UNMITIGATED</span>\n'
        f'    <span class="tt-conf-val" style="color:var(--red)">{ub}</span>\n'
        f'    <div class="tt-conf-bar"><div class="tt-conf-fill unmit band-{ub.lower()}"></div></div>\n'
        '  </div>\n  <div class="tt-conf-row" style="margin-top:8px">\n'
        '    <span class="tt-conf-label">MITIGATED</span>\n'
        f'    <span class="tt-conf-val" style="color:var(--accent)">{mb}</span>\n'
        f'    <div class="tt-conf-bar"><div class="tt-conf-fill mit band-{mb.lower()}"></div></div>\n'
        f'  </div>\n  <div class="tt-conf-lift">{drivers} · {len(report.mitigations)} '
        "mitigations applied</div>\n</div>\n"
    )
    chips = "".join(f'<div class="tt-chip">{_e(x.name)}</div>\n' for x in report.personas)
    hz = "".join(
        f'<div class="tt-horizon"><span class="tt-hdot '
        f'{"h-short" if i == 1 else "h-mid" if i == 2 else "h-long"}"></span>T+{_e(h)}</div>\n'
        for i, h in enumerate(report.horizons, 1)
    )
    confirmed = "".join(_confirmed_html(r) for r in report.confirmed_risks)
    inflated = "".join(
        f'<div class="tt-risk">{_risk_head(r.id, r.name)}'
        f'<div class="tt-risk-desc">{_e(r.why_downgraded)}</div></div>\n'
        for r in report.inflated_risks
    )
    buried_html = "".join(
        f'<div class="tt-risk">{_risk_head(r.id, r.name)}'
        f'<div class="tt-risk-desc">{_e(r.why_unspoken)}</div>'
        f'<div class="tt-risk-desc" style="color:var(--accent);margin-top:4px">'
        f"↳ {_e(r.how_to_surface)}</div></div>\n"
        for r in report.buried_risks
    )
    p.append(
        '<div class="tt-main">\n  <div class="tt-rail">\n    <div class="tt-label">PERSONAS</div>\n'
        f'{chips}    <div class="tt-label" style="margin-top:24px">HORIZONS</div>\n{hz}  </div>\n'
        '  <div class="tt-center">\n'
        '<div class="tt-tabs">\n'
        f'  <button class="tt-tab active" data-target="tab-confirmed">CONFIRMED {len(report.confirmed_risks)}</button>\n'
        f'  <button class="tt-tab" data-target="tab-inflated">INFLATED {len(report.inflated_risks)}</button>\n'
        f'  <button class="tt-tab" data-target="tab-buried">BURIED {len(report.buried_risks)}</button>\n</div>\n'
        f'<div id="tab-confirmed" class="tt-tabpanel active">\n{confirmed}</div>\n'
        f'<div id="tab-inflated" class="tt-tabpanel tt-inflated">\n{inflated}</div>\n'
        f'<div id="tab-buried" class="tt-tabpanel tt-buried">\n{buried_html}</div>\n'
        "  </div>\n</div>\n"
    )
    pov = report.user_pov
    cards = "".join(
        f'  <div class="tt-pov-card">\n    <div class="tt-pov-label">{lbl}</div>\n'
        f'    <div class="tt-pov-text">{_e(txt)}</div>\n  </div>\n'
        for lbl, txt in (
            ("What they thought they were getting", pov.thought_getting),
            ("Would forgive", pov.would_forgive),
            ("Untrustworthy if", pov.untrustworthy),
            ("Predictable complaints", pov.predictable_complaints),
        )
    )
    p.append(f'<div class="tt-label">USER POV</div>\n<div class="tt-userpov">\n{cards}</div>\n')
    mits = "".join(
        f'  <div class="tt-mit">\n    <span class="tt-mit-num">{i:02d}</span>\n'
        f'    <div class="tt-mit-action">{_e(m.action)}</div>\n'
        f'    <div class="tt-mit-owner">{_e(m.owner_shape)} · by {_e(m.by)}</div>\n  </div>\n'
        for i, m in enumerate(report.mitigations, 1)
    )
    p.append(f'<div class="tt-label">MITIGATIONS THIS WEEK</div>\n<div class="tt-mits">\n{mits}</div>\n')
    ev = "".join(
        f'    <div class="tt-evidence-item">\n      <div class="tt-ev-title">{_e(e.title)}</div>\n'
        f'      <div class="tt-ev-detail">{_e(e.who)} · {_e(e.when)} — {_e(e.why_relevant)}</div>\n'
        "    </div>\n"
        for e in report.evidence
    )
    rows = [
        ("source", report.plan_source), ("personas", len(report.personas)),
        ("horizons", ", ".join(report.horizons)), ("report_id", report.report_id),
    ] + [(f"--{k}", str(v).lower()) for k, v in report.flags_used.items()]
    meth = "".join(
        f'    <div class="tt-method-row"><span class="k">{_e(k)} </span>'
        f'<span class="v">{_e(v)}</span></div>\n'
        for k, v in rows
    )
    p.append(
        '<div class="tt-bottom">\n  <div>\n    <div class="tt-label">EVIDENCE &amp; ANALOGUES</div>\n'
        f'{ev}  </div>\n  <div>\n    <div class="tt-label">METHODOLOGY</div>\n{meth}  </div>\n</div>\n'
        "\n</details>\n\n"
        '<div class="tt-footer"><span>Time-Travel premortem</span></div>\n\n'
        f'<div class="tt-bot"></div>\n<script>\n{JS}\n</script>\n</body>\n</html>\n'
    )
    return "".join(p)


def render_markdown(report: Report) -> str:
    c = confidence_render_context(
        report.unmitigated_confidence, report.mitigated_confidence, report.confirmed_risks
    )
    pov = report.user_pov
    L: list[str] = [
        f"# Time-Travel Premortem: {report.plan_title}", "",
        f"> Generated {report.generated_at.strftime('%Y-%m-%d %H:%M')} · "
        f"{len(report.personas)} personas · T+{', T+'.join(report.horizons)}", "",
        _RULE, "", "## Confidence", "",
        f"- **Unmitigated:** {c['unmitigated_band']}",
        f"- **Mitigated:** {c['mitigated_band']}",
        f"- **Drivers:** {c['confidence_drivers']}, {len(report.mitigations)} mitigations applied",
        "", _RULE, "", "## User POV", "",
        "| Lens | Assessment |", "|------|------------|",
        f"| What they thought they were getting | {pov.thought_getting} |",
        f"| Would forgive | {pov.would_forgive} |",
        f"| Untrustworthy if | {pov.untrustworthy} |",
        f"| Predictable complaints | {pov.predictable_complaints} |",
        "", _RULE, "", "## Personas", "",
    ]
    L += [f"- **{x.name}** — {x.rationale}" for x in report.personas]
    L += ["", _RULE, "", "## Confirmed Risks", ""]
    for r in report.confirmed_risks:
        s = r.severity
        L += [
            f"### {r.id:02d}. {r.name}", "",
            f"- **Likelihood:** {r.likelihood} · **Urgency:** {r.urgency}",
            f"- **Severity:** Tc={s.technical} Fi={s.financial} Tr={s.trust} "
            f"Up={s.user_pain} Op={s.ops_load} St={s.strategic}",
            f"- **Tripwire:** {r.tripwire}",
            f"- **Change my mind:** {r.change_my_mind}",
            f"- **Mitigation:** {r.mitigation_summary}",
            f"- **Owner:** {r.owner_shape}",
        ]
        if r.citations:
            L.append(f"- **Citations:** {'; '.join(r.citations)}")
        L.append("")
    L += [_RULE, "", "## Inflated Risks", ""]
    for r in report.inflated_risks:  # type: ignore[assignment]
        L += [f"### {r.id:02d}. {r.name}", "", r.why_downgraded, ""]  # type: ignore[attr-defined]
    L += [_RULE, "", "## Buried Risks", ""]
    for r in report.buried_risks:  # type: ignore[assignment]
        L += [
            f"### {r.id:02d}. {r.name}", "",  # type: ignore[attr-defined]
            f"- **Why unspoken:** {r.why_unspoken}",  # type: ignore[attr-defined]
            f"- **How to surface:** {r.how_to_surface}", "",  # type: ignore[attr-defined]
        ]
    L += [_RULE, "", "## Rebuttal Round", "", "**Agreements:**"]
    L += [f"- {a}" for a in report.rebuttal.agreements]
    L += ["", "**Disagreements:**"] + [f"- {a}" for a in report.rebuttal.disagreements]
    L += ["", "**Cascades:**"] + [f"- {a}" for a in report.rebuttal.cascades]
    L += ["", _RULE, "", "## Mitigations", "", "| # | Action | Owner | By |", "|---|--------|-------|----|"]
    L += [f"| {m.risk_id:02d} | {m.action} | {m.owner_shape} | {m.by} |" for m in report.mitigations]
    L += ["", _RULE, "", "## Revised Plan", "", report.revised_plan, "", _RULE, "",
          "## Evidence & Analogues", ""]
    for e in report.evidence:
        L += [
            f"### {e.title}", "", f"- **Who:** {e.who} · **When:** {e.when}",
            f"- **What happened:** {e.what_happened}", f"- **Why relevant:** {e.why_relevant}",
            f"- **Source:** {e.url}", "",
        ]
    L += [_RULE, "", "## Methodology", "", f"- **Source:** {report.plan_source}",
          f"- **Report ID:** {report.report_id}", f"- **Personas:** {len(report.personas)}",
          f"- **Horizons:** {', '.join(report.horizons)}"]
    L += [f"- **--{k}:** {str(v).lower()}" for k, v in report.flags_used.items()]
    L += ["", _RULE, "", "*Time-Travel premortem*", ""]
    return "\n".join(L)


def render_exec_html(report: Report) -> str:
    c = _ctx(report)
    top, buried = c["top_risks"], c["one_buried_risk"]
    body = [
        '<div class="tt-eyebrow">&gt; TIME-TRAVEL EXEC SUMMARY</div>',
        f"<h1>{_e(report.plan_title)}</h1>",
        f"<div>{report.generated_at.strftime('%Y-%m-%d')} · {len(report.personas)} personas</div>",
        f"<p>{_e(c['tldr'])}</p>",
        f'<div class="tt-conf">Confidence: {_e(c["unmitigated_band"])} unmitigated &rarr; '
        f'{_e(c["mitigated_band"])} mitigated<br>{_e(c["confidence_drivers"])}</div>',
    ]
    if top:
        body.append("<h2>Top Risks</h2>\n<ol>")
        body += [
            f"  <li><strong>{_e(r.name)}</strong> ({_e(r.likelihood)}, {_e(r.urgency)}) — "
            f"{_e(r.mitigation_summary)}</li>"
            for r in top  # type: ignore[attr-defined]
        ]
        body.append("</ol>")
    if buried:
        body.append(
            f"<h2>Buried Risk</h2>\n<div>{_e(buried.name)}: {_e(buried.why_unspoken)}</div>"  # type: ignore[attr-defined]
        )
    body.append("<footer>Full report: report.md · Dashboard: report.html</footer>")
    style = (
        "body{background:#111418;color:#F0F6FC;font-family:system-ui,-apple-system,sans-serif;"
        "max-width:720px;margin:40px auto;padding:0 20px;line-height:1.5}\n"
        "h1{font-size:20px;margin-bottom:4px}\n"
        ".tt-eyebrow{color:#00D26A;font-family:ui-monospace,'Courier New',monospace;"
        "font-size:12px;letter-spacing:.05em}\n"
        ".tt-conf{font-family:ui-monospace,'Courier New',monospace;font-size:14px;margin:16px 0;"
        "padding:12px;background:#0d1117;border:1px solid #1e2329}\n"
        "h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:#9198a1;"
        "border-bottom:1px solid #1e2329;padding-bottom:4px;margin-top:28px}\n"
        "ol,ul{padding-left:20px}\nli{margin-bottom:6px}\n"
        "footer{margin-top:32px;padding-top:12px;border-top:1px solid #1e2329;color:#444c56;"
        "font-size:12px}"
    )
    html = (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{_e(report.plan_title)} — Executive Summary</title>\n<style>\n{style}\n</style>\n"
        "</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</html>\n"
    )
    words = len(re.sub(_TAG_PAT, " ", re.sub(_STYLE_PAT, " ", html, flags=re.DOTALL | re.IGNORECASE)).split())
    if words > _MAX_WORDS:
        raise ExecPagerTooLongError(f"Exec pager is {words} words (limit: {_MAX_WORDS})")
    return html


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path
