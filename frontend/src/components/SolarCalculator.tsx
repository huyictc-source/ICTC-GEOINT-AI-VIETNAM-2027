"use client";

import { useState } from "react";
import { Compass, Sun, AlertCircle, CheckCircle2 } from "lucide-react";
import { calculateSolar } from "@/lib/api";
import type { SolarResponse } from "@/types/geoint";

const VN_PRESETS = [
  { name: "Hà Nội", lat: 21.0285, lon: 105.8542 },
  { name: "Đà Nẵng", lat: 16.0544, lon: 108.2022 },
  { name: "TP. Hồ Chí Minh", lat: 10.7769, lon: 106.7009 },
  { name: "Đà Lạt (Lâm Đồng)", lat: 11.9404, lon: 108.4583 },
  { name: "Cần Thơ", lat: 10.0452, lon: 105.7469 },
];

export default function SolarCalculator() {
  const [lat, setLat] = useState("21.0285");
  const [lon, setLon] = useState("105.8542");
  const [timestampIso, setTimestampIso] = useState("2026-06-21T09:30:00+07:00");
  const [observedShadow, setObservedShadow] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SolarResponse | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const data = await calculateSolar({
        latitude: Number(lat),
        longitude: Number(lon),
        timestamp_iso: timestampIso,
        observed_shadow_azimuth: observedShadow.trim() ? Number(observedShadow) : null,
      });
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lỗi tính toán hướng nắng");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <form
        onSubmit={onSubmit}
        className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-6"
      >
        <div className="flex items-center gap-2 text-cyan-300">
          <Sun className="h-5 w-5" />
          <h2 className="text-lg font-semibold">Tính toán Hướng nắng & Bóng đổ (NOAA)</h2>
        </div>
        <p className="text-sm text-slate-400">
          Sử dụng phương trình thiên văn NOAA chạy hoàn toàn cục bộ (không phụ thuộc API ngoài)
          để kiểm chứng thời điểm và góc bóng đổ của vật thể trong ảnh.
        </p>

        <div className="flex flex-wrap gap-2">
          {VN_PRESETS.map((p) => (
            <button
              key={p.name}
              type="button"
              onClick={() => {
                setLat(String(p.lat));
                setLon(String(p.lon));
              }}
              className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs text-slate-200 transition hover:border-cyan-500 hover:text-cyan-300"
            >
              {p.name}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Vĩ độ (Latitude)
            </label>
            <input
              type="number"
              step="0.0001"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">
              Kinh độ (Longitude)
            </label>
            <input
              type="number"
              step="0.0001"
              value={lon}
              onChange={(e) => setLon(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Thời điểm chụp (ISO 8601, múi giờ +07:00)
          </label>
          <input
            type="text"
            value={timestampIso}
            onChange={(e) => setTimestampIso(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs font-medium text-slate-300">
            Phương vị bóng đổ quan sát trên ảnh (0–360°, bấm lên la bàn bên cạnh để đo nhanh)
          </label>
          <input
            type="number"
            min="0"
            max="360"
            step="0.5"
            placeholder="Ví dụ: 270 (bóng đổ về hướng Tây)"
            value={observedShadow}
            onChange={(e) => setObservedShadow(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
          />
        </div>

        {/* Interactive SVG Shadow Direction Compass */}
        <div className="flex items-center gap-4 rounded-xl border border-slate-800 bg-slate-950/70 p-3">
          <svg
            viewBox="0 0 140 140"
            className="h-28 w-28 shrink-0 cursor-crosshair select-none"
            onClick={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const dx = e.clientX - (rect.left + rect.width / 2);
              const dy = e.clientY - (rect.top + rect.height / 2);
              const deg = (Math.atan2(dx, -dy) * 180) / Math.PI;
              const norm = ((deg % 360) + 360) % 360;
              setObservedShadow(norm.toFixed(1));
            }}
          >
            <circle cx="70" cy="70" r="56" fill="#060b16" stroke="#334155" strokeWidth="1.5" />
            <circle cx="70" cy="70" r="34" fill="none" stroke="#1e293b" strokeDasharray="3 3" />
            <text x="70" y="23" textAnchor="middle" fill="#94a3b8" fontSize="9" fontWeight="bold">B (0°)</text>
            <text x="118" y="73" textAnchor="middle" fill="#94a3b8" fontSize="9">Đ (90°)</text>
            <text x="70" y="124" textAnchor="middle" fill="#94a3b8" fontSize="9">N (180°)</text>
            <text x="22" y="73" textAnchor="middle" fill="#94a3b8" fontSize="9">T (270°)</text>
            {result && (
              <>
                <line
                  x1="70"
                  y1="70"
                  x2={70 + 44 * Math.sin((result.solar_azimuth_deg * Math.PI) / 180)}
                  y2={70 - 44 * Math.cos((result.solar_azimuth_deg * Math.PI) / 180)}
                  stroke="#fbbf24"
                  strokeWidth="2.5"
                />
                <line
                  x1="70"
                  y1="70"
                  x2={70 + 44 * Math.sin((result.expected_shadow_azimuth_deg * Math.PI) / 180)}
                  y2={70 - 44 * Math.cos((result.expected_shadow_azimuth_deg * Math.PI) / 180)}
                  stroke="#34d399"
                  strokeWidth="2.5"
                />
              </>
            )}
            {observedShadow.trim() !== "" && !Number.isNaN(Number(observedShadow)) && (
              <line
                x1="70"
                y1="70"
                x2={70 + 48 * Math.sin((Number(observedShadow) * Math.PI) / 180)}
                y2={70 - 48 * Math.cos((Number(observedShadow) * Math.PI) / 180)}
                stroke="#22d3ee"
                strokeWidth="2"
                strokeDasharray="4 2"
              />
            )}
            <circle cx="70" cy="70" r="3.5" fill="#e2e8f0" />
          </svg>
          <div className="space-y-1 text-[11px] text-slate-300">
            <div className="font-semibold text-teal-300">La bàn đo hướng bóng trực quan</div>
            <p className="text-slate-400">
              Bấm trực tiếp lên vòng tròn theo hướng đổ của bóng vật thể để tự điền góc (0–360°).
            </p>
            <div className="flex flex-wrap gap-2 pt-1 text-[10px]">
              <span className="text-amber-300">━ Mặt trời</span>
              <span className="text-emerald-300">━ Bóng lý thuyết</span>
              <span className="text-cyan-300">┅ Bóng quan sát</span>
            </div>
          </div>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-lg border border-rose-500/40 bg-rose-950/50 p-3 text-sm text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:opacity-50"
        >
          {loading ? "Đang tính toán..." : "Tính toán Góc Mặt trời & Bóng đổ"}
        </button>
      </form>

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="mb-4 flex items-center gap-2 text-amber-300">
          <Compass className="h-5 w-5" />
          <h3 className="text-lg font-semibold">Kết quả Thiên văn</h3>
        </div>

        {!result ? (
          <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-slate-800 text-sm text-slate-500">
            Nhập tọa độ & thời gian rồi bấm tính toán để xem góc mặt trời.
          </div>
        ) : (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5">
                <div className="text-xs text-slate-400">Góc cao mặt trời</div>
                <div className="mt-1 text-2xl font-bold text-amber-300">
                  {result.solar_elevation_deg}°
                </div>
                <div className="text-xs text-slate-500">
                  {result.is_daylight ? "Ban ngày (trên đường chân trời)" : "Ban đêm (dưới đường chân trời)"}
                </div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5">
                <div className="text-xs text-slate-400">Phương vị mặt trời</div>
                <div className="mt-1 text-2xl font-bold text-cyan-300">
                  {result.solar_azimuth_deg}°
                </div>
                <div className="text-xs text-slate-500">Tính theo chiều kim đồng hồ từ Bắc (0°)</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5">
                <div className="text-xs text-slate-400">Hướng bóng đổ kỳ vọng</div>
                <div className="mt-1 text-2xl font-bold text-emerald-300">
                  {result.expected_shadow_azimuth_deg}°
                </div>
                <div className="text-xs text-slate-500">Ngược 180° với hướng mặt trời</div>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5">
                <div className="text-xs text-slate-400">Tỷ lệ chiều dài bóng (L / H)</div>
                <div className="mt-1 text-2xl font-bold text-slate-100">
                  {result.shadow_length_ratio !== null ? `${result.shadow_length_ratio}×` : "N/A"}
                </div>
                <div className="text-xs text-slate-500">Chiều dài bóng / chiều cao vật thể</div>
              </div>
            </div>

            {result.shadow_consistency && (
              <div className="flex items-start gap-2.5 rounded-xl border border-cyan-500/30 bg-cyan-950/30 p-4 text-sm text-cyan-100">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-cyan-400" />
                <div>
                  <div className="font-semibold">Đối chiếu bóng quan sát</div>
                  <div className="mt-0.5 text-slate-300">
                    Độ lệch: <strong>{result.shadow_match_delta_deg}°</strong> —{" "}
                    {result.shadow_consistency}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
