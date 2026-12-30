from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field

CapabilityMode = Literal["live", "hybrid", "plugin_ready"]
AgentStatus = Literal["completed", "degraded", "skipped", "plugin_required", "error"]
VerificationVerdict = Literal[
    "VERIFIED_HIGH",
    "PROBABLE_CORROBORATED",
    "WEAK_HYPOTHESIS",
    "INSUFFICIENT_EVIDENCE",
    "CONFLICT_DETECTED",
]


class EvidenceItem(BaseModel):
    evidence_id: str
    agent_id: str
    category: str
    summary_vi: str
    province_code: str | None = None
    province_name: str | None = None
    region: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    weight: float = Field(default=1.0, ge=0.0, le=5.0)
    raw_value: Any = None
    is_contradiction: bool = False


class AgentOutput(BaseModel):
    agent_id: str
    code: str
    name_vi: str
    layer: str
    capability_mode: CapabilityMode
    status: AgentStatus
    execution_ms: float
    summary_vi: str
    findings: dict[str, Any] = Field(default_factory=dict)
    evidences: list[EvidenceItem] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class CandidateLocation(BaseModel):
    rank: int
    province_code: str
    province_name: str
    region: str
    latitude: float
    longitude: float
    score: float = Field(ge=0.0, le=1.0)
    supporting_agents: list[str]
    supporting_evidence: list[str]


class ContradictionItem(BaseModel):
    severity: Literal["high", "medium", "low"]
    agents_involved: list[str]
    description_vi: str


class SolarCalculationRequest(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timestamp_iso: str = Field(
        description="ISO 8601 timestamp, e.g. 2026-06-21T09:30:00+07:00"
    )
    observed_shadow_azimuth: float | None = Field(default=None, ge=0.0, le=360.0)


class SolarCalculationResponse(BaseModel):
    latitude: float
    longitude: float
    timestamp_iso: str
    solar_elevation_deg: float
    solar_azimuth_deg: float
    expected_shadow_azimuth_deg: float
    shadow_length_ratio: float | None
    is_daylight: bool
    shadow_match_delta_deg: float | None = None
    shadow_consistency: str | None = None


class AnalysisSummary(BaseModel):
    case_id: str
    created_at: datetime
    filename: str
    sha256: str
    dhash: str
    verdict: VerificationVerdict
    verdict_label_vi: str
    overall_confidence: float = Field(ge=0.0, le=1.0)
    privacy_mode: bool
    live_osint_used: bool
    ela_heatmap_data_url: str | None = None
    depth_heatmap_data_url: str | None = None
    primary_location: CandidateLocation | None = None
    candidates: list[CandidateLocation] = Field(default_factory=list)
    contradictions: list[ContradictionItem] = Field(default_factory=list)
    agents_executed: int
    agents_live: int
    agents_hybrid: int
    agents_plugin_ready: int
    total_execution_ms: float
    agent_results: list[AgentOutput]
    markdown_report: str
    next_steps_vi: list[str]


class CaseHistoryItem(BaseModel):
    case_id: str
    created_at: str
    filename: str
    sha256: str
    verdict: str
    overall_confidence: float
    primary_province: str | None = None
    latitude: float | None = None
    longitude: float | None = None


class AgentDescriptor(BaseModel):
    agent_id: str
    code: str
    name_vi: str
    layer: str
    capability_mode: CapabilityMode
    description_vi: str
    open_source_stack: list[str]
    limitations_vi: str
