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
            Phương vị bóng đổ quan sát trên ảnh (0–360°, tùy chọn)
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
