"""Offline synthesis: claims JSON -> report.json / report.html / report.md / exec.html."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from time_travel import claims, render
from time_travel.models import Mitigation, Report
from time_travel.synthesis import classify_risks, compute_confidence


def synthesize_from_claims(claims_path: str, output_dir: str) -> Report:
    data = claims.load_claims_file(claims_path)

    persona_claims = claims.claims_to_persona_risk_claims(data)
    blind_spots = claims.claims_to_blind_spots(data)
    confirmed, inflated, buried = classify_risks(persona_claims, blind_spot_candidates=blind_spots)

    mitigations = [
        Mitigation(risk_id=r.id, action=r.mitigation_summary, owner_shape=r.owner_shape, by="T+3mo")
        for r in confirmed
    ]
    unmitigated, mitigated = compute_confidence(confirmed, {m.risk_id for m in mitigations})

    plan = data["plan"]
    generated_at = datetime.now()
    report_id = generated_at.strftime("%Y-%m-%dT%H%M%S")
    report = Report(
        plan_title=plan["title"],
        plan_source=plan.get("source_type", "unknown"),
        generated_at=generated_at,
        horizons=plan.get("horizons", ["3mo", "6mo", "12mo"]),
        plan_text=plan["goal"],
        user_pov=claims.claims_to_user_pov(data),
        personas=claims.claims_to_personas(data),
        narratives={},
        confirmed_risks=confirmed,
        inflated_risks=inflated,
        buried_risks=buried,
        rebuttal=claims.claims_to_rebuttal(data),
        mitigations=mitigations,
        revised_plan=plan["goal"],
        evidence=claims.claims_to_evidence(data),
        unmitigated_confidence=unmitigated,
        mitigated_confidence=mitigated,
        flags_used={"deep": data.get("mode") == "deep"},
        ai_source=plan.get("source_type") == "ai_generated",
        report_id=report_id,
    )

    out_dir = Path(output_dir) / report_id
    out_dir.mkdir(parents=True, exist_ok=True)
    report.exec_pager_path = str(out_dir / "exec.html")
    render.write(out_dir / "report.json", report.to_json())
    render.write(out_dir / "report.html", render.render_html(report))
    render.write(out_dir / "report.md", render.render_markdown(report))
    render.write(out_dir / "exec.html", render.render_exec_html(report))
    return report
