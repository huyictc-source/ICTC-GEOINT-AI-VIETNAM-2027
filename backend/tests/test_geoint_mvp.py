"""Automated test suite for ICTC GEOINT AI VIETNAM PROFESSIONAL 2027."""

from __future__ import annotations

import io
from PIL import ExifTags, Image
from fastapi.testclient import TestClient

from app.data.vietnam_geo_brain import (
    PLATE_TO_PROVINCE,
    PHONE_TO_PROVINCE,
    VIETNAM_PROVINCES,
    nearest_province,
)
from app.main import app
from app.services.image_forensics import extract_exif_metadata
from app.services.solar_math import calculate_solar_position


def _make_jpeg_bytes(
    color: tuple[int, int, int] = (120, 180, 220),
    with_hanoi_gps: bool = False,
    with_hcmc_gps: bool = False,
    datetime_original: str | None = None,
) -> bytes:
    img = Image.new("RGB", (320, 240), color=color)
    exif = Image.Exif()
    if datetime_original:
        exif[306] = datetime_original  # DateTime
    if with_hanoi_gps or with_hcmc_gps:
        # 34853 = GPSInfo IFD
        if with_hanoi_gps:
            # 21.0285 N, 105.8542 E
            lat_dms = (21.0, 1.0, 42.6)
            lon_dms = (105.0, 51.0, 15.12)
        else:
            # 10.7769 N, 106.7009 E
            lat_dms = (10.0, 46.0, 36.84)
            lon_dms = (106.0, 42.0, 3.24)
        exif[ExifTags.IFD.GPSInfo] = {
            1: "N",
            2: lat_dms,
            3: "E",
            4: lon_dms,
        }
    buf = io.BytesIO()
    if len(exif) > 0:
        img.save(buf, format="JPEG", exif=exif)
    else:
        img.save(buf, format="JPEG")
    return buf.getvalue()


def test_vietnam_geo_brain_completeness() -> None:
    assert len(VIETNAM_PROVINCES) == 63
    assert PLATE_TO_PROVINCE["29"].name == "Hà Nội"
    assert PLATE_TO_PROVINCE["43"].name == "Đà Nẵng"
    assert PLATE_TO_PROVINCE["51"].name == "TP. Hồ Chí Minh"
    assert PHONE_TO_PROVINCE["024"].name == "Hà Nội"
    assert PHONE_TO_PROVINCE["028"].name == "TP. Hồ Chí Minh"
    assert PHONE_TO_PROVINCE["0236"].name == "Đà Nẵng"

    prov, dist = nearest_province(16.0544, 108.2022)
    assert prov.name == "Đà Nẵng"
    assert dist < 1.0


def test_noaa_solar_math_accuracy() -> None:
    # Summer solstice near solar noon in Hanoi -> sun almost overhead (> 80 deg)
    noon = calculate_solar_position(21.0285, 105.8542, "2026-06-21T12:00:00+07:00")
    assert noon["is_daylight"] is True
    assert noon["solar_elevation_deg"] > 80.0

    # Midnight in Hanoi -> sun well below horizon
    midnight = calculate_solar_position(21.0285, 105.8542, "2026-06-21T00:00:00+07:00")
    assert midnight["is_daylight"] is False
    assert midnight["solar_elevation_deg"] < -20.0

    # Shadow consistency check
    morning = calculate_solar_position(
        21.0285,
        105.8542,
        "2026-06-21T08:30:00+07:00",
        observed_shadow_azimuth=260.0,
    )
    assert morning["shadow_match_delta_deg"] is not None
    assert morning["shadow_match_delta_deg"] < 20.0


def test_api_health_and_20_agents() -> None:
    with TestClient(app) as client:
        r_health = client.get("/api/v1/health")
        assert r_health.status_code == 200
        body = r_health.json()
        assert body["status"] == "ok"
        assert body["agents_total"] == 20
        assert body["vietnam_provinces_loaded"] == 63

        r_agents = client.get("/api/v1/agents")
        assert r_agents.status_code == 200
        agents = r_agents.json()
        assert len(agents) == 20
        assert agents[0]["agent_id"] == "A01"
        assert agents[-1]["agent_id"] == "A20"


def test_analyze_honest_no_evidence_no_fake_location() -> None:
    """When image has no EXIF and no clues, system MUST NOT invent a location."""
    raw = _make_jpeg_bytes(color=(90, 140, 80))
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/analyze",
            files={"file": ("plain_green.jpg", raw, "image/jpeg")},
            data={"privacy_mode": "true", "enable_live_osint": "false"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["agents_executed"] == 20
        assert data["verdict"] == "INSUFFICIENT_EVIDENCE"
        assert data["overall_confidence"] == 0.0
        assert data["candidates"] == []
        assert data["primary_location"] is None


def test_analyze_corroborated_hanoi_verified_high() -> None:
    raw = _make_jpeg_bytes(
        color=(160, 190, 230),
        with_hanoi_gps=True,
        datetime_original="2026:06:21 09:30:00",
    )
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/analyze",
            files={"file": ("hanoi_sample.jpg", raw, "image/jpeg")},
            data={
                "manual_text_clues": "Biển số 29A-456.78, ĐT 024 3825 9999, Hoàn Kiếm, Hà Nội",
                "privacy_mode": "true",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "VERIFIED_HIGH"
        assert data["primary_location"]["province_name"] == "Hà Nội"
        assert data["overall_confidence"] >= 0.85
        assert len(data["contradictions"]) == 0


def test_analyze_detects_gps_vs_text_contradiction() -> None:
    raw = _make_jpeg_bytes(with_hcmc_gps=True)
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/analyze",
            files={"file": ("conflict_sample.jpg", raw, "image/jpeg")},
            data={
                "manual_text_clues": "Hotline 024 3999 8888 tại Hà Nội",
                "privacy_mode": "true",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["verdict"] == "CONFLICT_DETECTED"
        assert len(data["contradictions"]) >= 1


def test_strip_exif_privacy_tool() -> None:
    raw = _make_jpeg_bytes(with_hanoi_gps=True, datetime_original="2026:06:21 09:30:00")
    assert extract_exif_metadata(Image.open(io.BytesIO(raw)))["gps"]["has_gps"] is True

    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/tools/strip-exif",
            files={"file": ("private.jpg", raw, "image/jpeg")},
        )
        assert resp.status_code == 200
        cleaned_meta = extract_exif_metadata(Image.open(io.BytesIO(resp.content)))
        assert cleaned_meta["has_exif"] is False
        assert cleaned_meta["gps"]["has_gps"] is False


def test_v2_ela_heatmap_landmarks_overpass_and_case_reload() -> None:
    raw = _make_jpeg_bytes(color=(130, 175, 210))
    with TestClient(app) as client:
        resp = client.post(
            "/api/v1/analyze",
            files={"file": ("danang_landmark.jpg", raw, "image/jpeg")},
            data={
                "manual_text_clues": "Khu vực Cầu Rồng, biển số 43A-888.88",
                "privacy_mode": "true",
                "enable_local_vlm": "true",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["ela_heatmap_data_url"].startswith("data:image/png;base64,")
        assert data["primary_location"]["province_name"] == "Đà Nẵng"

        a15 = next(a for a in data["agent_results"] if a["agent_id"] == "A15")
        assert "overpass-turbo.eu" in a15["findings"]["overpass_turbo_url"]

        # Verify case detail reload endpoint
        case_id = data["case_id"]
        r_case = client.get(f"/api/v1/cases/{case_id}")
        assert r_case.status_code == 200
        assert r_case.json()["case_id"] == case_id

