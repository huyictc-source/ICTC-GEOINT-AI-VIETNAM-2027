"use client";

import { useEffect, useState } from "react";
import { Database, Search, MapPin } from "lucide-react";
import { fetchProvinces } from "@/lib/api";
import type { ProvinceRecord } from "@/types/geoint";
import VietnamMap from "./VietnamMap";

const REGIONS = [
  "",
  "Đồng bằng sông Hồng",
  "Đông Bắc Bộ",
  "Tây Bắc Bộ",
  "Bắc Trung Bộ",
  "Duyên hải Nam Trung Bộ",
  "Tây Nguyên",
  "Đông Nam Bộ",
  "Đồng bằng sông Cửu Long",
];

export default function GeoBrainExplorer() {
  const [query, setQuery] = useState("");
  const [region, setRegion] = useState("");
  const [provinces, setProvinces] = useState<ProvinceRecord[]>([]);
  const [selected, setSelected] = useState<ProvinceRecord | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      try {
        const res = await fetchProvinces(query, region);
        if (!cancelled) {
          setProvinces(res.provinces);
          if (res.provinces.length > 0 && !selected) {
            setSelected(res.provinces[0]);
          }
        }
      } catch {
        // handled silently if backend offline
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    const timer = setTimeout(load, 200);
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [query, region]);

  const mapPoints = selected
    ? [
        {
          id: selected.code,
          label: selected.name,
          sublabel: `${selected.region} · Biển số: ${selected.plates.join(", ")}`,
          latitude: selected.lat,
          longitude: selected.lon,
          isPrimary: true,
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-3 flex items-center gap-2 text-cyan-300">
          <Database className="h-5 w-5" />
          <h2 className="text-lg font-semibold">
            Vietnam Geo Brain — Cơ sở Tri thức Địa lý 63 Tỉnh/Thành
          </h2>
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Tra cứu tên tỉnh, biển số (29, 43, 51...), mã vùng (024, 028...), quốc lộ (QL14, CT01)..."
              className="w-full rounded-xl border border-slate-700 bg-slate-950 py-2 pr-3 pl-9 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </div>
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 focus:border-cyan-500 focus:outline-none"
          >
            {REGIONS.map((r) => (
              <option key={r || "all"} value={r}>
                {r || "Tất cả 8 vùng địa lý"}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="max-h-[460px] space-y-2 overflow-y-auto pr-1 lg:col-span-2">
          <div className="text-xs text-slate-400">
            {loading ? "Đang tải..." : `Tìm thấy ${provinces.length} đơn vị địa phương`}
          </div>
          {provinces.map((p) => {
            const active = selected?.code === p.code;
            return (
              <button
                key={p.code}
                type="button"
                onClick={() => setSelected(p)}
                className={`w-full rounded-xl border p-3.5 text-left transition ${
                  active
                    ? "border-cyan-500 bg-cyan-950/30"
                    : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100">{p.name}</span>
                  <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-cyan-300">
                    {p.plates.join(", ")}
                  </span>
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  {p.region} · Mã vùng: {p.phone_codes.join(", ")}
                </div>
              </button>
            );
          })}
        </div>

        <div className="space-y-4 lg:col-span-3">
          <VietnamMap points={mapPoints} heightClass="h-72" />
          {selected && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 text-sm">
              <div className="mb-3 flex items-center justify-between">
                <div className="flex items-center gap-2 text-base font-semibold text-slate-100">
                  <MapPin className="h-4 w-4 text-cyan-400" />
                  {selected.name} ({selected.code})
                </div>
                <span className="font-mono text-xs text-slate-400">
                  {selected.lat.toFixed(4)}, {selected.lon.toFixed(4)}
                </span>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <span className="text-xs text-slate-400">Vùng địa lý:</span>
                  <div className="text-slate-200">{selected.region}</div>
                </div>
                <div>
                  <span className="text-xs text-slate-400">Biên độ độ cao:</span>
                  <div className="text-slate-200">
                    {selected.elevation_m[0]}m — {selected.elevation_m[1]}m
                  </div>
                </div>
                <div>
                  <span className="text-xs text-slate-400">Địa hình đặc trưng:</span>
                  <div className="text-slate-200">{selected.terrain.join(", ")}</div>
                </div>
                <div>
                  <span className="text-xs text-slate-400">Sinh thái / Thực vật:</span>
                  <div className="text-slate-200">{selected.biomes.join(", ")}</div>
                </div>
                <div className="sm:col-span-2">
                  <span className="text-xs text-slate-400">Tuyến giao thông chính:</span>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {selected.highways.map((hw) => (
                      <span
                        key={hw}
                        className="rounded-md border border-slate-700 bg-slate-800 px-2 py-0.5 font-mono text-xs text-amber-300"
                      >
                        {hw}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
