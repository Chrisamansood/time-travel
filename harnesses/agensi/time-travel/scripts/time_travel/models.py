"""Report data model (stdlib-only: plain dataclasses, no third-party serializers)."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class SeverityScore:
    """Six-axis severity score (each axis 0-3), per claims schema v1."""
    technical: int = 0
    financial: int = 0
    trust: int = 0
    user_pain: int = 0
    ops_load: int = 0
    strategic: int = 0


@dataclass
class Risk:
    """A Confirmed risk: evidence-backed, with full metadata."""
    id: int
    name: str
    severity: SeverityScore
    likelihood: str
    urgency: str
    tripwire: str
    change_my_mind: str
    mitigation_summary: str
    owner_shape: str
    citations: list[str] = field(default_factory=list)


@dataclass
class InflatedRisk:
    id: int
    name: str
    why_downgraded: str


@dataclass
class BuriedRisk:
    id: int
    name: str
    why_unspoken: str
    how_to_surface: str


@dataclass
class UserPOV:
    thought_getting: str
    would_forgive: str
    untrustworthy: str
    predictable_complaints: str


@dataclass
class PersonaActivation:
    name: str
    rationale: str


@dataclass
class Rebuttal:
    agreements: list[str] = field(default_factory=list)
    disagreements: list[str] = field(default_factory=list)
    cascades: list[str] = field(default_factory=list)


@dataclass
class Mitigation:
    risk_id: int
    action: str
    owner_shape: str
    by: str


@dataclass
class EvidenceItem:
    title: str
    url: str
    when: str
    who: str
    what_happened: str
    why_relevant: str


@dataclass
class Report:
    """The canonical output of one premortem synthesis."""
    plan_title: str
    plan_source: str
    generated_at: datetime
    horizons: list[str]
    plan_text: str
    user_pov: UserPOV
    personas: list[PersonaActivation]
    narratives: dict[str, dict[str, str]]
    confirmed_risks: list[Risk]
    inflated_risks: list[InflatedRisk]
    buried_risks: list[BuriedRisk]
    rebuttal: Rebuttal
    mitigations: list[Mitigation]
    revised_plan: str
    evidence: list[EvidenceItem]
    unmitigated_confidence: int
    mitigated_confidence: int
    confidence_uncalibrated: bool = True
    flags_used: dict[str, bool] = field(default_factory=dict)
    process_log_path: str | None = None
    exec_pager_path: str | None = None
    ai_source: bool = False
    report_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["generated_at"] = self.generated_at.isoformat()
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
