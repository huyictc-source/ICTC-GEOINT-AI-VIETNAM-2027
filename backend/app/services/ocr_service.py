"""Pluggable Open-Source OCR Engine (PaddleOCR -> Tesseract -> EasyOCR).

Never fabricates OCR text. If no local OCR engine is installed, reports engine='unavailable'
honestly and returns empty automated OCR lines while still allowing analyst-supplied clues.
"""

from __future__ import annotations

import importlib.util
import shutil
from typing import Any

import numpy as np
from PIL import Image


def detect_available_ocr_engine() -> str | None:
    if importlib.util.find_spec("paddleocr") is not None:
        return "paddleocr"
    if importlib.util.find_spec("pytesseract") is not None and shutil.which("tesseract"):
        return "pytesseract"
    if importlib.util.find_spec("easyocr") is not None:
        return "easyocr"
    return None


def run_ocr_on_image(image: Image.Image) -> dict[str, Any]:
    engine = detect_available_ocr_engine()
    if engine is None:
        return {
            "engine": "unavailable",
            "available": False,
            "texts": [],
            "message_vi": (
                "Chưa cài đặt bộ OCR cục bộ (PaddleOCR / Tesseract / EasyOCR). "
                "Hệ thống không tạo văn bản giả; hãy cài `paddleocr` hoặc `tesseract-ocr` "
                "hoặc nhập manh mối chữ đọc được từ ảnh."
            ),
        }

    try:
        if engine == "paddleocr":
            from paddleocr import PaddleOCR  # type: ignore

            ocr = PaddleOCR(use_angle_cls=True, lang="vi", show_log=False)
            arr = np.asarray(image.convert("RGB"))
            result = ocr.ocr(arr, cls=True)
            lines: list[dict[str, Any]] = []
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

            raw_text = pytesseract.image_to_string(image.convert("RGB"), lang="vie+eng")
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
            import easyocr  # type: ignore

            reader = easyocr.Reader(["vi", "en"], gpu=False, verbose=False)
            arr = np.asarray(image.convert("RGB"))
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
