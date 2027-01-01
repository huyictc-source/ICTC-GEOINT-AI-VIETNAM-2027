"""FastAPI Application — ICTC GEOINT AI VIETNAM PROFESSIONAL 2027."""

from __future__ import annotations

import io
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from PIL import Image, UnidentifiedImageError

from app.agents.orchestrator import list_agent_catalog, run_geoint_pipeline
from app.core.config import get_settings
from app.data.vietnam_geo_brain import (
    VIETNAM_BBOX,
    VIETNAM_PROVINCES,
    strip_vietnamese_diacritics,
)
from app.models.schemas import (
    AgentDescriptor,
    AnalysisSummary,
    CaseHistoryItem,
    SolarCalculationRequest,
    SolarCalculationResponse,
)
from app.services.database import (
    get_case_record,
    init_db,
    list_case_records,
    save_case_record,
)
from app.services.depth_service import detect_available_depth_engine
from app.services.face_privacy_service import (
    anonymize_image_faces_and_exif,
    detect_available_face_engine,
)
from app.services.image_forensics import strip_image_metadata
from app.services.ocr_service import detect_available_ocr_engine
from app.services.solar_math import calculate_solar_position

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Hệ thống điều tra & định vị ảnh nguồn mở Việt Nam (20 AI Agents, Vietnam Geo Brain, "
        "EXIF/ELA Forensics, NOAA Solar Shadow, OCR Pluggable, OSM Overpass QL)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get(f"{settings.api_prefix}/health")
async def health_check() -> dict:
    import httpx

    ollama_status = "offline"
    ollama_models: list[str] = []
    try:
        async with httpx.AsyncClient(timeout=0.6) as client:
            resp = await client.get(f"{settings.ollama_base_url}/api/tags")
            if resp.status_code == 200:
                ollama_status = "online"
                ollama_models = [
                    m.get("name", "") for m in resp.json().get("models", []) if m.get("name")
                ]
    except Exception:
        pass

    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "agents_total": 20,
        "vietnam_provinces_loaded": len(VIETNAM_PROVINCES),
        "ocr_engine_detected": detect_available_ocr_engine() or "unavailable",
        "depth_engine_detected": detect_available_depth_engine() or "unavailable",
        "face_privacy_engine_detected": detect_available_face_engine() or "unavailable",
        "ollama_status": ollama_status,
        "ollama_models": ollama_models,
        "privacy_default": settings.default_privacy_mode,
    }


@app.get(f"{settings.api_prefix}/agents", response_model=list[AgentDescriptor])
async def get_agents() -> list[AgentDescriptor]:
    return list_agent_catalog()


@app.get(f"{settings.api_prefix}/geo-brain/provinces")
async def search_vietnam_geo_brain(q: str = "", region: str = "") -> dict:
    q_norm = strip_vietnamese_diacritics(q) if q else ""
    r_norm = strip_vietnamese_diacritics(region) if region else ""
    results = []
    for p in VIETNAM_PROVINCES:
        if r_norm and r_norm not in strip_vietnamese_diacritics(p.region):
            continue
        if q_norm:
            haystack = " ".join(
                [
                    strip_vietnamese_diacritics(p.name),
                    *p.aliases,
                    *p.plates,
                    *p.phone_codes,
                    *p.highways,
                ]
            ).lower()
            if q_norm not in haystack:
                continue
        results.append(
            {
                "code": p.code,
                "name": p.name,
                "region": p.region,
                "lat": p.lat,
                "lon": p.lon,
                "plates": list(p.plates),
                "phone_codes": list(p.phone_codes),
                "postal_prefixes": list(p.postal_prefixes),
                "terrain": list(p.terrain),
                "biomes": list(p.biomes),
                "elevation_m": list(p.elevation_m),
                "highways": list(p.highways),
                "merged_from": list(p.merged_from),
            }
        )
    return {"bbox": VIETNAM_BBOX, "count": len(results), "provinces": results}


@app.post(f"{settings.api_prefix}/tools/solar", response_model=SolarCalculationResponse)
async def compute_solar(payload: SolarCalculationRequest) -> SolarCalculationResponse:
    try:
        res = calculate_solar_position(
            latitude=payload.latitude,
            longitude=payload.longitude,
            timestamp_iso=payload.timestamp_iso,
            observed_shadow_azimuth=payload.observed_shadow_azimuth,
        )
        return SolarCalculationResponse(**res)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Thời gian ISO không hợp lệ: {exc}") from exc


@app.post(f"{settings.api_prefix}/tools/strip-exif")
async def strip_exif_endpoint(file: UploadFile = File(...)) -> Response:
    raw = await file.read()
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Tệp vượt quá dung lượng cho phép.")
    try:
        img = Image.open(io.BytesIO(raw))
        cleaned = strip_image_metadata(img)
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=400, detail="Tệp không phải định dạng ảnh hợp lệ.") from exc
    return Response(
        content=cleaned,
        media_type="image/jpeg",
        headers={"Content-Disposition": f'attachment; filename="clean_{file.filename or "image.jpg"}"'},
    )


@app.post(f"{settings.api_prefix}/tools/anonymize-image")
async def anonymize_image_endpoint(file: UploadFile = File(...)) -> Response:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Tệp tải lên rỗng.")
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Tệp vượt quá dung lượng cho phép.")
    try:
        img = Image.open(io.BytesIO(raw))
        img.load()
        cleaned, faces_blurred, engine_used = anonymize_image_faces_and_exif(img)
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=400, detail="Tệp không phải định dạng ảnh hợp lệ.") from exc
    return Response(
        content=cleaned,
        media_type="image/jpeg",
        headers={
            "Content-Disposition": f'attachment; filename="anon_{file.filename or "image.jpg"}"',
            "X-Faces-Blurred": str(faces_blurred),
            "X-Privacy-Engine": engine_used,
            "Access-Control-Expose-Headers": "X-Faces-Blurred, X-Privacy-Engine",
        },
    )


@app.post(f"{settings.api_prefix}/analyze", response_model=AnalysisSummary)
async def analyze_image(
    file: UploadFile = File(...),
    manual_text_clues: str = Form(default=""),
    observed_timestamp_iso: str | None = Form(default=None),
    observed_shadow_azimuth: float | None = Form(default=None),
    privacy_mode: bool = Form(default=True),
    enable_live_osint: bool = Form(default=False),
    enable_local_vlm: bool = Form(default=False),
    gemini_api_key: str | None = Form(default=None),
) -> AnalysisSummary:
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Tệp tải lên rỗng.")
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"Dung lượng ảnh vượt quá giới hạn {settings.max_upload_mb} MB.",
        )

    try:
        summary = await run_geoint_pipeline(
            raw_bytes=raw,
            filename=file.filename or "uploaded_image.jpg",
            manual_text_clues=manual_text_clues,
            observed_timestamp_iso=observed_timestamp_iso or None,
            observed_shadow_azimuth=observed_shadow_azimuth,
            privacy_mode=privacy_mode,
            enable_live_osint=enable_live_osint,
            enable_local_vlm=enable_local_vlm,
            gemini_api_key=gemini_api_key,
        )
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=400, detail="Không thể giải mã tệp ảnh tải lên.") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Tham số đầu vào không hợp lệ: {exc}") from exc

    await save_case_record(summary.model_dump(mode="json"))
    return summary


@app.get(f"{settings.api_prefix}/cases", response_model=list[CaseHistoryItem])
async def list_cases(limit: int = 20) -> list[CaseHistoryItem]:
    rows = await list_case_records(limit=max(1, min(limit, 100)))
    return [CaseHistoryItem(**r) for r in rows]


@app.get(f"{settings.api_prefix}/cases/{{case_id}}")
async def get_case(case_id: str) -> dict:
    record = await get_case_record(case_id)
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ điều tra.")
    return record


if settings.static_dir:
    _static_path = Path(settings.static_dir)
    if _static_path.is_dir() and (_static_path / "index.html").is_file():
        app.mount("/", StaticFiles(directory=str(_static_path), html=True), name="frontend")
