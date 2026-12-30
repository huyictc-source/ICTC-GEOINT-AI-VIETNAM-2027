"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  Cpu,
  Download,
  ExternalLink,
  EyeOff,
  FileText,
  Flame,
  Globe,
  Layers,
  MapPin,
  ShieldCheck,
  Sun,
  Upload,
} from "lucide-react";
import {
  analyzeImage,
  downloadStrippedExif,
  fetchAgents,
  fetchCaseDetail,
  fetchCases,
  fetchHealth,
} from "@/lib/api";
import type {
  AgentDescriptor,
  AnalysisSummary,
  CapabilityMode,
  CaseHistoryItem,
  HealthResponse,
} from "@/types/geoint";
import VietnamMap, { type MapMarkerPoint } from "./VietnamMap";
import SolarCalculator from "./SolarCalculator";
import GeoBrainExplorer from "./GeoBrainExplorer";
import DesktopUpdateBar from "./DesktopUpdateBar";

type ActiveTab = "workbench" | "geobrain" | "solar" | "agents";

function CapabilityBadge({ mode }: { mode: CapabilityMode }) {
  if (mode === "live") {
    return (
      <span className="rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
        LIVE THỰC TẾ
      </span>
    );
  }
  if (mode === "hybrid") {
    return (
      <span className="rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 text-[10px] font-semibold text-amber-300">
        HYBRID
      </span>
    );
  }
  return (
    <span className="rounded-full border border-slate-600 bg-slate-800 px-2 py-0.5 text-[10px] font-semibold text-slate-300">
      PLUGIN READY
    </span>
  );
}

export default function GeointWorkbench() {
  const [tab, setTab] = useState<ActiveTab>("workbench");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [agents, setAgents] = useState<AgentDescriptor[]>([]);
  const [cases, setCases] = useState<CaseHistoryItem[]>([]);

  // Workbench form state
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [manualTextClues, setManualTextClues] = useState("");
  const [observedTimestampIso, setObservedTimestampIso] = useState("");
  const [observedShadowAzimuth, setObservedShadowAzimuth] = useState("");
  const [privacyMode, setPrivacyMode] = useState(true);
  const [enableLiveOsint, setEnableLiveOsint] = useState(false);
  const [enableLocalVlm, setEnableLocalVlm] = useState(false);
  const [geminiApiKey, setGeminiApiKey] = useState("");

  const [analyzing, setAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisSummary | null>(null);
  const [expandedAgent, setExpandedAgent] = useState<string | null>(null);

  useEffect(() => {
    async function bootstrap() {
      try {
        const [h, a, c] = await Promise.all([fetchHealth(), fetchAgents(), fetchCases(12)]);
        setHealth(h);
        setAgents(a);
        setCases(c);
        setBackendError(null);
      } catch (err) {
        setBackendError(
          err instanceof Error
            ? `Chưa kết nối được FastAPI Backend (http://127.0.0.1:8000): ${err.message}`
            : "Chưa kết nối được FastAPI Backend."
        );
      }
    }
    bootstrap();
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  function onFileSelected(selected: File | null) {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setFile(selected);
    setAnalysisError(null);
    if (selected) {
      setPreviewUrl(URL.createObjectURL(selected));
    } else {
      setPreviewUrl(null);
    }
  }

  async function onRunAnalysis(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setAnalysisError("Vui lòng chọn tệp ảnh cần phân tích.");
      return;
    }
    setAnalyzing(true);
    setAnalysisError(null);
    try {
      const summary = await analyzeImage({
        file,
        manualTextClues,
        observedTimestampIso,
        observedShadowAzimuth,
        privacyMode,
        enableLiveOsint: !privacyMode && enableLiveOsint,
        enableLocalVlm,
        geminiApiKey: !privacyMode ? geminiApiKey : "",
      });
      setResult(summary);
      fetchCases(12).then(setCases).catch(() => {});
    } catch (err) {
      setAnalysisError(err instanceof Error ? err.message : "Lỗi phân tích ảnh.");
    } finally {
      setAnalyzing(false);
    }
  }

  async function onStripExifDownload() {
    if (!file) return;
    try {
      const blob = await downloadStrippedExif(file);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `clean_${file.name.replace(/\.[^.]+$/, "")}.jpg`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setAnalysisError(err instanceof Error ? err.message : "Lỗi xóa EXIF.");
    }
  }

  async function onLoadSavedCase(caseId: string) {
    try {
      const saved = await fetchCaseDetail(caseId);
      setResult(saved);
      setTab("workbench");
    } catch (err) {
      setAnalysisError(err instanceof Error ? err.message : "Không thể tải hồ sơ.");
    }
  }

  function onDownloadMarkdownReport() {
    if (!result) return;
    const blob = new Blob([result.markdown_report], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.case_id}_GEOINT_Report.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const mapPoints: MapMarkerPoint[] = useMemo(() => {
    if (!result) return [];
    return result.candidates.map((c) => ({
      id: `${c.rank}-${c.province_code}`,
      label: `#${c.rank} ${c.province_name}`,
      sublabel: `${c.region} · Tác tử: ${c.supporting_agents.join(", ")}`,
      latitude: c.latitude,
      longitude: c.longitude,
      score: c.score,
      isPrimary: c.rank === 1,
    }));
  }, [result]);

  return (
    <div className="min-h-screen bg-[#070d1a] text-slate-100">
      {/* Top Command Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#070d1a]/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-500/40 bg-cyan-500/15 text-cyan-300">
              <Globe className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-base font-bold tracking-tight text-white sm:text-lg">
                ICTC GEOINT AI VIETNAM PROFESSIONAL 2027
              </h1>
              <p className="text-xs text-slate-400">
                Nền tảng Truy vết & Định vị Ảnh Nguồn mở · 20 AI Agents · Privacy-First
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 text-xs">
            <DesktopUpdateBar fallbackVersion={health?.version || "1.3.0"} />
            {health ? (
              <div className="flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-emerald-300">
                <Activity className="h-3.5 w-3.5" />
                <span>
                  API Hoạt động · {health.vietnam_provinces_loaded} tỉnh · OCR:{" "}
                  {health.ocr_engine_detected} · Ollama: {health.ollama_status || "offline"}
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-2 rounded-full border border-rose-500/30 bg-rose-500/10 px-3 py-1 text-rose-300">
                <AlertTriangle className="h-3.5 w-3.5" />
                <span>Backend chưa kết nối</span>
              </div>
            )}
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mx-auto flex max-w-7xl gap-1 overflow-x-auto px-4 pb-2 sm:px-6">
          {[
            { id: "workbench", label: "Phân tích Ảnh & 20 Agent", icon: Cpu },
            { id: "geobrain", label: "Vietnam Geo Brain (34 Tỉnh/Thành)", icon: MapPin },
            { id: "solar", label: "Hướng nắng NOAA", icon: Sun },
            { id: "agents", label: "Kiến trúc 20 Agent & Hồ sơ", icon: Layers },
          ].map((item) => {
            const Icon = item.icon;
            const active = tab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id as ActiveTab)}
                className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium whitespace-nowrap transition ${
                  active
                    ? "bg-cyan-500/20 text-cyan-200 ring-1 ring-cyan-500/40"
                    : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-200"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </button>
            );
          })}
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {backendError && (
          <div className="mb-6 flex items-start gap-3 rounded-xl border border-rose-500/40 bg-rose-950/40 p-4 text-sm text-rose-200">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" />
            <div>
              <div className="font-semibold">Không thể kết nối máy chủ phân tích Python FastAPI</div>
              <p className="mt-1 text-xs text-rose-200/80">{backendError}</p>
            </div>
          </div>
        )}

        {/* TAB 1: WORKBENCH */}
        {tab === "workbench" && (
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Left Upload & Controls */}
            <form
              onSubmit={onRunAnalysis}
              className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-4"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold tracking-wide text-cyan-300 uppercase">
                  1. Nạp Ảnh & Manh mối
                </h2>
                <span className="inline-flex items-center gap-1 text-[11px] text-emerald-300">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  Không lưu ảnh gốc
                </span>
              </div>

              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-700 bg-slate-950/80 p-5 text-center transition hover:border-cyan-500">
                <Upload className="mb-2 h-7 w-7 text-cyan-400" />
                <span className="text-sm font-medium text-slate-200">
                  {file ? file.name : "Chọn hoặc kéo thả ảnh (JPG, PNG, WEBP)"}
                </span>
                <span className="mt-1 text-xs text-slate-500">
                  Tối đa 25 MB · Giữ nguyên ảnh gốc để đọc EXIF/GPS nếu có
                </span>
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => onFileSelected(e.target.files?.[0] || null)}
                />
              </label>

              {previewUrl && (
                <div className="space-y-2">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={previewUrl}
                    alt="Xem trước ảnh phân tích"
                    className="max-h-52 w-full rounded-xl border border-slate-800 object-contain bg-slate-950"
                  />
                  <button
                    type="button"
                    onClick={onStripExifDownload}
                    className="flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-emerald-500 hover:text-emerald-300"
                  >
                    <EyeOff className="h-3.5 w-3.5" />
                    Xóa sạch EXIF & tải bản an toàn quyền riêng tư
                  </button>
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-medium text-slate-300">
                  Manh mối chữ quan sát trên ảnh (tùy chọn)
                </label>
                <textarea
                  rows={3}
                  value={manualTextClues}
                  onChange={(e) => setManualTextClues(e.target.value)}
                  placeholder="Ví dụ: Biển số 43A-567.89, biển hiệu 0236 3821 999, đường Võ Nguyên Giáp, Đà Nẵng, QL1A..."
                  className="w-full rounded-xl border border-slate-700 bg-slate-950 p-2.5 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-300">
                    Thời gian chụp (ISO, tùy chọn)
                  </label>
                  <input
                    type="text"
                    placeholder="2026-06-21T09:30:00+07:00"
                    value={observedTimestampIso}
                    onChange={(e) => setObservedTimestampIso(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 font-mono text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-300">
                    Góc bóng đổ (0–360°)
                  </label>
                  <input
                    type="number"
                    min="0"
                    max="360"
                    placeholder="VD: 270"
                    value={observedShadowAzimuth}
                    onChange={(e) => setObservedShadowAzimuth(e.target.value)}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                  />
                </div>
              </div>

              <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                <label className="flex cursor-pointer items-center justify-between gap-2">
                  <span className="text-slate-200">Chế độ Riêng tư Nghiêm ngặt (Khuyên dùng)</span>
                  <input
                    type="checkbox"
                    checked={privacyMode}
                    onChange={(e) => {
                      setPrivacyMode(e.target.checked);
                      if (e.target.checked) setEnableLiveOsint(false);
                    }}
                    className="h-4 w-4 accent-cyan-500"
                  />
                </label>
                <label className="flex cursor-pointer items-center justify-between gap-2">
                  <span className={privacyMode ? "text-slate-500" : "text-slate-300"}>
                    Truy vấn GIS trực tuyến (ArcGIS / OSM / Open-Meteo — opt-in)
                  </span>
                  <input
                    type="checkbox"
                    disabled={privacyMode}
                    checked={!privacyMode && enableLiveOsint}
                    onChange={(e) => setEnableLiveOsint(e.target.checked)}
                    className="h-4 w-4 accent-amber-500 disabled:opacity-40"
                  />
                </label>
                <label className="flex cursor-pointer items-center justify-between gap-2">
                  <span className="text-slate-300">
                    Bật VLM cục bộ (Ollama Qwen2.5-VL / LLaVA)
                  </span>
                  <input
                    type="checkbox"
                    checked={enableLocalVlm}
                    onChange={(e) => setEnableLocalVlm(e.target.checked)}
                    className="h-4 w-4 accent-emerald-500"
                  />
                </label>
                {!privacyMode && (
                  <div className="pt-1.5 border-t border-slate-800">
                    <label className="mb-1 block text-[11px] font-medium text-cyan-300">
                      Gemini 2.5 Flash Vision API Key (tùy chọn BYOK — không lưu xuống đĩa)
                    </label>
                    <input
                      type="password"
                      placeholder="AIza... (để trống nếu không dùng)"
                      value={geminiApiKey}
                      onChange={(e) => setGeminiApiKey(e.target.value)}
                      className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 font-mono text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
                    />
                  </div>
                )}
              </div>

              {analysisError && (
                <div className="rounded-lg border border-rose-500/40 bg-rose-950/50 p-2.5 text-xs text-rose-200">
                  {analysisError}
                </div>
              )}

              <button
                type="submit"
                disabled={analyzing || !file}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-cyan-500 px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-400 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Bot className="h-4 w-4" />
                {analyzing ? "Đang chạy 20 AI Agent..." : "Kích hoạt Pipeline 20 AI Agent"}
              </button>
            </form>

            {/* Right Results Panel */}
            <div className="space-y-5 lg:col-span-8">
              {!result ? (
                <div className="flex min-h-[460px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-800 bg-slate-900/30 p-8 text-center">
                  <Globe className="mb-3 h-12 w-12 text-slate-700" />
                  <h3 className="text-base font-semibold text-slate-300">
                    Sẵn sàng phân tích GEOINT bằng 20 AI Agent
                  </h3>
                  <p className="mt-2 max-w-lg text-xs leading-relaxed text-slate-500">
                    Tải lên một bức ảnh để chạy quy trình 4 tầng: Pháp y EXIF/ELA & Sắc độ →
                    OCR & Vietnam Geo Brain (Biển số, Mã vùng, Địa danh) → Hướng nắng NOAA, Địa hình,
                    Thực vật & Overpass QL → Hợp nhất bằng chứng & Kiểm chứng mâu thuẫn.
                  </p>
                </div>
              ) : (
                <>
                  {/* Verdict Banner */}
                  <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
                    <div className="flex flex-wrap items-start justify-between gap-4">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="rounded-md bg-slate-800 px-2 py-0.5 font-mono text-xs text-cyan-300">
                            {result.case_id}
                          </span>
                          <span className="text-xs text-slate-400">
                            {result.total_execution_ms} ms · {result.agents_executed}/20 Tác tử
                          </span>
                        </div>
                        <h2 className="mt-2 text-lg font-bold text-white">
                          {result.verdict_label_vi}
                        </h2>
                        <div className="mt-1 text-xs text-slate-400">
                          SHA-256: <code className="text-slate-300">{result.sha256.slice(0, 24)}…</code> ·
                          dHash: <code className="text-slate-300">{result.dhash}</code>
                        </div>
                      </div>

                      <div className="flex items-center gap-3">
                        <div className="text-right">
                          <div className="text-[11px] text-slate-400">Độ tin cậy tổng hợp</div>
                          <div className="text-2xl font-bold text-cyan-300">
                            {(result.overall_confidence * 100).toFixed(1)}%
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={onDownloadMarkdownReport}
                          className="flex items-center gap-1.5 rounded-xl border border-cyan-500/40 bg-cyan-500/15 px-3 py-2 text-xs font-medium text-cyan-200 hover:bg-cyan-500/25"
                        >
                          <Download className="h-4 w-4" />
                          Tải Báo cáo .MD
                        </button>
                      </div>
                    </div>

                    {result.contradictions.length > 0 && (
                      <div className="mt-4 space-y-2 rounded-xl border border-rose-500/40 bg-rose-950/40 p-3.5">
                        <div className="flex items-center gap-2 text-xs font-semibold text-rose-300">
                          <AlertTriangle className="h-4 w-4" />
                          Phát hiện {result.contradictions.length} mâu thuẫn bằng chứng
                        </div>
                        {result.contradictions.map((c, idx) => (
                          <div key={idx} className="text-xs text-rose-100">
                            • <strong>[{c.severity.toUpperCase()}]</strong> ({c.agents_involved.join(", ")}):{" "}
                            {c.description_vi}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Map + Candidate Ranking */}
                  <div className="grid gap-4 md:grid-cols-2">
                    <VietnamMap points={mapPoints} heightClass="h-72" />
                    <div className="space-y-3 rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
                      <h3 className="text-xs font-semibold tracking-wide text-cyan-300 uppercase">
                        Ứng viên Vị trí (Hợp nhất Bằng chứng)
                      </h3>
                      {result.candidates.length === 0 ? (
                        <p className="text-xs text-slate-400">
                          Chưa có bằng chứng định vị (EXIF GPS / Biển số / Mã vùng / Địa danh). Hệ thống
                          không suy đoán vị trí giả.
                        </p>
                      ) : (
                        <div className="space-y-2.5">
                          {result.candidates.map((c) => (
                            <div
                              key={c.province_code}
                              className="rounded-xl border border-slate-800 bg-slate-950/90 p-3"
                            >
                              <div className="flex items-center justify-between">
                                <span className="text-sm font-semibold text-white">
                                  #{c.rank} {c.province_name}
                                </span>
                                <span className="font-mono text-xs font-bold text-emerald-300">
                                  {(c.score * 100).toFixed(1)}%
                                </span>
                              </div>
                              <div className="mt-0.5 text-[11px] text-slate-400">
                                {c.region} · {c.latitude.toFixed(4)}, {c.longitude.toFixed(4)}
                              </div>
                              <div className="mt-1.5 text-[11px] text-slate-300">
                                {c.supporting_evidence[0]}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}

                      {result.next_steps_vi.length > 0 && (
                        <div className="border-t border-slate-800 pt-3">
                          <div className="mb-1.5 text-[11px] font-semibold text-amber-300">
                            Bước xác minh đề xuất
                          </div>
                          <ul className="space-y-1 text-[11px] text-slate-300">
                            {result.next_steps_vi.map((step, i) => (
                              <li key={i}>• {step}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Visual ELA Forensics Heatmap */}
                  {result.ela_heatmap_data_url && (
                    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
                      <div className="mb-2 flex items-center justify-between">
                        <div className="flex items-center gap-2 text-xs font-semibold tracking-wide text-amber-300 uppercase">
                          <Flame className="h-4 w-4" />
                          Bản đồ Nhiệt Pháp y ELA (Agent A03 — Phát hiện Sai số Nén Cục bộ)
                        </div>
                        <span className="text-[11px] text-slate-400">
                          Vùng đỏ/vàng rực bất thường có thể là dấu hiệu cắt ghép hoặc chèn chữ
                        </span>
                      </div>
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={result.ela_heatmap_data_url}
                        alt="Bản đồ nhiệt ELA"
                        className="max-h-56 w-full rounded-xl border border-slate-800 bg-slate-950 object-contain"
                      />
                    </div>
                  )}

                  {/* 20-Agent Execution Matrix */}
                  <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                    <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                      <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
                        <FileText className="h-4 w-4 text-cyan-400" />
                        Chi tiết Thực thi 20 AI Agent
                      </h3>
                      <div className="flex gap-2 text-[11px] text-slate-400">
                        <span>Live: {result.agents_live}</span>
                        <span>·</span>
                        <span>Hybrid: {result.agents_hybrid}</span>
                        <span>·</span>
                        <span>Plugin Ready: {result.agents_plugin_ready}</span>
                      </div>
                    </div>

                    <div className="space-y-2">
                      {result.agent_results.map((ag) => {
                        const open = expandedAgent === ag.agent_id;
                        return (
                          <div
                            key={ag.agent_id}
                            className="rounded-xl border border-slate-800 bg-slate-950/80"
                          >
                            <button
                              type="button"
                              onClick={() => setExpandedAgent(open ? null : ag.agent_id)}
                              className="flex w-full items-center justify-between gap-3 p-3 text-left hover:bg-slate-900/60"
                            >
                              <div className="min-w-0 flex-1">
                                <div className="flex flex-wrap items-center gap-2">
                                  <span className="font-mono text-xs font-bold text-cyan-400">
                                    {ag.agent_id}
                                  </span>
                                  <span className="text-xs font-semibold text-slate-100">
                                    {ag.name_vi}
                                  </span>
                                  <CapabilityBadge mode={ag.capability_mode} />
                                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-400">
                                    {ag.status}
                                  </span>
                                </div>
                                <p className="mt-1 truncate text-xs text-slate-400">
                                  {ag.summary_vi}
                                </p>
                              </div>
                              <span className="shrink-0 font-mono text-[11px] text-slate-500">
                                {ag.execution_ms} ms
                              </span>
                            </button>
                            {open && (
                              <div className="space-y-2 border-t border-slate-800 p-3 text-xs">
                                <p className="text-slate-200">{ag.summary_vi}</p>
                                {ag.warnings.length > 0 && (
                                  <div className="rounded-lg bg-amber-950/40 p-2 text-amber-200">
                                    Cảnh báo: {ag.warnings.join(" | ")}
                                  </div>
                                )}
                                {ag.limitations.length > 0 && (
                                  <div className="text-[11px] text-slate-400">
                                    Giới hạn minh bạch: {ag.limitations.join(" ")}
                                  </div>
                                )}
                                {typeof ag.findings?.overpass_turbo_url === "string" && (
                                  <a
                                    href={ag.findings.overpass_turbo_url}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-1 text-[11px] font-medium text-cyan-200 hover:bg-cyan-500/25"
                                  >
                                    <ExternalLink className="h-3.5 w-3.5" />
                                    Mở câu truy vấn trên Overpass Turbo (OSM)
                                  </a>
                                )}
                                <pre className="max-h-52 overflow-auto rounded-lg bg-slate-900 p-2.5 font-mono text-[11px] text-cyan-200">
                                  {JSON.stringify(ag.findings, null, 2)}
                                </pre>
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        {/* TAB 2: VIETNAM GEO BRAIN */}
        {tab === "geobrain" && <GeoBrainExplorer />}

        {/* TAB 3: SOLAR */}
        {tab === "solar" && <SolarCalculator />}

        {/* TAB 4: 20 AGENTS & HISTORY */}
        {tab === "agents" && (
          <div className="space-y-8">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <h2 className="text-lg font-semibold text-white">
                Danh mục Kiến trúc 20 AI Agent (Minh bạch Trạng thái)
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                Hệ thống phân tách rõ tác tử đang chạy thuật toán thực tế (LIVE), tác tử lai (HYBRID)
                và cổng plugin chờ nạp mô hình GPU/API (PLUGIN READY). Tuyệt đối không giả lập kết quả.
              </p>
              <div className="mt-4 grid gap-3 md:grid-cols-2">
                {agents.map((a) => (
                  <div
                    key={a.agent_id}
                    className="rounded-xl border border-slate-800 bg-slate-950/80 p-4"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-bold text-cyan-400">
                        {a.agent_id} · {a.name_vi}
                      </span>
                      <CapabilityBadge mode={a.capability_mode} />
                    </div>
                    <div className="mt-1 text-[11px] text-slate-500">{a.layer}</div>
                    <p className="mt-2 text-xs text-slate-300">{a.description_vi}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {a.open_source_stack.map((tech) => (
                        <span
                          key={tech}
                          className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300"
                        >
                          {tech}
                        </span>
                      ))}
                    </div>
                    <div className="mt-2 text-[11px] text-amber-300/80">
                      Giới hạn: {a.limitations_vi}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="mb-3 flex items-center gap-2 text-base font-semibold text-white">
                <CheckCircle2 className="h-5 w-5 text-emerald-400" />
                Lịch sử Hồ sơ Điều tra (Lưu cục bộ SQLite — Không lưu ảnh gốc)
              </div>
              {cases.length === 0 ? (
                <p className="text-xs text-slate-500">Chưa có hồ sơ phân tích nào được ghi nhận.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-slate-400">
                      <tr>
                        <th className="py-2 pr-4">Mã hồ sơ</th>
                        <th className="py-2 pr-4">Tệp ảnh</th>
                        <th className="py-2 pr-4">Địa phương ứng viên</th>
                        <th className="py-2 pr-4">Phán quyết</th>
                        <th className="py-2 pr-4">Tin cậy</th>
                        <th className="py-2">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {cases.map((c) => (
                        <tr key={c.case_id} className="text-slate-200">
                          <td className="py-2.5 pr-4 font-mono text-cyan-300">{c.case_id}</td>
                          <td className="py-2.5 pr-4">{c.filename}</td>
                          <td className="py-2.5 pr-4">{c.primary_province || "Chưa xác định"}</td>
                          <td className="py-2.5 pr-4 font-mono text-[11px]">{c.verdict}</td>
                          <td className="py-2.5 pr-4 font-mono">
                            {(c.overall_confidence * 100).toFixed(1)}%
                          </td>
                          <td className="py-2.5">
                            <button
                              type="button"
                              onClick={() => onLoadSavedCase(c.case_id)}
                              className="rounded-md border border-cyan-500/40 bg-cyan-500/15 px-2 py-1 text-[11px] font-medium text-cyan-200 hover:bg-cyan-500/25"
                            >
                              Mở lại báo cáo
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
