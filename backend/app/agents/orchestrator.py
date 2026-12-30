"""Orchestrator for the 20-Agent ICTC GEOINT AI VIETNAM PROFESSIONAL 2027 pipeline."""

from __future__ import annotations

import io
import time
import uuid
from datetime import datetime, timezone

from PIL import Image

from app.agents.base import AgentContext, BaseGeointAgent
from app.agents.environment_gis import (
    A09SolarGeometryAgent,
    A10TerrainTopographyAgent,
    A11VegetationBiomeAgent,
    A12ArchitectureUrbanAgent,
    A13RoadTrafficAgent,
    A14WeatherAtmosphereAgent,
    A15OsmGisOverpassAgent,
    A16VisualGeolocationModelAgent,
)
from app.agents.fusion_verification import (
    A17TemporalConsistencyAgent,
    A18EvidenceFusionAgent,
    A19CrossVerificationAuditorAgent,
    A20IntelligenceReportAgent,
)
from app.agents.intake_forensics import (
    A01PrivacyIntakeAgent,
    A02ExifMetadataAgent,
    A03ImageForensicsAgent,
    A04VisualSceneColorimetryAgent,
)
from app.agents.ocr_vietnam_clues import (
    A05OcrSceneTextAgent,
    A06VietnamLicensePlateAgent,
    A07VietnamTelecomBrandAgent,
    A08VietnamGeoBrainAgent,
)
from app.models.schemas import (
    AgentDescriptor,
    AnalysisSummary,
    CandidateLocation,
    ContradictionItem,
)

TWENTY_AGENTS: tuple[BaseGeointAgent, ...] = (
    A01PrivacyIntakeAgent(),
    A02ExifMetadataAgent(),
    A03ImageForensicsAgent(),
    A04VisualSceneColorimetryAgent(),
    A05OcrSceneTextAgent(),
    A06VietnamLicensePlateAgent(),
    A07VietnamTelecomBrandAgent(),
    A08VietnamGeoBrainAgent(),
    A09SolarGeometryAgent(),
    A10TerrainTopographyAgent(),
    A11VegetationBiomeAgent(),
    A12ArchitectureUrbanAgent(),
    A13RoadTrafficAgent(),
    A14WeatherAtmosphereAgent(),
    A15OsmGisOverpassAgent(),
    A16VisualGeolocationModelAgent(),
    A17TemporalConsistencyAgent(),
    A18EvidenceFusionAgent(),
    A19CrossVerificationAuditorAgent(),
    A20IntelligenceReportAgent(),
)


def list_agent_catalog() -> list[AgentDescriptor]:
    return [agent.descriptor() for agent in TWENTY_AGENTS]


async def run_geoint_pipeline(
    raw_bytes: bytes,
    filename: str,
    manual_text_clues: str = "",
    observed_timestamp_iso: str | None = None,
    observed_shadow_azimuth: float | None = None,
    privacy_mode: bool = True,
    enable_live_osint: bool = False,
    enable_local_vlm: bool = False,
    gemini_api_key: str | None = None,
) -> AnalysisSummary:
    t0 = time.perf_counter()
    image = Image.open(io.BytesIO(raw_bytes))
    image.load()

    case_id = f"VN-GEO-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    ctx = AgentContext(
        case_id=case_id,
        filename=filename,
        raw_bytes=raw_bytes,
        image=image,
        manual_text_clues=manual_text_clues,
        observed_timestamp_iso=observed_timestamp_iso,
        observed_shadow_azimuth=observed_shadow_azimuth,
        privacy_mode=privacy_mode,
        enable_live_osint=enable_live_osint and not privacy_mode,
        enable_local_vlm=enable_local_vlm,
        gemini_api_key=(gemini_api_key.strip() if gemini_api_key and not privacy_mode else None),
    )

    for agent in TWENTY_AGENTS:
        await agent.execute(ctx)

    total_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    candidates = [CandidateLocation(**c) for c in ctx.candidates]
    contradictions = [ContradictionItem(**c) for c in ctx.contradictions]

    live_count = sum(1 for a in TWENTY_AGENTS if a.capability_mode == "live")
    hybrid_count = sum(1 for a in TWENTY_AGENTS if a.capability_mode == "hybrid")
    plugin_count = sum(1 for a in TWENTY_AGENTS if a.capability_mode == "plugin_ready")

    return AnalysisSummary(
        case_id=ctx.case_id,
        created_at=datetime.now(timezone.utc),
        filename=ctx.filename,
        sha256=ctx.sha256,
        dhash=ctx.dhash,
        verdict=ctx.verdict,  # type: ignore[arg-type]
        verdict_label_vi=ctx.verdict_label_vi,
        overall_confidence=ctx.overall_confidence,
        privacy_mode=ctx.privacy_mode,
        live_osint_used=ctx.live_osint_used,
        ela_heatmap_data_url=ctx.ela.get("ela_heatmap_data_url"),
        depth_heatmap_data_url=ctx.depth.get("depth_heatmap_data_url"),
        primary_location=candidates[0] if candidates else None,
        candidates=candidates,
        contradictions=contradictions,
        agents_executed=len(ctx.agent_outputs),
        agents_live=live_count,
        agents_hybrid=hybrid_count,
        agents_plugin_ready=plugin_count,
        total_execution_ms=total_ms,
        agent_results=ctx.agent_outputs,
        markdown_report=ctx.markdown_report,
        next_steps_vi=ctx.next_steps_vi,
    )
