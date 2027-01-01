"""Offline Face Privacy Anonymization Service (OpenCV YuNet ONNX — MIT License).

Detects human faces completely offline on CPU (~227 KB model), applies strong adaptive
Gaussian blur over each detected face region, and strips all EXIF/GPS metadata before export.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image

YUNET_FILENAME = "face_detection_yunet_2023mar.onnx"


def _resolve_yunet_model_path() -> Path | None:
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "models" / YUNET_FILENAME)
    candidates.append(Path(sys.executable).resolve().parent / "_internal" / "models" / YUNET_FILENAME)
    backend_root = Path(__file__).resolve().parents[2]
    candidates.append(backend_root / "models" / YUNET_FILENAME)
    candidates.append(Path.cwd() / "backend" / "models" / YUNET_FILENAME)
    candidates.append(Path.cwd() / "models" / YUNET_FILENAME)

    for p in candidates:
        if p.is_file():
            return p
    return None


def detect_available_face_engine() -> str | None:
    try:
        import cv2  # noqa: F401
    except Exception:
        return None
    if _resolve_yunet_model_path() is not None:
        return "opencv_yunet_onnx"
    return None


def anonymize_image_faces_and_exif(image: Image.Image) -> tuple[bytes, int, str]:
    """Blur all detected human faces offline and strip all EXIF metadata.

    Returns (clean_jpeg_bytes, faces_blurred_count, engine_used).
    """
    rgb = image.convert("RGB")
    model_path = _resolve_yunet_model_path()
    faces_blurred = 0
    engine_used = "exif_only"

    if model_path is not None:
        try:
            import cv2  # type: ignore

            bgr = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR)
            h, w = bgr.shape[:2]
            # Resize detection pass if image is huge to keep CPU latency fast
            scale = min(1.0, 1280.0 / max(1, max(w, h)))
            det_w = max(64, int(w * scale))
            det_h = max(64, int(h * scale))
            det_img = cv2.resize(bgr, (det_w, det_h)) if scale < 1.0 else bgr

            detector = cv2.FaceDetectorYN_create(
                str(model_path), "", (det_w, det_h), 0.55, 0.3, 5000
            )
            _, faces = detector.detect(det_img)
            engine_used = "opencv_yunet_onnx"

            if faces is not None and len(faces) > 0:
                inv_scale = 1.0 / scale
                for f in faces:
                    x, y, fw, fh = (
                        int(f[0] * inv_scale),
                        int(f[1] * inv_scale),
                        int(f[2] * inv_scale),
                        int(f[3] * inv_scale),
                    )
                    # Add 15% safety margin around face box
                    pad_x = int(fw * 0.15)
                    pad_y = int(fh * 0.15)
                    x1 = max(0, x - pad_x)
                    y1 = max(0, y - pad_y)
                    x2 = min(w, x + fw + pad_x)
                    y2 = min(h, y + fh + pad_y)
                    roi = bgr[y1:y2, x1:x2]
                    if roi.size == 0:
                        continue
                    k = max(31, (min(x2 - x1, y2 - y1) // 2) | 1)
                    bgr[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (k, k), 0)
                    faces_blurred += 1

            rgb = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), mode="RGB")
        except Exception:
            engine_used = "exif_only_fallback"

    # Strip all EXIF/ICC/GPS metadata by encoding fresh RGB pixels
    out = io.BytesIO()
    rgb.save(out, format="JPEG", quality=92)
    return out.getvalue(), faces_blurred, engine_used
