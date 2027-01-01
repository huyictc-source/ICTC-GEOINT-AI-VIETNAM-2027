"""Vietnam GEOINT Ground-Truth Evaluation Benchmark Harness.

Evaluates the 20-Agent pipeline against a labeled dataset manifest (JSON) of public Vietnam
landscape photos to compute calibrated Top-1 / Top-3 province accuracy, median Haversine km
error, abstain rate (INSUFFICIENT_EVIDENCE), and latency percentiles.

Manifest format (JSON list):
[
  {
    "image_path": "samples/hanoi_01.jpg",
    "true_province": "Hà Nội",
    "true_lat": 21.0285,
    "true_lon": 105.8542,
    "manual_text_clues": ""
  }
]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agents.orchestrator import run_geoint_pipeline
from app.data.vietnam_geo_brain import strip_vietnamese_diacritics


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    )
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(a)))


async def evaluate_manifest(manifest_path: Path, privacy_mode: bool = True) -> dict:
    items = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValueError("Manifest JSON phải là danh sách các mẫu ảnh.")

    total = len(items)
    top1_hits = 0
    top3_hits = 0
    abstained = 0
    km_errors: list[float] = []
    latencies_ms: list[float] = []
    details: list[dict] = []

    for row in items:
        img_path = Path(row["image_path"])
        if not img_path.is_absolute():
            img_path = (manifest_path.parent / img_path).resolve()
        raw = img_path.read_bytes()
        summary = await run_geoint_pipeline(
            raw_bytes=raw,
            filename=img_path.name,
            manual_text_clues=row.get("manual_text_clues", ""),
            privacy_mode=privacy_mode,
            enable_live_osint=not privacy_mode,
        )
        latencies_ms.append(summary.total_execution_ms)
        true_prov_norm = strip_vietnamese_diacritics(row["true_province"])
        cand_names = [strip_vietnamese_diacritics(c.province_name) for c in summary.candidates]

        if not cand_names:
            abstained += 1
        if cand_names and cand_names[0] == true_prov_norm:
            top1_hits += 1
        if true_prov_norm in cand_names[:3]:
            top3_hits += 1

        err_km = None
        if summary.primary_location and row.get("true_lat") is not None and row.get("true_lon") is not None:
            err_km = round(
                _haversine_km(
                    summary.primary_location.latitude,
                    summary.primary_location.longitude,
                    float(row["true_lat"]),
                    float(row["true_lon"]),
                ),
                2,
            )
            km_errors.append(err_km)

        details.append(
            {
                "image": img_path.name,
                "true_province": row["true_province"],
                "pred_top1": summary.primary_location.province_name if summary.primary_location else None,
                "verdict": summary.verdict,
                "confidence": summary.overall_confidence,
                "error_km": err_km,
                "latency_ms": summary.total_execution_ms,
            }
        )

    return {
        "total_samples": total,
        "top1_accuracy": round(top1_hits / total, 4) if total else 0.0,
        "top3_accuracy": round(top3_hits / total, 4) if total else 0.0,
        "abstain_rate": round(abstained / total, 4) if total else 0.0,
        "median_error_km": round(statistics.median(km_errors), 2) if km_errors else None,
        "median_latency_ms": round(statistics.median(latencies_ms), 1) if latencies_ms else None,
        "details": details,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Vietnam GEOINT Benchmark Runner")
    parser.add_argument("manifest", help="Path to benchmark manifest JSON")
    parser.add_argument("--live-osint", action="store_true", help="Allow live OSINT queries")
    args = parser.parse_args()
    report = asyncio.run(evaluate_manifest(Path(args.manifest), privacy_mode=not args.live_osint))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
