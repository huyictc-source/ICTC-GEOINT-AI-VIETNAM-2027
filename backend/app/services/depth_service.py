"""Pluggable 3D Monocular Depth & Focal Length Service.

Engine priority:
1. Apple Depth Pro 2 (`ml-depth-pro-2` / `depth_pro`) when installed with PyTorch (GPU/CPU):
   Provides metric depth in meters + camera focal length estimation without EXIF.
2. Depth Anything V2 Small Quantized ONNX (`depth_anything_v2_vits_q8.onnx`, 26 MB):
   Runs offline on CPU via `onnxruntime` (already bundled), producing sharp relative 3D
   depth maps to distinguish near urban buildings from distant mountains/horizons.
3. Honest `unavailable` fallback when no depth engine/model is present (never fabricates depth).
"""

from __future__ import annotations

import base64
import importlib.util
import io
import sys
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

_DEPTH_CACHE: dict[str, Any] = {}
ONNX_FILENAME = "depth_anything_v2_vits_q8.onnx"


def _resolve_onnx_model_path() -> Path | None:
    candidates: list[Path] = []
    # PyInstaller frozen bundle
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "models" / ONNX_FILENAME)
    candidates.append(Path(sys.executable).resolve().parent / "_internal" / "models" / ONNX_FILENAME)
    # Source / dev workspace
    backend_root = Path(__file__).resolve().parents[2]
    candidates.append(backend_root / "models" / ONNX_FILENAME)
    candidates.append(Path.cwd() / "backend" / "models" / ONNX_FILENAME)
    candidates.append(Path.cwd() / "models" / ONNX_FILENAME)

    for p in candidates:
        if p.is_file():
            return p
    return None


def detect_available_depth_engine() -> str | None:
    if importlib.util.find_spec("depth_pro") is not None or importlib.util.find_spec("depth_pro_2") is not None:
        return "apple_depth_pro_2"
    if importlib.util.find_spec("onnxruntime") is not None and _resolve_onnx_model_path() is not None:
        return "depth_anything_v2_onnx"
    return None


def _colorize_depth_heatmap(norm_depth: np.ndarray, target_size: tuple[int, int]) -> str:
    """Render normalized depth [0=far, 1=near] into an Inferno-like RGB heatmap PNG data URL."""
    d = np.clip(norm_depth, 0.0, 1.0)
    # Smooth 4-stop perceptual palette: deep navy (far) -> purple -> orange -> bright yellow (near)
    r = np.clip(1.6 * d - 0.15, 0.0, 1.0)
    g = np.clip(1.8 * (d - 0.35), 0.0, 1.0)
    b = np.clip(0.85 * np.sin(d * np.pi * 0.9) + 0.18 * (1.0 - d), 0.0, 1.0)
    rgb = np.stack([r * 255.0, g * 255.0, b * 255.0], axis=-1).astype(np.uint8)
    img = Image.fromarray(rgb, mode="RGB")
    w, h = target_size
    scale = min(1.0, 480.0 / max(1, max(w, h)))
    img = img.resize((max(64, int(w * scale)), max(64, int(h * scale))), Image.Resampling.BILINEAR)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _summarize_depth_map(norm_near: np.ndarray) -> dict[str, float]:
    """Compute interpretable 3D spatial ratios from normalized nearness map [0=far, 1=near]."""
    h = norm_near.shape[0]
    upper_half = norm_near[: max(1, h // 2), :]
    return {
        "foreground_ratio": round(float(np.mean(norm_near >= 0.65)), 3),
        "midground_ratio": round(float(np.mean((norm_near >= 0.30) & (norm_near < 0.65))), 3),
        "far_background_ratio": round(float(np.mean(norm_near < 0.30)), 3),
        "upper_half_far_ratio": round(float(np.mean(upper_half < 0.32)), 3),
        "depth_contrast_std": round(float(np.std(norm_near)), 3),
    }


def _get_onnx_session(model_path: Path):
    if "onnx_sess" not in _DEPTH_CACHE:
        import onnxruntime as ort  # type: ignore

        _DEPTH_CACHE["onnx_sess"] = ort.InferenceSession(
            str(model_path), providers=["CPUExecutionProvider"]
        )
    return _DEPTH_CACHE["onnx_sess"]


def run_depth_estimation(image: Image.Image) -> dict[str, Any]:
    engine = detect_available_depth_engine()
    if engine is None:
        return {
            "engine": "unavailable",
            "available": False,
            "is_metric": False,
            "depth_heatmap_data_url": None,
            "message_vi": (
                "Chưa nạp mô hình ước lượng độ sâu 3D (Depth Anything V2 ONNX hoặc Apple Depth Pro 2)."
            ),
        }

    rgb = image.convert("RGB")

    # 1. Apple Depth Pro 2 (when installed in a GPU/PyTorch environment)
    if engine == "apple_depth_pro_2":
        try:
            import torch  # type: ignore
            import depth_pro  # type: ignore

            if "depth_pro_model" not in _DEPTH_CACHE:
                model, transform = depth_pro.create_model_and_transforms()
                model.eval()
                _DEPTH_CACHE["depth_pro_model"] = (model, transform)
            model, transform = _DEPTH_CACHE["depth_pro_model"]
            tensor = transform(rgb)
            with torch.no_grad():
                pred = model.infer(tensor)
            depth_m = pred["depth"].detach().cpu().numpy().astype(np.float32)
            focal_px = float(pred["focallength_px"].item()) if "focallength_px" in pred else None
            inv = 1.0 / np.clip(depth_m, 0.2, 200.0)
            p2, p98 = float(np.percentile(inv, 2)), float(np.percentile(inv, 98))
            norm_near = np.clip((inv - p2) / max(1e-5, p98 - p2), 0.0, 1.0)
            stats = _summarize_depth_map(norm_near)
            heatmap = _colorize_depth_heatmap(norm_near, rgb.size)
            return {
                "engine": "apple_depth_pro_2",
                "available": True,
                "is_metric": True,
                "metric_depth_median_m": round(float(np.median(depth_m)), 2),
                "metric_depth_p95_m": round(float(np.percentile(depth_m, 95)), 2),
                "estimated_focal_length_px": round(focal_px, 1) if focal_px else None,
                **stats,
                "depth_heatmap_data_url": heatmap,
                "message_vi": (
                    f"Apple Depth Pro 2 ước lượng độ sâu thực (trung vị {float(np.median(depth_m)):.1f} m"
                    + (f", tiêu cự ~{focal_px:.0f} px)." if focal_px else ").")
                ),
            }
        except Exception as exc:
            # Fall through to ONNX if available
            onnx_path = _resolve_onnx_model_path()
            if onnx_path is None:
                return {
                    "engine": "apple_depth_pro_2",
                    "available": False,
                    "is_metric": False,
                    "depth_heatmap_data_url": None,
                    "message_vi": f"Lỗi chạy Apple Depth Pro 2: {exc}",
                }

    # 2. Depth Anything V2 Small Quantized ONNX (CPU offline)
    model_path = _resolve_onnx_model_path()
    if model_path is None:
        return {
            "engine": "unavailable",
            "available": False,
            "is_metric": False,
            "depth_heatmap_data_url": None,
            "message_vi": "Không tìm thấy tệp mô hình ONNX độ sâu 3D.",
        }

    try:
        sess = _get_onnx_session(model_path)
        # 392x392 (28 * 14) gives fast ~0.6s CPU inference with crisp object boundaries
        inp_size = 392
        resized = rgb.resize((inp_size, inp_size), Image.Resampling.BILINEAR)
        arr = np.asarray(resized, dtype=np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        arr = (arr - mean) / std
        tensor = np.transpose(arr, (2, 0, 1))[None, ...]  # (1, 3, 392, 392)

        out = sess.run(None, {"pixel_values": tensor})[0][0]  # (392, 392), higher = closer
        p2, p98 = float(np.percentile(out, 2)), float(np.percentile(out, 98))
        norm_near = np.clip((out - p2) / max(1e-5, p98 - p2), 0.0, 1.0)
        stats = _summarize_depth_map(norm_near)
        heatmap = _colorize_depth_heatmap(norm_near, rgb.size)

        return {
            "engine": "depth_anything_v2_onnx",
            "available": True,
            "is_metric": False,
            **stats,
            "depth_heatmap_data_url": heatmap,
            "message_vi": (
                f"Depth Anything V2 (ONNX CPU): tiền cảnh {stats['foreground_ratio']*100:.1f}%, "
                f"hậu cảnh xa {stats['far_background_ratio']*100:.1f}%."
            ),
        }
    except Exception as exc:
        return {
            "engine": "depth_anything_v2_onnx",
            "available": False,
            "is_metric": False,
            "depth_heatmap_data_url": None,
            "message_vi": f"Lỗi chạy Depth Anything V2 ONNX: {exc}",
        }
