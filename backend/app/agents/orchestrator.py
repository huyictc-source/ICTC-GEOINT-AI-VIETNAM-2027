"""Orchestrator for the 20-Agent ICTC GEOINT AI VIETNAM PROFESSIONAL 2027 pipeline."""

from __future__ import annotations

import asyncio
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

    # Staged parallel execution: run independent CPU/IO agents concurrently while preserving
    # strict data dependencies and deterministic A01..A20 output order.
    by_id = {agent.agent_id: agent for agent in TWENTY_AGENTS}

    # Stage 1: Intake, EXIF, ELA, Colorimetry, OCR (all independent on raw image)
    await asyncio.gather(
        by_id["A01"].execute(ctx),
        by_id["A02"].execute(ctx),
        by_id["A03"].execute(ctx),
        by_id["A04"].execute(ctx),
        by_id["A05"].execute(ctx),
    )

    # Stage 2: Text/Clue Agents (depend on A05 combined_text)
    await asyncio.gather(
        by_id["A06"].execute(ctx),
        by_id["A07"].execute(ctx),
        by_id["A08"].execute(ctx),
        by_id["A13"].execute(ctx),
    )

    # Stage 3: Environmental, 3D Depth, Solar, GIS & VLM (depend on Stage 1-2 clues)
    await asyncio.gather(
        by_id["A09"].execute(ctx),
        by_id["A10"].execute(ctx),
        by_id["A11"].execute(ctx),
        by_id["A12"].execute(ctx),
        by_id["A14"].execute(ctx),
        by_id["A15"].execute(ctx),
        by_id["A16"].execute(ctx),
    )

    # Stage 4: Sequential Verification, Fusion, Contradiction Audit & Reporting
    for aid in ("A17", "A18", "A19", "A20"):
        await by_id[aid].execute(ctx)

    # Restore canonical A01..A20 order for deterministic UI & audit logs
    ctx.agent_outputs.sort(key=lambda o: o.agent_id)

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
