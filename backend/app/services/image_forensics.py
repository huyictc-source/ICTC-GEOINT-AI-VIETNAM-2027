"""Real open-source image forensics, EXIF decoding, colorimetry, vegetation & terrain metrics."""

from __future__ import annotations

import base64
import hashlib
import io
from typing import Any

import numpy as np
from PIL import ExifTags, Image, ImageChops

EDITING_SOFTWARE_KEYWORDS = (
    "photoshop",
    "gimp",
    "lightroom",
    "snapseed",
    "midjourney",
    "stable diffusion",
    "dall-e",
    "comfyui",
    "canva",
    "picsart",
    "meitu",
)


def compute_sha256(raw_bytes: bytes) -> str:
    return hashlib.sha256(raw_bytes).hexdigest()


def compute_dhash(image: Image.Image, hash_size: int = 8) -> str:
    """Compute 64-bit difference perceptual hash (dHash)."""
    gray = image.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.LANCZOS)
    pixels = np.asarray(gray, dtype=np.int16)
    diff = pixels[:, 1:] > pixels[:, :-1]
    bits = "".join("1" if b else "0" for b in diff.flatten())
    return f"{int(bits, 2):016x}"


def _rational_to_float(value: Any) -> float | None:
    try:
        if hasattr(value, "numerator") and hasattr(value, "denominator"):
            return float(value.numerator) / float(value.denominator) if value.denominator else None
        if isinstance(value, tuple) and len(value) == 2:
            return float(value[0]) / float(value[1]) if value[1] else None
        return float(value)
    except Exception:
        return None


def _dms_to_decimal(dms: Any, ref: str | None) -> float | None:
    if not dms or len(dms) != 3:
        return None
    d = _rational_to_float(dms[0])
    m = _rational_to_float(dms[1])
    s = _rational_to_float(dms[2])
    if d is None or m is None or s is None:
        return None
    dec = d + (m / 60.0) + (s / 3600.0)
    if ref and str(ref).upper() in ("S", "W"):
        dec = -dec
    return round(dec, 6)


def extract_exif_metadata(image: Image.Image) -> dict[str, Any]:
    """Extract real EXIF metadata including GPS coordinates, camera info, timestamps, software."""
    exif_raw = image.getexif()
    tags: dict[str, Any] = {}
    gps_data: dict[str, Any] = {}

    if exif_raw:
        for tag_id, value in exif_raw.items():
            tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if isinstance(value, bytes):
                try:
                    value = value.decode("utf-8", errors="ignore").strip("\x00")
                except Exception:
                    value = str(value[:64])
            tags[tag_name] = str(value) if not isinstance(value, (int, float, str)) else value

        # Extract EXIF SubIFD (DateTimeOriginal, FocalLength, ISO, etc.)
        try:
            exif_ifd = exif_raw.get_ifd(ExifTags.IFD.Exif)
            for sub_id, sub_val in exif_ifd.items():
                sub_name = ExifTags.TAGS.get(sub_id, str(sub_id))
                if isinstance(sub_val, bytes):
                    sub_val = sub_val.decode("utf-8", errors="ignore").strip("\x00")
                tags[sub_name] = (
                    str(sub_val) if not isinstance(sub_val, (int, float, str)) else sub_val
                )
        except Exception:
            pass

        # Extract GPS IFD
        try:
            gps_ifd = exif_raw.get_ifd(ExifTags.IFD.GPSInfo)
            for gps_id, gps_val in gps_ifd.items():
                gps_name = ExifTags.GPSTAGS.get(gps_id, str(gps_id))
                gps_data[gps_name] = gps_val
        except Exception:
            pass

    lat = _dms_to_decimal(gps_data.get("GPSLatitude"), gps_data.get("GPSLatitudeRef"))
    lon = _dms_to_decimal(gps_data.get("GPSLongitude"), gps_data.get("GPSLongitudeRef"))
    alt = _rational_to_float(gps_data.get("GPSAltitude"))
    if alt is not None and gps_data.get("GPSAltitudeRef") in (1, b"\x01"):
        alt = -alt
    img_direction = _rational_to_float(gps_data.get("GPSImgDirection"))

    software = str(tags.get("Software", "")).strip()
    editing_detected = any(kw in software.lower() for kw in EDITING_SOFTWARE_KEYWORDS)

    datetime_original = tags.get("DateTimeOriginal") or tags.get("DateTime")
    iso_timestamp = None
    if isinstance(datetime_original, str) and len(datetime_original) >= 19:
        # Convert EXIF 'YYYY:MM:DD HH:MM:SS' -> ISO8601
        raw_dt = datetime_original[:19]
        if raw_dt[4] == ":" and raw_dt[7] == ":":
            iso_timestamp = f"{raw_dt[:4]}-{raw_dt[5:7]}-{raw_dt[8:10]}T{raw_dt[11:19]}+07:00"

    return {
        "has_exif": bool(tags or gps_data),
        "camera_make": tags.get("Make"),
        "camera_model": tags.get("Model"),
        "lens_model": tags.get("LensModel"),
        "software": software or None,
        "editing_software_detected": editing_detected,
        "datetime_original": datetime_original,
        "timestamp_iso": iso_timestamp,
        "gps": {
            "has_gps": lat is not None and lon is not None,
            "latitude": lat,
            "longitude": lon,
            "altitude_m": round(alt, 2) if alt is not None else None,
            "img_direction_deg": round(img_direction, 2) if img_direction is not None else None,
        },
        "tag_count": len(tags),
        "raw_tags_sample": {k: tags[k] for k in list(tags.keys())[:25]},
    }


def compute_ela_metrics(image: Image.Image, quality: int = 90) -> dict[str, Any]:
    """Compute real Error Level Analysis (ELA) metrics via JPEG recompression diff."""
    rgb = image.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    recompressed = Image.open(buf).convert("RGB")

    diff = ImageChops.difference(rgb, recompressed)
    arr = np.asarray(diff, dtype=np.float32)
    mean_ela = float(np.mean(arr))
    std_ela = float(np.std(arr))
    p99_ela = float(np.percentile(arr, 99))
    max_ela = float(np.max(arr))

    # High variance between p99 and mean can indicate localized splicing/retouching
    anomaly_ratio = round(p99_ela / (mean_ela + 1e-5), 2)
    suspicion = "low"
    if anomaly_ratio > 8.5 and p99_ela > 25.0:
        suspicion = "high"
    elif anomaly_ratio > 5.5 and p99_ela > 15.0:
        suspicion = "medium"

    # Generate visual amplified ELA heatmap PNG (downscaled <= 480px for fast UI preview)
    scale = 255.0 / max(15.0, p99_ela)
    amplified = np.clip(arr * scale, 0, 255).astype(np.uint8)
    # Apply pseudo-color thermal map (dark navy -> cyan -> yellow -> red) from luminance of diff
    intensity = np.mean(amplified, axis=2)
    heat = np.zeros_like(amplified)
    heat[:, :, 0] = np.clip((intensity - 85) * 3.0, 0, 255).astype(np.uint8)  # R
    heat[:, :, 1] = np.clip(255 - np.abs(intensity - 140) * 2.2, 0, 255).astype(np.uint8)  # G
    heat[:, :, 2] = np.clip(200 - intensity * 1.4, 20, 220).astype(np.uint8)  # B
    heat_img = Image.fromarray(heat, mode="RGB")
    heat_img.thumbnail((480, 480), Image.Resampling.BILINEAR)
    heat_buf = io.BytesIO()
    heat_img.save(heat_buf, format="PNG", optimize=True)
    heatmap_data_url = "data:image/png;base64," + base64.b64encode(heat_buf.getvalue()).decode("ascii")

    return {
        "ela_mean": round(mean_ela, 3),
        "ela_std": round(std_ela, 3),
        "ela_p99": round(p99_ela, 3),
        "ela_max": round(max_ela, 3),
        "ela_anomaly_ratio": anomaly_ratio,
        "tampering_suspicion": suspicion,
        "ela_heatmap_data_url": heatmap_data_url,
    }


def analyze_visual_metrics(image: Image.Image) -> dict[str, Any]:
    """Compute real pixel-level colorimetry, lighting, vegetation, soil, skyline & edge density."""
    rgb = image.convert("RGB")
    # Downscale to max 512px for fast deterministic NumPy computation
    thumb = rgb.copy()
    thumb.thumbnail((512, 512), Image.Resampling.BILINEAR)
    arr = np.asarray(thumb, dtype=np.float32)
    h, w, _ = arr.shape

    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    mean_lum = float(np.mean(luminance))
    std_lum = float(np.std(luminance))

    # Day / dusk / night classification
    if mean_lum < 45:
        lighting_phase = "night_or_very_dark"
    elif mean_lum < 85:
        lighting_phase = "dusk_or_indoor_dim"
    else:
        lighting_phase = "daylight_or_well_lit"

    # Approximate color temperature (warm vs cool bias)
    rb_ratio = float((np.mean(r) + 1.0) / (np.mean(b) + 1.0))
    approx_kelvin = int(max(2500, min(9500, 6500 / (rb_ratio**0.85))))

    # Sky estimation (top 40% pixels with bright blue/gray-white profile)
    top_slice = arr[: max(1, int(h * 0.4)), :, :]
    tr, tg, tb = top_slice[:, :, 0], top_slice[:, :, 1], top_slice[:, :, 2]
    sky_mask = (tb > 110) & (tb >= tr * 0.92) & ((tr + tg + tb) / 3.0 > 110)
    sky_ratio_top = float(np.mean(sky_mask))

    # Excess Green Index (ExG = 2G - R - B) normalized for vegetation coverage
    exg = (2.0 * g - r - b) / 255.0
    veg_mask = (exg > 0.08) & (g > 45)
    vegetation_ratio = float(np.mean(veg_mask))

    # Reddish/basalt soil index (Tây Nguyên red soil / brick / clay heuristic)
    soil_mask = (r > 95) & (r > g * 1.25) & (g > b * 1.1) & (b < 110)
    red_soil_ratio = float(np.mean(soil_mask))

    # Urban / structural edge density using simple gradient magnitude
    gx = np.abs(np.diff(luminance, axis=1))
    gy = np.abs(np.diff(luminance, axis=0))
    edge_density = float((np.mean(gx > 18) + np.mean(gy > 18)) / 2.0)

    # Skyline roughness proxy (vertical gradient peak position variance across columns in top 60%)
    upper_lum = luminance[: max(2, int(h * 0.6)), :]
    v_grad = np.abs(np.diff(upper_lum, axis=0))
    horizon_indices = np.argmax(v_grad, axis=0) / max(1, upper_lum.shape[0])
    horizon_std = float(np.std(horizon_indices))

    # Atmospheric haze proxy (dark channel mean — higher implies mist/haze/overcast)
    dark_channel = np.minimum(np.minimum(r, g), b)
    haze_index = float(np.mean(dark_channel) / 255.0)

    return {
        "width": image.width,
        "height": image.height,
        "aspect_ratio": round(image.width / max(1, image.height), 3),
        "mean_luminance": round(mean_lum, 2),
        "contrast_std": round(std_lum, 2),
        "lighting_phase": lighting_phase,
        "approx_color_temp_k": approx_kelvin,
        "sky_ratio_top40": round(sky_ratio_top, 3),
        "vegetation_exg_ratio": round(vegetation_ratio, 3),
        "red_soil_ratio": round(red_soil_ratio, 3),
        "structural_edge_density": round(edge_density, 3),
        "horizon_roughness_std": round(horizon_std, 3),
        "haze_dark_channel_index": round(haze_index, 3),
    }


def strip_image_metadata(image: Image.Image) -> bytes:
    """Create a privacy-safe copy of the image with all EXIF/metadata stripped."""
    clean = Image.fromarray(np.asarray(image.convert("RGB")))
    out = io.BytesIO()
    clean.save(out, format="JPEG", quality=92)
    return out.getvalue()
