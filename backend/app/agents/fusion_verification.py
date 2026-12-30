"""Layer 4 Agents (A17–A20): Temporal Consistency, Bayesian Evidence Fusion, Contradiction Auditor, Report."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from app.agents.base import AgentContext, BaseGeointAgent
from app.data.vietnam_geo_brain import PROVINCE_BY_CODE, is_in_vietnam
from app.models.schemas import AgentOutput, EvidenceItem
from app.services.solar_math import parse_iso_timestamp


class A17TemporalConsistencyAgent(BaseGeointAgent):
    agent_id = "A17"
    code = "temporal_chronology_consistency"
    name_vi = "Kiểm tra Tính nhất quán Thời gian & Ánh sáng"
    layer = "Tầng 4 — Hợp nhất Bằng chứng, Kiểm chứng & Báo cáo"
    capability_mode = "live"
    description_vi = (
        "Đối chiếu thời gian chụp trong EXIF/nhập tay với pha ánh sáng thực tế đo từ ảnh "
        "(ví dụ: EXIF ghi ban đêm nhưng ảnh sáng rõ ban ngày) và kiểm tra mốc thời gian tương lai."
    )
    open_source_stack = ["Datetime ISO Parser", "Luminance Cross-Check"]
    limitations_vi = "Ảnh chụp trong nhà có đèn nhân tạo mạnh vào ban đêm có thể tạo cảnh báo cần kiểm tra."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        ts = ctx.observed_timestamp_iso or ctx.exif.get("timestamp_iso")
        lighting = ctx.visual.get("lighting_phase", "unknown")
        warnings: list[str] = []
        evidences: list[EvidenceItem] = []

        if not ts:
            return AgentOutput(
                agent_id=self.agent_id,
                code=self.code,
                name_vi=self.name_vi,
                layer=self.layer,
                capability_mode=self.capability_mode,
                status="skipped",
                execution_ms=0.0,
                summary_vi="Không có mốc thời gian chụp để đối chiếu tính nhất quán thời gian.",
                findings={"timestamp_checked": False},
                limitations=[self.limitations_vi],
            )

        dt = parse_iso_timestamp(ts)
        now_utc = datetime.now(timezone.utc)
        hour = dt.hour

        if dt.astimezone(timezone.utc) > now_utc:
            warnings.append("Mốc thời gian chụp nằm ở tương lai so với đồng hồ hệ thống.")
            evidences.append(
                EvidenceItem(
                    evidence_id="EV-A17-FUTURE-TS",
                    agent_id=self.agent_id,
                    category="temporal_anomaly",
                    summary_vi=f"Thời gian chụp ({ts}) vượt quá thời điểm hiện tại.",
                    confidence=0.90,
                    weight=2.0,
                    is_contradiction=True,
                )
            )

        # Night hours (20:00–04:59) vs bright daylight sky
        sky = ctx.visual.get("sky_ratio_top40", 0.0)
        if (hour >= 20 or hour <= 4) and lighting == "daylight_or_well_lit" and sky > 0.15:
            msg = (
                f"Mâu thuẫn thời gian/ánh sáng: mốc giờ {hour:02d}h (ban đêm) nhưng ảnh có bầu trời sáng ({sky*100:.1f}%)."
            )
            warnings.append(msg)
            evidences.append(
                EvidenceItem(
                    evidence_id="EV-A17-DAY-NIGHT-MISMATCH",
                    agent_id=self.agent_id,
                    category="temporal_lighting_mismatch",
                    summary_vi=msg,
                    confidence=0.78,
                    weight=1.8,
                    is_contradiction=True,
                )
            )
        elif 9 <= hour <= 15 and lighting == "night_or_very_dark" and sky > 0.15:
            msg = f"Mâu thuẫn thời gian/ánh sáng: mốc giờ {hour:02d}h (giữa ngày) nhưng ảnh rất tối."
            warnings.append(msg)
            evidences.append(
                EvidenceItem(
                    evidence_id="EV-A17-NOON-DARK-MISMATCH",
                    agent_id=self.agent_id,
                    category="temporal_lighting_mismatch",
                    summary_vi=msg,
                    confidence=0.72,
                    weight=1.5,
                    is_contradiction=True,
                )
            )

        summary = (
            f"Phát hiện {len(warnings)} bất thường về thời gian/ánh sáng."
            if warnings
            else f"Mốc thời gian {ts} nhất quán với pha ánh sáng ảnh ({lighting})."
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
            findings={"timestamp_iso": ts, "hour_local": hour, "lighting_phase": lighting, "anomalies": warnings},
            evidences=evidences,
            warnings=warnings,
            limitations=[self.limitations_vi],
        )


class A18EvidenceFusionAgent(BaseGeointAgent):
    agent_id = "A18"
    code = "evidence_graph_fusion"
    name_vi = "Tổng hợp Bằng chứng & Xếp hạng Ứng viên (Bayesian Fusion)"
    layer = "Tầng 4 — Hợp nhất Bằng chứng, Kiểm chứng & Báo cáo"
    capability_mode = "live"
    description_vi = (
        "Hợp nhất có trọng số toàn bộ bằng chứng địa lý từ các tác tử (EXIF GPS, biển số, mã vùng, "
        "địa danh, quốc lộ) để xếp hạng danh sách tỉnh/thành và tọa độ ứng viên."
    )
    open_source_stack = ["Weighted Evidence Fusion Engine", "Vietnam Geo Brain"]
    limitations_vi = (
        "Độ tin cậy được giới hạn nghiêm ngặt dựa trên bằng chứng thực tế; không suy đoán vị trí "
        "khi thiếu bằng chứng định danh."
    )

    async def run(self, ctx: AgentContext) -> AgentOutput:
        geo_evidences = [
            ev for ev in ctx.all_evidences if not ev.is_contradiction and ev.province_code
        ]

        grouped: dict[str, list[EvidenceItem]] = defaultdict(list)
        for ev in geo_evidences:
            assert ev.province_code is not None
            grouped[ev.province_code].append(ev)

        candidates: list[dict] = []
        for prov_code, items in grouped.items():
            prov = PROVINCE_BY_CODE.get(prov_code)
            if not prov:
                continue

            # Noisy-OR style probability fusion bounded to [0, 0.98]
            one_minus = 1.0
            total_weight = 0.0
            exact_lat, exact_lon = prov.lat, prov.lon
            coord_priority = 0  # 0=province centroid, 1=osm_nominatim_forward, 2=exif_gps
            for item in items:
                effective_p = min(0.95, item.confidence * min(1.0, item.weight / 3.0 + 0.35))
                one_minus *= 1.0 - effective_p
                total_weight += item.weight
                if item.latitude is not None and item.longitude is not None:
                    if item.category == "exif_gps" and coord_priority < 2:
                        exact_lat, exact_lon = item.latitude, item.longitude
                        coord_priority = 2
                    elif item.category == "osm_nominatim_forward" and coord_priority < 1:
                        exact_lat, exact_lon = item.latitude, item.longitude
                        coord_priority = 1

            fused_score = round(min(0.98, 1.0 - one_minus), 3)

            # Ecological Bayesian re-weighting (±0.05 bounded) using A10/A11 real image signals
            eco_delta = 0.0
            red_soil = ctx.visual.get("red_soil_ratio", 0.0)
            h_std = ctx.visual.get("horizon_roughness_std", 0.0)
            sky = ctx.visual.get("sky_ratio_top40", 0.0)
            if red_soil >= 0.14:
                if "đất đỏ bazan" in prov.biomes:
                    eco_delta += 0.03
                elif prov.region == "Đồng bằng sông Cửu Long":
                    eco_delta -= 0.03
            if sky >= 0.08 and h_std > 0.24:
                if any(t in prov.terrain for t in ("núi cao", "cao nguyên", "đồi núi")):
                    eco_delta += 0.02
                elif prov.elevation_m[1] <= 20:
                    eco_delta -= 0.02
            fused_score = round(max(0.05, min(0.98, fused_score + eco_delta)), 3)

            supporting_agents = sorted({i.agent_id for i in items})
            candidates.append(
                {
                    "province_code": prov.code,
                    "province_name": prov.name,
                    "region": prov.region,
                    "latitude": round(exact_lat, 6),
                    "longitude": round(exact_lon, 6),
                    "score": fused_score,
                    "total_weight": round(total_weight, 2),
                    "supporting_agents": supporting_agents,
                    "supporting_evidence": [i.summary_vi for i in items],
                }
            )

        candidates.sort(key=lambda c: (c["score"], c["total_weight"]), reverse=True)
        for idx, cand in enumerate(candidates, start=1):
            cand["rank"] = idx

        ctx.candidates = candidates[:5]
        summary = (
            f"Hợp nhất {len(geo_evidences)} bằng chứng định vị thành {len(ctx.candidates)} ứng viên; "
            f"ứng viên #1: {ctx.candidates[0]['province_name']} (độ tin cậy {ctx.candidates[0]['score']*100:.1f}%)."
            if ctx.candidates
            else "Không có bằng chứng định vị nào để xếp hạng ứng viên tỉnh/thành."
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
            findings={"candidate_count": len(ctx.candidates), "top_candidates": ctx.candidates},
            limitations=[self.limitations_vi],
        )


class A19CrossVerificationAuditorAgent(BaseGeointAgent):
    agent_id = "A19"
    code = "cross_verification_auditor"
    name_vi = "Kiểm chứng Chéo & Phát hiện Mâu thuẫn"
    layer = "Tầng 4 — Hợp nhất Bằng chứng, Kiểm chứng & Báo cáo"
    capability_mode = "live"
    description_vi = (
        "Kiểm tra mâu thuẫn giữa các nguồn bằng chứng (ví dụ: GPS EXIF khác tỉnh với địa danh/mã vùng, "
        "mâu thuẫn hướng nắng/thời gian, dấu hiệu chỉnh sửa ảnh) và đưa ra phán quyết kiểm chứng."
    )
    open_source_stack = ["Rule-Based Contradiction Auditor"]
    limitations_vi = "Không thay thế thẩm định hiện trường hoặc xác minh pháp lý của chuyên gia."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        contradictions: list[dict] = []

        # 1. Collect explicit contradiction evidences from upstream agents
        for ev in ctx.all_evidences:
            if ev.is_contradiction:
                contradictions.append(
                    {
                        "severity": "high" if ev.confidence >= 0.8 else "medium",
                        "agents_involved": [ev.agent_id],
                        "description_vi": ev.summary_vi,
                    }
                )

        # 2. Check GPS vs strong textual clues (landline/toponym/utility)
        gps_ev = next((e for e in ctx.all_evidences if e.category == "exif_gps"), None)
        if gps_ev and gps_ev.province_code:
            for ev in ctx.all_evidences:
                if (
                    ev.category in ("vietnam_landline", "vietnam_toponym", "vietnam_utility")
                    and ev.province_code
                    and ev.province_code != gps_ev.province_code
                ):
                    contradictions.append(
                        {
                            "severity": "high",
                            "agents_involved": [gps_ev.agent_id, ev.agent_id],
                            "description_vi": (
                                f"Xung đột địa điểm: EXIF GPS chỉ về {gps_ev.province_name} "
                                f"nhưng {ev.agent_id} ({ev.category}) lại chỉ về {ev.province_name}."
                            ),
                        }
                    )

        # 3. Check ELA tampering warning + GPS presence
        if ctx.ela.get("tampering_suspicion") == "high" and gps_ev:
            contradictions.append(
                {
                    "severity": "medium",
                    "agents_involved": ["A02", "A03"],
                    "description_vi": (
                        "Ảnh có tọa độ EXIF GPS nhưng chỉ số ELA cảnh báo nguy cơ chỉnh sửa cục bộ cao."
                    ),
                }
            )

        ctx.contradictions = contradictions
        top = ctx.candidates[0] if ctx.candidates else None
        high_conflicts = [c for c in contradictions if c["severity"] == "high"]

        if high_conflicts:
            verdict = "CONFLICT_DETECTED"
            verdict_vi = "Phát hiện mâu thuẫn bằng chứng — Cần kiểm tra lại"
            confidence = round((top["score"] if top else 0.2) * 0.55, 3)
        elif not top:
            verdict = "INSUFFICIENT_EVIDENCE"
            verdict_vi = "Chưa đủ bằng chứng để định vị địa điểm"
            confidence = 0.0
        elif top["score"] >= 0.85 and len(top["supporting_agents"]) >= 2:
            verdict = "VERIFIED_HIGH"
            verdict_vi = "Xác minh độ tin cậy cao (đa nguồn đồng thuận)"
            confidence = top["score"]
        elif top["score"] >= 0.65:
            verdict = "PROBABLE_CORROBORATED"
            verdict_vi = "Có khả năng cao — Cần xác nhận thực địa / vệ tinh"
            confidence = top["score"]
        else:
            verdict = "WEAK_HYPOTHESIS"
            verdict_vi = "Giả thuyết sơ bộ — Cần bổ sung thêm manh mối"
            confidence = top["score"]

        ctx.verdict = verdict
        ctx.verdict_label_vi = verdict_vi
        ctx.overall_confidence = confidence

        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=f"Phán quyết: {verdict_vi} (độ tin cậy tổng hợp {confidence*100:.1f}%, {len(contradictions)} mâu thuẫn).",
            findings={
                "verdict": verdict,
                "verdict_label_vi": verdict_vi,
                "overall_confidence": confidence,
                "contradiction_count": len(contradictions),
                "contradictions": contradictions,
            },
            limitations=[self.limitations_vi],
        )


class A20IntelligenceReportAgent(BaseGeointAgent):
    agent_id = "A20"
    code = "intelligence_report_audit"
    name_vi = "Tổng hợp Báo cáo Tình báo GEOINT & Nhật ký Kiểm toán"
    layer = "Tầng 4 — Hợp nhất Bằng chứng, Kiểm chứng & Báo cáo"
    capability_mode = "live"
    description_vi = (
        "Biên soạn báo cáo điều tra GEOINT chuẩn hóa bằng tiếng Việt (Markdown + JSON) kèm chuỗi "
        "bằng chứng, cảnh báo mâu thuẫn và đề xuất bước xác minh tiếp theo."
    )
    open_source_stack = ["Structured Markdown Reporter", "Audit Trail Serializer"]
    limitations_vi = "Báo cáo chỉ dựa trên dữ liệu đã cung cấp và các tác tử đang hoạt động cục bộ."

    async def run(self, ctx: AgentContext) -> AgentOutput:
        next_steps: list[str] = []
        if not ctx.exif.get("gps", {}).get("has_gps"):
            next_steps.append("Ảnh thiếu EXIF GPS: kiểm tra lại nguồn ảnh gốc (tránh ảnh nén qua Zalo/Facebook).")
        if not ctx.ocr_lines:
            next_steps.append(
                "Bật OCR cục bộ (cài PaddleOCR/Tesseract) hoặc nhập thủ công chữ trên biển hiệu, biển số xe, số nhà."
            )
        if not (ctx.observed_timestamp_iso or ctx.exif.get("timestamp_iso")):
            next_steps.append("Bổ sung thời điểm chụp (ngày/giờ UTC+7) và góc bóng đổ để kích hoạt đối chiếu thiên văn NOAA.")
        if ctx.candidates:
            top = ctx.candidates[0]
            next_steps.append(
                f"Đối chiếu ảnh vệ tinh OpenStreetMap / Google Earth quanh tọa độ ({top['latitude']}, {top['longitude']}) thuộc {top['province_name']}."
            )
        if ctx.contradictions:
            next_steps.append("Ưu tiên giải quyết các mâu thuẫn bằng chứng trước khi kết luận vị trí.")

        ctx.next_steps_vi = next_steps

        lines = [
            f"# BÁO CÁO PHÂN TÍCH GEOINT — HỒ SƠ `{ctx.case_id}`",
            "",
            f"- **Tệp ảnh:** `{ctx.filename}`",
            f"- **SHA-256:** `{ctx.sha256}`",
            f"- **Perceptual dHash:** `{ctx.dhash}`",
            f"- **Phán quyết kiểm chứng:** **{ctx.verdict_label_vi}** (`{ctx.verdict}` — {ctx.overall_confidence*100:.1f}%)",
            f"- **Chế độ riêng tư:** {'Bật (không lưu ảnh gốc, không gửi dữ liệu ra ngoài)' if ctx.privacy_mode else 'Mở rộng (opt-in OSM)'}",
            "",
            "## 1. Ứng viên Vị trí Hàng đầu",
        ]
        if ctx.candidates:
            for c in ctx.candidates:
                lines.append(
                    f"- **#{c['rank']} {c['province_name']}** ({c['region']}) — "
                    f"Tọa độ: `{c['latitude']}, {c['longitude']}` — Điểm: **{c['score']*100:.1f}%** "
                    f"(Tác tử hỗ trợ: {', '.join(c['supporting_agents'])})"
                )
        else:
            lines.append("- *Chưa có ứng viên vị trí đủ bằng chứng.*")

        lines.extend(["", "## 2. Mâu thuẫn & Cảnh báo"])
        if ctx.contradictions:
            for item in ctx.contradictions:
                lines.append(
                    f"- [{item['severity'].upper()}] ({', '.join(item['agents_involved'])}): {item['description_vi']}"
                )
        else:
            lines.append("- Không phát hiện mâu thuẫn nghiêm trọng giữa các nguồn bằng chứng.")

        lines.extend(["", "## 3. Khuyến nghị Bước Xác minh Tiếp theo"])
        for step in next_steps:
            lines.append(f"- {step}")

        ctx.markdown_report = "\n".join(lines)

        return AgentOutput(
            agent_id=self.agent_id,
            code=self.code,
            name_vi=self.name_vi,
            layer=self.layer,
            capability_mode=self.capability_mode,
            status="completed",
            execution_ms=0.0,
            summary_vi=f"Đã xuất báo cáo GEOINT Markdown ({len(ctx.markdown_report)} ký tự) và {len(next_steps)} khuyến nghị xác minh.",
            findings={"report_chars": len(ctx.markdown_report), "next_steps_count": len(next_steps)},
            limitations=[self.limitations_vi],
        )
