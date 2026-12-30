"""Pluggable Open-Source OCR Engine (RapidOCR ONNX -> PaddleOCR -> Tesseract -> EasyOCR).

Never fabricates OCR text. Uses a cached singleton instance for fast offline CPU inference,
CLAHE contrast enhancement + sharpening, and automatic 2nd-pass tiled crop OCR on high-res
street scenes to recover small Vietnamese signboards and license plates.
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


def _enhance_with_clahe(rgb_image: Image.Image) -> np.ndarray:
    """Apply LAB-space CLAHE + mild unsharp masking via OpenCV when available."""
    arr = np.asarray(rgb_image)
    try:
        import cv2  # type: ignore

        lab = cv2.cvtColor(arr, cv2.COLOR_RGB2LAB)
        l_ch, a_ch, b_ch = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_enh = clahe.apply(l_ch)
        merged = cv2.merge((l_enh, a_ch, b_ch))
        enhanced = cv2.cvtColor(merged, cv2.COLOR_LAB2RGB)
        # Mild unsharp mask to crisp signboard edges
        blurred = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=1.2)
        sharpened = cv2.addWeighted(enhanced, 1.25, blurred, -0.25, 0)
        return sharpened
    except Exception:
        return arr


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


def _extract_rapidocr_lines(
    ocr: Any, arr: np.ndarray, offset_x: int = 0, offset_y: int = 0
) -> list[dict[str, Any]]:
    result, _ = ocr(arr)
    lines: list[dict[str, Any]] = []
    for item in result or []:
        if len(item) >= 3:
            box, text, conf = item[0], str(item[1]).strip(), float(item[2])
            if text and conf >= 0.45:
                lines.append(
                    {
                        "text": text,
                        "confidence": round(conf, 3),
                        "bbox": [
                            [round(float(pt[0]) + offset_x, 1), round(float(pt[1]) + offset_y, 1)]
                            for pt in box
                        ],
                    }
                )
    return lines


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
            enhanced_arr = _enhance_with_clahe(prepared)
            lines = _extract_rapidocr_lines(ocr, enhanced_arr)

            # 2nd-pass tiled crop OCR on high-res images if pass 1 found few lines
            h_img, w_img = enhanced_arr.shape[:2]
            passes_run = 1
            if max(w_img, h_img) >= 900 and len(lines) < 4:
                passes_run = 2
                seen_norm = {ln["text"].strip().lower() for ln in lines}
                # Focus on middle & lower-center bands where signboards & license plates occur
                crops = [
                    (0, int(h_img * 0.25), int(w_img * 0.55), int(h_img * 0.80)),
                    (int(w_img * 0.45), int(h_img * 0.25), w_img, int(h_img * 0.80)),
                    (int(w_img * 0.15), int(h_img * 0.55), int(w_img * 0.85), h_img),
                ]
                for x1, y1, x2, y2 in crops:
                    tile = enhanced_arr[y1:y2, x1:x2]
                    if tile.size == 0:
                        continue
                    for item in _extract_rapidocr_lines(ocr, tile, offset_x=x1, offset_y=y1):
                        key = item["text"].strip().lower()
                        if key not in seen_norm:
                            seen_norm.add(key)
                            lines.append(item)

            return {
                "engine": "rapidocr",
                "available": True,
                "texts": lines,
                "passes_run": passes_run,
                "message_vi": (
                    f"RapidOCR (CLAHE {passes_run}-pass cục bộ) trích xuất được {len(lines)} dòng văn bản."
                ),
            }

        if engine == "paddleocr":
            if "paddleocr" not in _ENGINE_CACHE:
                from paddleocr import PaddleOCR  # type: ignore

                _ENGINE_CACHE["paddleocr"] = PaddleOCR(use_angle_cls=True, lang="vi", show_log=False)
            ocr = _ENGINE_CACHE["paddleocr"]
            arr = _enhance_with_clahe(prepared)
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
            arr = _enhance_with_clahe(prepared)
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
