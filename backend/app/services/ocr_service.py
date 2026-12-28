"""Pluggable Open-Source OCR Engine (RapidOCR ONNX -> PaddleOCR -> Tesseract -> EasyOCR).

Never fabricates OCR text. Uses a cached singleton instance for fast offline CPU inference
and returns real extracted lines with confidence scores and bounding boxes.
"""

from __future__ import annotations

import importlib.util
import shutil
from typing import Any

import numpy as np
from PIL import Image, ImageOps

_ENGINE_CACHE: dict[str, Any] = {}


def detect_available_ocr_engine() -> str | None:
    if importlib.util.find_spec("rapidocr_onnxruntime") is not None:
        return "rapidocr"
    if importlib.util.find_spec("paddleocr") is not None:
        return "paddleocr"
    if importlib.util.find_spec("pytesseract") is not None and shutil.which("tesseract"):
        return "pytesseract"
    if importlib.util.find_spec("easyocr") is not None:
        return "easyocr"
    return None


def _preprocess_for_ocr(image: Image.Image) -> Image.Image:
    """Light contrast normalization and gentle upscaling for small images."""
    rgb = image.convert("RGB")
    w, h = rgb.size
    if max(w, h) < 640:
        scale = min(2.0, 640.0 / max(1, max(w, h)))
        rgb = rgb.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    elif max(w, h) > 2200:
        rgb.thumbnail((2200, 2200), Image.Resampling.LANCZOS)
    return ImageOps.autocontrast(rgb, cutoff=1)


def _get_rapidocr():
    if "rapidocr" not in _ENGINE_CACHE:
        from rapidocr_onnxruntime import RapidOCR  # type: ignore

        _ENGINE_CACHE["rapidocr"] = RapidOCR()
    return _ENGINE_CACHE["rapidocr"]


def run_ocr_on_image(image: Image.Image) -> dict[str, Any]:
    engine = detect_available_ocr_engine()
    if engine is None:
        return {
            "engine": "unavailable",
            "available": False,
            "texts": [],
            "message_vi": (
                "Chưa cài đặt bộ OCR cục bộ (RapidOCR / PaddleOCR / Tesseract / EasyOCR). "
                "Hệ thống không tạo văn bản giả; hãy cài `rapidocr-onnxruntime` hoặc nhập manh mối chữ đọc được từ ảnh."
            ),
        }

    prepared = _preprocess_for_ocr(image)

    try:
        if engine == "rapidocr":
            ocr = _get_rapidocr()
            arr = np.asarray(prepared)
            result, _ = ocr(arr)
            lines: list[dict[str, Any]] = []
            for item in result or []:
                if len(item) >= 3:
                    box, text, conf = item[0], str(item[1]).strip(), float(item[2])
                    if text:
                        lines.append(
                            {
                                "text": text,
                                "confidence": round(conf, 3),
                                "bbox": [[round(float(pt[0]), 1), round(float(pt[1]), 1)] for pt in box],
                            }
                        )
            return {
                "engine": "rapidocr",
                "available": True,
                "texts": lines,
                "message_vi": f"RapidOCR (ONNX cục bộ) trích xuất được {len(lines)} dòng văn bản.",
            }

        if engine == "paddleocr":
            if "paddleocr" not in _ENGINE_CACHE:
                from paddleocr import PaddleOCR  # type: ignore

                _ENGINE_CACHE["paddleocr"] = PaddleOCR(use_angle_cls=True, lang="vi", show_log=False)
            ocr = _ENGINE_CACHE["paddleocr"]
            arr = np.asarray(prepared)
            result = ocr.ocr(arr, cls=True)
            lines = []
            for block in result or []:
                for item in block or []:
                    if len(item) >= 2 and isinstance(item[1], (list, tuple)):
                        text, conf = item[1][0], float(item[1][1])
                        if text.strip():
                            lines.append({"text": text.strip(), "confidence": round(conf, 3)})
            return {
                "engine": "paddleocr",
                "available": True,
                "texts": lines,
                "message_vi": f"PaddleOCR trích xuất được {len(lines)} dòng văn bản.",
            }

        if engine == "pytesseract":
            import pytesseract  # type: ignore

            raw_text = pytesseract.image_to_string(prepared, lang="vie+eng")
            lines = [
                {"text": ln.strip(), "confidence": 0.7}
                for ln in raw_text.splitlines()
                if ln.strip()
            ]
            return {
                "engine": "pytesseract",
                "available": True,
                "texts": lines,
                "message_vi": f"Tesseract OCR trích xuất được {len(lines)} dòng văn bản.",
            }

        if engine == "easyocr":
            if "easyocr" not in _ENGINE_CACHE:
                import easyocr  # type: ignore

                _ENGINE_CACHE["easyocr"] = easyocr.Reader(["vi", "en"], gpu=False, verbose=False)
            reader = _ENGINE_CACHE["easyocr"]
            arr = np.asarray(prepared)
            raw = reader.readtext(arr)
            lines = [
                {"text": str(text).strip(), "confidence": round(float(conf), 3)}
                for _, text, conf in raw
                if str(text).strip()
            ]
            return {
                "engine": "easyocr",
                "available": True,
                "texts": lines,
                "message_vi": f"EasyOCR trích xuất được {len(lines)} dòng văn bản.",
            }
    except Exception as exc:
        return {
            "engine": engine,
            "available": False,
            "texts": [],
            "message_vi": f"Lỗi khi chạy {engine}: {exc}",
        }

    return {"engine": "unavailable", "available": False, "texts": [], "message_vi": "Không khả dụng."}
