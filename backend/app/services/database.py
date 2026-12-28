"""Async SQLite/PostgreSQL persistence for GEOINT investigation cases & audit trails.

Privacy-by-design: raw images are NOT persisted in the database; only cryptographic hashes,
structured evidence summaries, and audit metadata are recorded.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, Integer, String, Text, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


class InvestigationCase(Base):
    __tablename__ = "investigation_cases"

    case_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    filename: Mapped[str] = mapped_column(String(255))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    dhash: Mapped[str] = mapped_column(String(32))
    verdict: Mapped[str] = mapped_column(String(48))
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0)
    primary_province: Mapped[str | None] = mapped_column(String(128), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    privacy_mode: Mapped[int] = mapped_column(Integer, default=1)
    report_json: Mapped[str] = mapped_column(Text)


_settings = get_settings()
engine = create_async_engine(_settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def save_case_record(summary_dict: dict) -> None:
    primary = summary_dict.get("primary_location") or {}
    record = InvestigationCase(
        case_id=summary_dict["case_id"],
        filename=summary_dict["filename"],
        sha256=summary_dict["sha256"],
        dhash=summary_dict["dhash"],
        verdict=summary_dict["verdict"],
        overall_confidence=float(summary_dict["overall_confidence"]),
        primary_province=primary.get("province_name"),
        latitude=primary.get("latitude"),
        longitude=primary.get("longitude"),
        privacy_mode=1 if summary_dict.get("privacy_mode", True) else 0,
        report_json=json.dumps(summary_dict, ensure_ascii=False, default=str),
    )
    async with AsyncSessionLocal() as session:
        session.add(record)
        await session.commit()


async def list_case_records(limit: int = 20) -> list[dict]:
    async with AsyncSessionLocal() as session:
        stmt = (
            select(InvestigationCase)
            .order_by(InvestigationCase.created_at.desc())
            .limit(limit)
        )
        rows = (await session.execute(stmt)).scalars().all()
        return [
            {
                "case_id": r.case_id,
                "created_at": r.created_at.isoformat() if r.created_at else "",
                "filename": r.filename,
                "sha256": r.sha256,
                "verdict": r.verdict,
                "overall_confidence": r.overall_confidence,
                "primary_province": r.primary_province,
                "latitude": r.latitude,
                "longitude": r.longitude,
            }
            for r in rows
        ]


async def get_case_record(case_id: str) -> dict | None:
    async with AsyncSessionLocal() as session:
        row = await session.get(InvestigationCase, case_id)
        if not row:
            return None
        return json.loads(row.report_json)
