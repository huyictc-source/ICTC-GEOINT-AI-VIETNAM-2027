"""Layer 2 Agents (A05–A08): OCR, Vietnam License Plates, Telecom/Postal, Vietnam Geo Brain."""

from __future__ import annotations

import asyncio
import re

from app.agents.base import AgentContext, BaseGeointAgent
from app.data.vietnam_geo_brain import (
    PHONE_TO_PROVINCE,
    PLATE_TO_PROVINCE,
    search_provinces_in_text,
)
from app.models.schemas import AgentOutput, EvidenceItem
from app.services.ocr_service import run_ocr_on_image

# Vietnam license plate pattern: e.g. 29A-123.45, 51G-888.88, 43C1-234.56, 30K 12345
VN_PLATE_REGEX = re.compile(
    r"\b(?P<prefix>[1-9]\d)[A-Z]{1,2}\d?[-\s.]?\d{3,5}(?:\.\d{2})?\b"
)
# Vietnam landline area code pattern: 024, 028, 0236, 0225, etc.
VN_LANDLINE_REGEX = re.compile(r"\b(?P<area>02(?:4|8|\d{2}))[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b")

REGIONAL_UTILITY_CLUES: dict[str, tuple[str, str]] = {
    "evnhanoi": ("VN-HN", "Tổng công ty Điện lực TP Hà Nội (EVNHANOI)"),
    "evnhcmc": ("VN-SG", "Tổng công ty Điện lực TP.HCM (EVNHCMC)"),
    "sawaco": ("VN-SG", "Tổng công ty Cấp nước Sài Gòn (SAWACO)"),
    "hawaco": ("VN-HN", "Nước sạch Hà Nội (HAWACO)"),
    "dawaco": ("VN-DN", "Cấp nước Đà Nẵng (DAWACO)"),
    "evnnpc": ("Miền Bắc", "Tổng công ty Điện lực Miền Bắc (EVNNPC)"),
    "evncpc": ("Miền Trung - Tây Nguyên", "Tổng công ty Điện lực Miền Trung (EVNCPC)"),
    "evnspc": ("Miền Nam", "Tổng công ty Điện lực Miền Nam (EVNSPC)"),
}


class A05OcrSceneTextAgent(BaseGeointAgent):
    agent_id = "A05"
    code = "ocr_scene_text"
    name_vi = "Nhận dạng Chữ trên Ảnh (OCR) & Tổng hợp Manh mối Chữ"
    layer = "Tầng 2 — Trích xuất Ngữ nghĩa & Vietnam Geo Brain"
    capability_mode = "live"
    description_vi = (
        "Tự động chạy RapidOCR (ONNX Runtime cục bộ) / PaddleOCR / Tesseract để đọc chữ trên ảnh, "
        "kết hợp manh mối chữ do chuyên viên quan sát nhập vào. Tuyệt đối không tạo chữ giả."
    )
    open_source_stack = ["RapidOCR (ONNX Runtime cục bộ)", "PaddleOCR (tùy chọn)", "Tesseract OCR (tùy chọn)"]
    limitations_vi = (
        "Chữ quá nhỏ, mờ, nghiêng mạnh hoặc phông chữ trang trí phức tạp có thể cần chuyên viên "
        "bổ sung thêm manh mối chữ nhập tay."
    )

    async def run(self, ctx: AgentContext) -> AgentOutput:
        ocr_res = await asyncio.to_thread(run_ocr_on_image, ctx.image)
        auto_lines = [item["text"] for item in ocr_res.get("texts", [])]
        ctx.ocr_lines = auto_lines

        parts = list(auto_lines)
        if ctx.manual_text_clues.strip():
            parts.append(ctx.manual_text_clues.strip())
        ctx.combined_text = "\n".join(parts)

        status = "completed" if ocr_res["available"] else "degraded"
        warnings = [] if ocr_res["available"] else [ocr_res["message_vi"]]

        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status=status,
            execution_ms=0.0,
            summary_vi=(
                f"OCR cục bộ: {ocr_res['engine']}. Tự động đọc {len(auto_lines)} dòng; "
                f"manh mối chữ nhập tay: {'có' if ctx.manual_text_clues.strip() else 'không'}."
            ),
            findings={
                "ocr_engine": ocr_res["engine"],
                "ocr_available": ocr_res["available"],
                "auto_ocr_lines": ocr_res.get("texts", []),
                "manual_text_provided": bool(ctx.manual_text_clues.strip()),
                "combined_text_length": len(ctx.combined_text),
            },
            warnings=warnings,
            limitations=[self.limitations_vi],
        )


class A06VietnamLicensePlateAgent(BaseGeointAgent):
    agent_id = "A06"
    code = "vietnam_license_plate"
    name_vi = "Truy vết Biển số Xe Việt Nam (34 Tỉnh/Thành 2025)"
    layer = "Tầng 2 — Trích xuất Ngữ nghĩa & Vietnam Geo Brain"
    capability_mode = "live"
    description_vi = (
        "Phân tích chuỗi văn bản OCR/manh mối để phát hiện định dạng biển số xe Việt Nam "
        "(mã tỉnh 11–99) và ánh xạ về địa phương đăng ký."
    )
    open_source_stack = ["Regex chuẩn Thông tư 24/2023 & 79/2024", "Vietnam Geo Brain"]
    limitations_vi = (
        "Xe có thể di chuyển liên tỉnh; bằng chứng biển số chỉ có trọng số trung bình và cần "
        "đối chiếu thêm với biển hiệu hoặc hạ tầng cố định."
    )

    async def run(self, ctx: AgentContext) -> AgentOutput:
        text = ctx.combined_text.upper()
        matches: list[dict] = []
        evidences: list[EvidenceItem] = []
        seen_plates: set[str] = set()

        for m in VN_PLATE_REGEX.finditer(text):
            full_plate = m.group(0).strip()
            prefix = m.group("prefix")
            if full_plate in seen_plates:
                continue
            seen_plates.add(full_plate)
            province = PLATE_TO_PROVINCE.get(prefix)
            if province:
                matches.append(
                    {
                        "plate": full_plate,
                        "prefix": prefix,
                        "province_code": province.code,
                        "province_name": province.name,
                    }
                )
                evidences.append(
                    EvidenceItem(
                        evidence_id=f"EV-A06-{prefix}",
                        agent_id=self.agent_id,
                        category="vietnam_license_plate",
                        summary_vi=(
                            f"Phát hiện biển số '{full_plate}' (mã {prefix}) thuộc đăng ký tỉnh/thành {province.name}."
                        ),
                        province_code=province.code,
                        province_name=province.name,
                        region=province.region,
                        latitude=province.lat,
                        longitude=province.lon,
                        confidence=0.58,
                        weight=1.4,
                        raw_value={"plate": full_plate, "prefix": prefix},
                    )
                )

        summary = (
            f"Phát hiện {len(matches)} biển số xe Việt Nam: "
            + ", ".join(f"{x['plate']} ({x['province_name']})" for x in matches)
            if matches
            else "Không phát hiện mẫu biển số xe Việt Nam trong văn bản trích xuất."
        )

        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=summary,
            findings={"detected_plates": matches},
            evidences=evidences,
            limitations=[self.limitations_vi],
        )


class A07VietnamTelecomBrandAgent(BaseGeointAgent):
    agent_id = "A07"
    code = "vietnam_telecom_brand"
    name_vi = "Phân tích Mã vùng Điện thoại, Bưu chính & Hạ tầng Địa phương"
    layer = "Tầng 2 — Trích xuất Ngữ nghĩa & Vietnam Geo Brain"
    capability_mode = "live"
    description_vi = (
        "Nhận diện mã vùng điện thoại cố định (024, 028, 0236...) và ký hiệu đơn vị điện lực/cấp nước "
        "đặc trưng từng tỉnh/vùng tại Việt Nam."
    )
    open_source_stack = ["Bộ mã vùng Bộ TT&TT", "Vietnam Geo Brain"]
    limitations_vi = "Số điện thoại di động (09x/03x/07x/08x) không định vị được tỉnh thành."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        text = ctx.combined_text
        lower_text = text.lower()
        phone_hits: list[dict] = []
        utility_hits: list[dict] = []
        evidences: list[EvidenceItem] = []

        seen_areas: set[str] = set()
        for m in VN_LANDLINE_REGEX.finditer(text):
            area = m.group("area")
            # Handle 3-digit area codes 024 / 028 first
            if area.startswith("024"):
                area = "024"
            elif area.startswith("028"):
                area = "028"
            province = PHONE_TO_PROVINCE.get(area)
            if province and area not in seen_areas:
                seen_areas.add(area)
                phone_hits.append(
                    {
                        "number_snippet": m.group(0),
                        "area_code": area,
                        "province_name": province.name,
                    }
                )
                evidences.append(
                    EvidenceItem(
                        evidence_id=f"EV-A07-TEL-{area}",
                        agent_id=self.agent_id,
                        category="vietnam_landline",
                        summary_vi=(
                            f"Mã vùng điện thoại cố định '{area}' ({m.group(0)}) tương ứng {province.name}."
                        ),
                        province_code=province.code,
                        province_name=province.name,
                        region=province.region,
                        latitude=province.lat,
                        longitude=province.lon,
                        confidence=0.82,
                        weight=2.4,
                        raw_value={"area_code": area, "snippet": m.group(0)},
                    )
                )

        from app.data.vietnam_geo_brain import PROVINCE_BY_CODE

        for token, (target, desc) in REGIONAL_UTILITY_CLUES.items():
            if token in lower_text:
                utility_hits.append({"token": token, "target": target, "description": desc})
                prov = PROVINCE_BY_CODE.get(target)
                if prov:
                    evidences.append(
                        EvidenceItem(
                            evidence_id=f"EV-A07-UTIL-{token}",
                            agent_id=self.agent_id,
                            category="vietnam_utility",
                            summary_vi=f"Phát hiện ký hiệu hạ tầng {desc} đặc trưng của {prov.name}.",
                            province_code=prov.code,
                            province_name=prov.name,
                            region=prov.region,
                            latitude=prov.lat,
                            longitude=prov.lon,
                            confidence=0.86,
                            weight=2.5,
                            raw_value={"token": token, "description": desc},
                        )
                    )

        total = len(phone_hits) + len(utility_hits)
        summary = (
            f"Tìm thấy {len(phone_hits)} mã vùng điện thoại cố định và {len(utility_hits)} dấu hiệu điện/nước địa phương."
            if total
            else "Không phát hiện mã vùng điện thoại cố định hoặc ký hiệu điện/nước địa phương."
        )
        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=summary,
            findings={"landline_matches": phone_hits, "utility_matches": utility_hits},
            evidences=evidences,
            limitations=[self.limitations_vi],
        )


class A08VietnamGeoBrainAgent(BaseGeointAgent):
    agent_id = "A08"
    code = "vietnam_geo_brain_toponym"
    name_vi = "Vietnam Geo Brain — Địa danh & Hành chính Việt Nam"
    layer = "Tầng 2 — Trích xuất Ngữ nghĩa & Vietnam Geo Brain"
    capability_mode = "live"
    description_vi = (
        "Đối chiếu địa danh, tỉnh/thành phố, quận/huyện/địa điểm nổi bật trong cơ sở tri thức "
        "34 tỉnh/thành phố Việt Nam (Nghị quyết 202/2025/QH15, tương thích tên tỉnh cũ)."
    )
    open_source_stack = ["Vietnam Geo Brain (34 tỉnh/thành 2025)", "Unicode Normalizer"]
    limitations_vi = (
        "Phiên bản MVP chứa danh mục chuẩn cấp tỉnh/thành và địa danh tiêu biểu; dữ liệu chi tiết "
        "cấp xã/phường/số nhà cần nạp thêm bộ dữ liệu OpenStreetMap Vietnam PBF."
    )

    async def run(self, ctx: AgentContext) -> AgentOutput:
        matches = search_provinces_in_text(ctx.combined_text)
        evidences: list[EvidenceItem] = []
        matched_list: list[dict] = []

        for prov, term in matches:
            matched_list.append(
                {
                    "province_code": prov.code,
                    "province_name": prov.name,
                    "region": prov.region,
                    "matched_term": term,
                    "lat": prov.lat,
                    "lon": prov.lon,
                }
            )
            evidences.append(
                EvidenceItem(
                    evidence_id=f"EV-A08-{prov.code}",
                    agent_id=self.agent_id,
                    category="vietnam_toponym",
                    summary_vi=(
                        f"Phát hiện địa danh '{term}' thuộc {prov.name} ({prov.region})."
                    ),
                    province_code=prov.code,
                    province_name=prov.name,
                    region=prov.region,
                    latitude=prov.lat,
                    longitude=prov.lon,
                    confidence=0.80,
                    weight=2.6,
                    raw_value={"matched_term": term},
                )
            )

        summary = (
            f"Vietnam Geo Brain nhận diện {len(matched_list)} địa danh khớp: "
            + ", ".join(x["province_name"] for x in matched_list)
            if matched_list
            else "Chưa tìm thấy tên tỉnh/thành hoặc địa danh Việt Nam trong văn bản trích xuất."
        )
        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=summary,
            findings={"matched_toponyms": matched_list},
            evidences=evidences,
            limitations=[self.limitations_vi],
        )
