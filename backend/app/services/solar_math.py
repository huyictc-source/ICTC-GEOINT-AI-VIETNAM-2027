"""Pure-Python NOAA Solar Position Calculator for GEOINT Shadow Analysis.

Computes solar elevation angle, solar azimuth (degrees clockwise from North),
expected shadow azimuth, and shadow length ratio (L / H = 1 / tan(elevation)).
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any


def parse_iso_timestamp(timestamp_iso: str) -> datetime:
    cleaned = timestamp_iso.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        # Default to Vietnam Standard Time (UTC+7) if naive
        from datetime import timedelta

        dt = dt.replace(tzinfo=timezone(timedelta(hours=7)))
    return dt


def calculate_solar_position(
    latitude: float,
    longitude: float,
    timestamp_iso: str,
    observed_shadow_azimuth: float | None = None,
) -> dict[str, Any]:
    """Calculate solar position using NOAA astronomical equations."""
    dt = parse_iso_timestamp(timestamp_iso)
    dt_utc = dt.astimezone(timezone.utc)

    # Julian Day calculation
    year = dt_utc.year
    month = dt_utc.month
    day = dt_utc.day
    hour_utc = (
        dt_utc.hour
        + dt_utc.minute / 60.0
        + dt_utc.second / 3600.0
        + dt_utc.microsecond / 3_600_000_000.0
    )

    if month <= 2:
        year -= 1
        month += 12
    a = year // 100
    b = 2 - a + (a // 4)
    jd = (
        int(365.25 * (year + 4716))
        + int(30.6001 * (month + 1))
        + day
        + hour_utc / 24.0
        + b
        - 1524.5
    )

    # Julian Century
    t = (jd - 2451545.0) / 36525.0

    # Geometric mean longitude & anomaly of the sun (degrees)
    l0 = (280.46646 + t * (36000.76983 + 0.0003032 * t)) % 360.0
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    m_rad = math.radians(m)

    # Eccentricity of Earth's orbit
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)

    # Sun equation of center
    c = (
        math.sin(m_rad) * (1.914602 - t * (0.004817 + 0.000014 * t))
        + math.sin(2 * m_rad) * (0.019993 - 0.000101 * t)
        + math.sin(3 * m_rad) * 0.000289
    )
    true_long = l0 + c

    # Apparent longitude
    omega = 125.04 - 1934.136 * t
    app_long = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))

    # Obliquity of the ecliptic
    mean_obliq = (
        23.0 + (26.0 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60.0) / 60.0
    )
    obliq_corr = mean_obliq + 0.00256 * math.cos(math.radians(omega))

    # Solar declination
    sin_dec = math.sin(math.radians(obliq_corr)) * math.sin(math.radians(app_long))
    decl_rad = math.asin(max(-1.0, min(1.0, sin_dec)))

    # Equation of time (minutes)
    y = math.tan(math.radians(obliq_corr / 2.0)) ** 2
    l0_rad = math.radians(l0)
    eq_time = 4.0 * math.degrees(
        y * math.sin(2 * l0_rad)
        - 2 * e * math.sin(m_rad)
        + 4 * e * y * math.sin(m_rad) * math.cos(2 * l0_rad)
        - 0.5 * y * y * math.sin(4 * l0_rad)
        - 1.25 * e * e * math.sin(2 * m_rad)
    )

    # True solar time (minutes)
    tst = (hour_utc * 60.0 + eq_time + 4.0 * longitude) % 1440.0
    hour_angle_deg = tst / 4.0 - 180.0
    if hour_angle_deg < -180.0:
        hour_angle_deg += 360.0

    lat_rad = math.radians(latitude)
    ha_rad = math.radians(hour_angle_deg)

    # Solar zenith and elevation
    cos_zenith = math.sin(lat_rad) * math.sin(decl_rad) + math.cos(lat_rad) * math.cos(
        decl_rad
    ) * math.cos(ha_rad)
    cos_zenith = max(-1.0, min(1.0, cos_zenith))
    zenith_rad = math.acos(cos_zenith)
    elevation_deg = 90.0 - math.degrees(zenith_rad)

    # Solar azimuth (clockwise from North)
    denom = math.cos(lat_rad) * math.sin(zenith_rad)
    if abs(denom) < 1e-9:
        azimuth_deg = 180.0
    else:
        cos_az = (math.sin(lat_rad) * cos_zenith - math.sin(decl_rad)) / denom
        cos_az = max(-1.0, min(1.0, cos_az))
        az_base = math.degrees(math.acos(cos_az))
        if hour_angle_deg > 0:
            azimuth_deg = (az_base + 180.0) % 360.0
        else:
            azimuth_deg = (540.0 - az_base) % 360.0

    expected_shadow_az = (azimuth_deg + 180.0) % 360.0
    is_daylight = elevation_deg > 0.0
    shadow_ratio = (
        round(1.0 / math.tan(math.radians(elevation_deg)), 3)
        if elevation_deg > 1.0
        else None
    )

    result: dict[str, Any] = {
        "latitude": round(latitude, 6),
        "longitude": round(longitude, 6),
        "timestamp_iso": dt.isoformat(),
        "solar_elevation_deg": round(elevation_deg, 2),
        "solar_azimuth_deg": round(azimuth_deg, 2),
        "expected_shadow_azimuth_deg": round(expected_shadow_az, 2),
        "shadow_length_ratio": shadow_ratio,
        "is_daylight": is_daylight,
        "shadow_match_delta_deg": None,
        "shadow_consistency": None,
    }

    if observed_shadow_azimuth is not None:
        raw_delta = abs(observed_shadow_azimuth - expected_shadow_az) % 360.0
        delta = min(raw_delta, 360.0 - raw_delta)
        result["shadow_match_delta_deg"] = round(delta, 2)
        if not is_daylight:
            result["shadow_consistency"] = "Mâu thuẫn: thời điểm tính toán là ban đêm nhưng có bóng nắng."
        elif delta <= 15.0:
            result["shadow_consistency"] = "Khớp cao (sai lệch ≤ 15°)."
        elif delta <= 35.0:
            result["shadow_consistency"] = "Khớp trung bình (sai lệch 15°–35°)."
        else:
            result["shadow_consistency"] = "Mâu thuẫn hướng bóng nắng (sai lệch > 35°)."

    return result
