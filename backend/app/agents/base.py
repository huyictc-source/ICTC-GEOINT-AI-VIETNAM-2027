"""Base abstractions and shared context for the 20-Agent ICTC GEOINT pipeline."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from PIL import Image

from app.models.schemas import AgentDescriptor, AgentOutput, CapabilityMode, EvidenceItem


@dataclass
class AgentContext:
    case_id: str
    filename: str
    raw_bytes: bytes
    image: Image.Image
    manual_text_clues: str = ""
    observed_timestamp_iso: str | None = None
    observed_shadow_azimuth: float | None = None
    privacy_mode: bool = True
    enable_live_osint: bool = False
    enable_local_vlm: bool = False
    gemini_api_key: str | None = None
    # Shared blackboard written by upstream agents for downstream fusion/verification
    sha256: str = ""
    dhash: str = ""
    exif: dict[str, Any] = field(default_factory=dict)
    visual: dict[str, Any] = field(default_factory=dict)
    ela: dict[str, Any] = field(default_factory=dict)
    depth: dict[str, Any] = field(default_factory=dict)
    ocr_lines: list[str] = field(default_factory=list)
    combined_text: str = ""
    all_evidences: list[EvidenceItem] = field(default_factory=list)
    agent_outputs: list[AgentOutput] = field(default_factory=list)
    candidates: list[dict[str, Any]] = field(default_factory=list)
    contradictions: list[dict[str, Any]] = field(default_factory=list)
    verdict: str = "INSUFFICIENT_EVIDENCE"
    verdict_label_vi: str = "Chưa đủ bằng chứng định vị"
    overall_confidence: float = 0.0
    live_osint_used: bool = False
    markdown_report: str = ""
    next_steps_vi: list[str] = field(default_factory=list)


class BaseGeointAgent(ABC):
    agent_id: str
    code: str
    name_vi: str
    layer: str
    capability_mode: CapabilityMode
    description_vi: str
    open_source_stack: list[str]
    limitations_vi: str

    def descriptor(self) -> AgentDescriptor:
        return AgentDescriptor(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            description_vi=self.description_vi,
            open_source_stack=self.open_source_stack,
            limitations_vi=self.limitations_vi,
        )

    async def execute(self, ctx: AgentContext) -> AgentOutput:
        t0 = time.perf_counter()
        try:
            output = await self.run(ctx)
        except Exception as exc:
            elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
            output = AgentOutput(
                agent_id=self.agent_id,
                code=self.code,
                name_vi=self.name_vi,
                layer=self.layer,
                capability_mode=self.capability_mode,
                status="error",
                execution_ms=elapsed,
                summary_vi=f"Lỗi thực thi tác tử: {exc}",
                warnings=[str(exc)],
            )
        else:
            output.execution_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        ctx.all_evidences.extend(output.evidences)
        ctx.agent_outputs.append(output)
        return output

    @abstractmethod
    async def run(self, ctx: AgentContext) -> AgentOutput:
        raise NotImplementedError
