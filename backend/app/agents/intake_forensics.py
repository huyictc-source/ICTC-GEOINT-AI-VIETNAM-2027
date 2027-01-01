"""Layer 1 Agents (A01–A04): Privacy Guard, EXIF Metadata, Image Forensics (ELA), Visual Scene."""

from __future__ import annotations

import asyncio
import re

from app.agents.base import AgentContext, BaseGeointAgent
from app.data.vietnam_geo_brain import is_in_vietnam, nearest_province_detail
from app.models.schemas import AgentOutput, EvidenceItem
from app.services.image_forensics import (
    analyze_visual_metrics,
    compute_dhash,
    compute_ela_metrics,
    compute_sha256,
    extract_exif_metadata,
)


class A01PrivacyIntakeAgent(BaseGeointAgent):
    agent_id = "A01"
    code = "privacy_intake_guard"
    name_vi = "Bảo vệ Quyền riêng tư & Tiếp nhận Ảnh"
    layer = "Tầng 1 — Tiếp nhận & Pháp y Ảnh"
    capability_mode = "live"
    description_vi = (
        "Tính hàm băm SHA-256 & dHash, kiểm tra định dạng, bảo đảm chế độ không lưu ảnh gốc "
        "và cảnh báo dữ liệu nhạy cảm (PII)."
    )
    open_source_stack = ["hashlib (SHA-256)", "Pillow", "NumPy dHash"]
    limitations_vi = "Chưa tự động phát hiện và làm mờ khuôn mặt bằng mô hình nhận diện khuôn mặt cục bộ."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        ctx.sha256 = compute_sha256(ctx.raw_bytes)
        ctx.dhash = compute_dhash(ctx.image)
        size_kb = round(len(ctx.raw_bytes) / 1024.0, 2)

        warnings: list[str] = []
        pii_hits: list[str] = []
        if ctx.manual_text_clues:
            # Check for potential personal phone numbers (10-digit mobile) or CCCD (12 digits)
            if re.search(r"\b0[35789]\d{8}\b", ctx.manual_text_clues):
                pii_hits.append("Số điện thoại di động cá nhân")
            if re.search(r"\b\d{12}\b", ctx.manual_text_clues):
                pii_hits.append("Chuỗi 12 chữ số (có thể là CCCD)")
        if pii_hits:
            warnings.append(
                f"Phát hiện dấu hiệu PII trong manh mối nhập tay: {', '.join(pii_hits)}. "
                "Vui lòng ẩn danh trước khi chia sẻ báo cáo."
            )

        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=(
                f"Tiếp nhận thành công ({ctx.image.width}×{ctx.image.height}px, {size_kb} KB). "
                f"Chế độ riêng tư: {'BẬT (không lưu ảnh gốc, không gửi dữ liệu ra ngoài)' if ctx.privacy_mode else 'MỞ RỘNG (cho phép truy vấn OSM opt-in)'}."
            ),
            findings={
                "filename": ctx.filename,
                "format": ctx.image.format or "UNKNOWN",
                "mode": ctx.image.mode,
                "dimensions": {"width": ctx.image.width, "height": ctx.image.height},
                "size_kb": size_kb,
                "sha256": ctx.sha256,
                "dhash": ctx.dhash,
                "privacy_mode": ctx.privacy_mode,
                "raw_image_persisted": False,
                "pii_warnings": pii_hits,
            },
            warnings=warnings,
            limitations=[self.limitations_vi],
        )


class A02ExifMetadataAgent(BaseGeointAgent):
    agent_id = "A02"
    code = "exif_metadata_forensics"
    name_vi = "Phân tích EXIF, GPS & Siêu dữ liệu"
    layer = "Tầng 1 — Tiếp nhận & Pháp y Ảnh"
    capability_mode = "live"
    description_vi = (
        "Trích xuất trực tiếp thẻ EXIF, thiết bị chụp, thời gian chụp, phần mềm chỉnh sửa "
        "và tọa độ GPS (WGS84) nếu còn nguyên vẹn."
    )
    open_source_stack = ["Pillow ExifTags", "Vietnam Geo Brain Haversine"]
    limitations_vi = "Ảnh tải từ mạng xã hội (Facebook/Zalo/Telegram) thường đã bị xóa sạch EXIF."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        exif = extract_exif_metadata(ctx.image)
        ctx.exif = exif
        evidences: list[EvidenceItem] = []
        warnings: list[str] = []

        if exif["editing_software_detected"]:
            warnings.append(
                f"Phát hiện thẻ phần mềm chỉnh sửa ảnh trong EXIF: {exif['software']}."
            )

        gps = exif["gps"]
        if gps["has_gps"]:
            lat, lon = gps["latitude"], gps["longitude"]
            in_vn = is_in_vietnam(lat, lon)
            province, dist_km, area_label = nearest_province_detail(lat, lon)
            if in_vn:
                area_note = (
                    f"khu vực {area_label} — {province.name}"
                    if area_label != province.name
                    else province.name
                )
                evidences.append(
                    EvidenceItem(
                        evidence_id="EV-A02-GPS",
                        agent_id=self.agent_id,
                        category="exif_gps",
                        summary_vi=(
                            f"Tọa độ EXIF GPS ({lat:.5f}, {lon:.5f}) nằm trong lãnh thổ Việt Nam, "
                            f"thuộc {area_note} (~{dist_km} km)."
                        ),
                        province_code=province.code,
                        province_name=province.name,
                        region=province.region,
                        latitude=lat,
                        longitude=lon,
                        confidence=0.92 if not exif["editing_software_detected"] else 0.72,
                        weight=3.5,
                        raw_value={**gps, "matched_area": area_label},
                    )
                )
                summary = (
                    f"Tìm thấy GPS hợp lệ tại Việt Nam: ({lat:.5f}, {lon:.5f}) — {area_note}."
                )
            else:
                warnings.append(
                    f"Tọa độ EXIF GPS ({lat:.5f}, {lon:.5f}) nằm ngoài khung lãnh thổ Việt Nam."
                )
                evidences.append(
                    EvidenceItem(
                        evidence_id="EV-A02-GPS-OUTSIDE",
                        agent_id=self.agent_id,
                        category="exif_gps_outside_vn",
                        summary_vi=f"Tọa độ EXIF GPS ({lat:.5f}, {lon:.5f}) nằm ngoài khung Việt Nam.",
                        latitude=lat,
                        longitude=lon,
                        confidence=0.85,
                        weight=2.0,
                        raw_value=gps,
                        is_contradiction=True,
                    )
                )
                summary = f"Tìm thấy GPS ({lat:.5f}, {lon:.5f}) nhưng nằm ngoài lãnh thổ Việt Nam."
        elif exif["has_exif"]:
            summary = f"Trích xuất được {exif['tag_count']} thẻ EXIF nhưng không có tọa độ GPS."
        else:
            summary = "Ảnh không chứa dữ liệu EXIF (có thể đã bị mạng xã hội hoặc công cụ ẩn danh xóa)."

        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=summary,
            findings=exif,
            evidences=evidences,
            warnings=warnings,
            limitations=[self.limitations_vi],
        )


class A03ImageForensicsAgent(BaseGeointAgent):
    agent_id = "A03"
    code = "image_forensics_ela"
    name_vi = "Pháp y Ảnh & Kiểm tra Chỉnh sửa (ELA)"
    layer = "Tầng 1 — Tiếp nhận & Pháp y Ảnh"
    capability_mode = "live"
    description_vi = (
        "Thực hiện phân tích mức độ sai số nén JPEG (Error Level Analysis — ELA) để phát hiện "
        "vùng bất thường có dấu hiệu cắt ghép hoặc chỉnh sửa cục bộ."
    )
    open_source_stack = ["Pillow ImageChops", "NumPy"]
    limitations_vi = (
        "ELA chỉ mang tính sàng lọc chỉ báo nén; ảnh PNG không nén hoặc ảnh đã nén lại nhiều lần "
        "có thể tạo dương tính/âm tính giả. Chưa tích hợp mô hình deepfake detector GPU."
    )

    async def run(self, ctx: AgentContext) -> AgentOutput:
        ela = await asyncio.to_thread(compute_ela_metrics, ctx.image)
        ctx.ela = ela
        warnings: list[str] = []
        if ela["tampering_suspicion"] == "high":
            warnings.append(
                f"Chỉ số bất thường ELA cao (tỷ lệ p99/mean = {ela['ela_anomaly_ratio']}). "
                "Cần kiểm tra thủ công nguy cơ cắt ghép cục bộ."
            )
        ela_public = {k: v for k, v in ela.items() if k != "ela_heatmap_data_url"}
        ela_public["heatmap_generated"] = bool(ela.get("ela_heatmap_data_url"))
        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=(
                f"Hoàn tất ELA: mean={ela['ela_mean']}, p99={ela['ela_p99']}, "
                f"mức nghi ngờ chỉnh sửa cục bộ: {ela['tampering_suspicion']}."
            ),
            findings=ela_public,
            warnings=warnings,
            limitations=[self.limitations_vi],
        )


class A04VisualSceneColorimetryAgent(BaseGeointAgent):
    agent_id = "A04"
    code = "visual_scene_colorimetry"
    name_vi = "Phân tích Cảnh quan & Sắc độ Quang học"
    layer = "Tầng 1 — Tiếp nhận & Pháp y Ảnh"
    capability_mode = "live"
    description_vi = (
        "Đo độ sáng trung bình, độ tương phản, nhiệt độ màu ước lượng (Kelvin), tỷ lệ bầu trời "
        "và phân loại pha chiếu sáng ngày/chạng vạng/đêm."
    )
    open_source_stack = ["Pillow", "NumPy"]
    limitations_vi = "Các chỉ số sắc độ chỉ phản ánh quang học toàn khung, không thay thế phân đoạn ngữ nghĩa."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        visual = analyze_visual_metrics(ctx.image)
        ctx.visual = visual
        phase_map = {
            "daylight_or_well_lit": "Ban ngày / đủ sáng",
            "dusk_or_indoor_dim": "Chạng vạng / trong nhà ánh sáng yếu",
            "night_or_very_dark": "Ban đêm / rất tối",
        }
        phase_vi = phase_map.get(visual["lighting_phase"], visual["lighting_phase"])
        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=(
                f"Pha sáng: {phase_vi} (luminance={visual['mean_luminance']}), "
                f"nhiệt độ màu ~{visual['approx_color_temp_k']}K, tỷ lệ bầu trời phần trên {visual['sky_ratio_top40']*100:.1f}%."
            ),
            findings=visual,
            limitations=[self.limitations_vi],
        )
