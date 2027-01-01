"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bot,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  Copy,
  Cpu,
  Download,
  ExternalLink,
  EyeOff,
  FileJson,
  FileText,
  Flame,
  Globe,
  Layers,
  MapPin,
  ScanText,
  ShieldCheck,
  SlidersHorizontal,
  Sun,
  Upload,
} from "lucide-react";
import {
  analyzeImage,
  downloadAnonymizedImage,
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
type ResultSubTab = "overview" | "evidence" | "forensics" | "agents" | "audit";

function CapabilityBadge({ mode }: { mode: CapabilityMode }) {
  if (mode === "live") {
    return (
      <span className="rounded border border-teal-500/40 bg-teal-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-teal-300">
        LIVE
      </span>
    );
  }
  if (mode === "hybrid") {
    return (
      <span className="rounded border border-amber-500/40 bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
        HYBRID
      </span>
    );
  }
  return (
    <span className="rounded border border-slate-600 bg-slate-800 px-1.5 py-0.5 text-[10px] font-semibold text-slate-300">
      PLUGIN
    </span>
  );
}

function StatusPill({ status }: { status: string }) {
  const styles: Record<string, string> = {
    completed: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
    degraded: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    plugin_required: "bg-slate-800 text-slate-300 border-slate-700",
    skipped: "bg-slate-900 text-slate-400 border-slate-800",
    error: "bg-rose-500/15 text-rose-300 border-rose-500/40",
  };
  return (
    <span
      className={`rounded border px-1.5 py-0.5 font-mono text-[10px] ${
        styles[status] || styles.skipped
      }`}
    >
      {status}
    </span>
  );
}

function VerdictBadge({ verdict }: { verdict: AnalysisSummary["verdict"] }) {
  const cfg: Record<AnalysisSummary["verdict"], { label: string; cls: string }> = {
    VERIFIED_HIGH: {
      label: "HỖ TRỢ MẠNH",
      cls: "border-emerald-500/40 bg-emerald-500/15 text-emerald-300",
    },
    PROBABLE_CORROBORATED: {
      label: "HỖ TRỢ TRUNG BÌNH",
      cls: "border-teal-500/40 bg-teal-500/15 text-teal-200",
    },
    WEAK_HYPOTHESIS: {
      label: "GIẢ THUYẾT SƠ BỘ",
      cls: "border-amber-500/40 bg-amber-500/15 text-amber-200",
    },
    CONFLICT_DETECTED: {
      label: "CÓ MÂU THUẪN",
      cls: "border-rose-500/50 bg-rose-500/15 text-rose-300",
    },
    INSUFFICIENT_EVIDENCE: {
      label: "CHƯA ĐỦ BẰNG CHỨNG",
      cls: "border-slate-600 bg-slate-800 text-slate-300",
    },
  };
  const item = cfg[verdict] || cfg.INSUFFICIENT_EVIDENCE;
  return (
    <span className={`rounded-md border px-2 py-0.5 text-[10px] font-bold tracking-wide ${item.cls}`}>
      {item.label}
    </span>
  );
}

export default function GeointWorkbench() {
  const [tab, setTab] = useState<ActiveTab>("workbench");
  const [resultTab, setResultTab] = useState<ResultSubTab>("overview");
  const [layerFilter, setLayerFilter] = useState<string>("all");
  const [auditFormat, setAuditFormat] = useState<"markdown" | "json">("markdown");
  const [copiedAudit, setCopiedAudit] = useState(false);

  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [agents, setAgents] = useState<AgentDescriptor[]>([]);
  const [cases, setCases] = useState<CaseHistoryItem[]>([]);

  // Intake form state
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [showAdvancedClues, setShowAdvancedClues] = useState(false);
  const [manualTextClues, setManualTextClues] = useState("");
  const [observedTimestampIso, setObservedTimestampIso] = useState("");
  const [observedShadowAzimuth, setObservedShadowAzimuth] = useState("");
  const [privacyMode, setPrivacyMode] = useState(true);
  const [enableLiveOsint, setEnableLiveOsint] = useState(false);
  const [enableLocalVlm, setEnableLocalVlm] = useState(false);
  const [geminiApiKey, setGeminiApiKey] = useState("");
  const [consentChecked, setConsentChecked] = useState(true);

  const [analyzing, setAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [privacyToast, setPrivacyToast] = useState<string | null>(null);
  const [showOcrBoxes, setShowOcrBoxes] = useState(true);
  const [result, setResult] = useState<AnalysisSummary | null>(null);
  const [expandedAgent, setExpandedAgent] = useState<string | null>(null);

  useEffect(() => {
    async function bootstrap() {
      try {
        const [h, a, c] = await Promise.all([fetchHealth(), fetchAgents(), fetchCases(15)]);
        setHealth(h);
        setAgents(a);
        setCases(c);
        setBackendError(null);
      } catch (err) {
        setBackendError(
          err instanceof Error
            ? `Chưa kết nối được máy chủ phân tích nội bộ: ${err.message}`
            : "Chưa kết nối được máy chủ phân tích nội bộ."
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
    if (!consentChecked) {
      setAnalysisError("Vui lòng xác nhận ảnh thuộc phạm vi cảnh quan công cộng / được phép xử lý.");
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
      setResultTab("overview");
      fetchCases(15).then(setCases).catch(() => {});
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
      setPrivacyToast("Đã xóa sạch siêu dữ liệu EXIF/GPS.");
      setTimeout(() => setPrivacyToast(null), 3500);
    } catch (err) {
      setAnalysisError(err instanceof Error ? err.message : "Lỗi xóa EXIF.");
    }
  }

  async function onAnonymizeDownload() {
    if (!file) return;
    try {
      const { blob, facesBlurred } = await downloadAnonymizedImage(file);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `anon_${file.name.replace(/\.[^.]+$/, "")}.jpg`;
      a.click();
      URL.revokeObjectURL(url);
      setPrivacyToast(
        `Đã xóa EXIF và tự động làm mờ ${facesBlurred} khuôn mặt (YuNet ONNX offline).`
      );
      setTimeout(() => setPrivacyToast(null), 4500);
    } catch (err) {
      setAnalysisError(err instanceof Error ? err.message : "Lỗi ẩn danh ảnh.");
    }
  }

  function onDownloadGeoJson() {
    if (!result) return;
    const fc = {
      type: "FeatureCollection",
      properties: {
        case_id: result.case_id,
        verdict: result.verdict,
        overall_confidence: result.overall_confidence,
      },
      features: result.candidates.map((c) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [c.longitude, c.latitude] },
        properties: {
          rank: c.rank,
          province_code: c.province_code,
          province_name: c.province_name,
          region: c.region,
          score: c.score,
          supporting_agents: c.supporting_agents,
          summary: c.supporting_evidence[0] || "",
        },
      })),
    };
    const blob = new Blob([JSON.stringify(fc, null, 2)], { type: "application/geo+json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.case_id}_GEOINT.geojson`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function onDownloadKml() {
    if (!result) return;
    const placemarks = result.candidates
      .map(
        (c) => `    <Placemark>
      <name>#${c.rank} ${c.province_name} (${(c.score * 100).toFixed(1)}%)</name>
      <description>${c.region} | Agents: ${c.supporting_agents.join(", ")}</description>
      <Point><coordinates>${c.longitude},${c.latitude},0</coordinates></Point>
    </Placemark>`
      )
      .join("\n");
    const kml = `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>ICTC GEOINT ${result.case_id}</name>
${placemarks}
  </Document>
</kml>`;
    const blob = new Blob([kml], { type: "application/vnd.google-earth.kml+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.case_id}_GEOINT.kml`;
    a.click();
    URL.revokeObjectURL(url);
  }

  async function onLoadSavedCase(caseId: string) {
    try {
      const saved = await fetchCaseDetail(caseId);
      setResult(saved);
      setResultTab("overview");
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

  function onDownloadJsonReport() {
    if (!result) return;
    const cleanReport = {
      ...result,
      ela_heatmap_data_url: result.ela_heatmap_data_url ? "[PNG_BASE64_OMITTED]" : null,
      depth_heatmap_data_url: result.depth_heatmap_data_url ? "[PNG_BASE64_OMITTED]" : null,
    };
    const blob = new Blob([JSON.stringify(cleanReport, null, 2)], {
      type: "application/json;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.case_id}_GEOINT_Audit.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function onCopyAuditText() {
    if (!result) return;
    const payload =
      auditFormat === "markdown"
        ? result.markdown_report
        : JSON.stringify(
            { ...result, ela_heatmap_data_url: result.ela_heatmap_data_url ? "[PNG_BASE64_OMITTED]" : null },
            null,
            2
          );
    navigator.clipboard.writeText(payload).then(() => {
      setCopiedAudit(true);
      setTimeout(() => setCopiedAudit(false), 1800);
    });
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

  // Derived structured artifacts from agent outputs
  const derived = useMemo(() => {
    if (!result) return null;
    const byId = Object.fromEntries(result.agent_results.map((a) => [a.agent_id, a]));
    const allEvidences = result.agent_results.flatMap((a) => a.evidences || []);
    const a02 = byId["A02"]?.findings || {};
    const a03 = byId["A03"]?.findings || {};
    const a04 = byId["A04"]?.findings || {};
    const a05 = byId["A05"]?.findings || {};
    const a10 = byId["A10"]?.findings || {};
    const a11 = byId["A11"]?.findings || {};
    const a14 = byId["A14"]?.findings || {};
    const a15 = byId["A15"]?.findings || {};
    const a16 = byId["A16"]?.findings || {};

    const reverseAddr = (a15.nominatim_reverse as { display_name?: string } | null)?.display_name;
    const forwardHits = (a15.nominatim_forward as Array<{ display_name?: string; latitude?: number; longitude?: number }> | undefined) || [];
    const resolvedAddress = reverseAddr || forwardHits[0]?.display_name || null;

    return {
      byId,
      allEvidences,
      a02,
      a03,
      a04,
      a05,
      a10,
      a11,
      a14,
      a15,
      a16,
      resolvedAddress,
    };
  }, [result]);

  const filteredAgents = useMemo(() => {
    if (!result) return [];
    if (layerFilter === "all") return result.agent_results;
    return result.agent_results.filter((a) => a.layer.startsWith(layerFilter));
  }, [result, layerFilter]);

  return (
    <div className="min-h-screen bg-[#060b16] text-slate-100">
      {/* Compact Commercial Command Header */}
      <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-[#080f1e]/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-5">
          {/* Brand */}
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-teal-500/40 bg-teal-500/15 text-teal-300">
              <Globe className="h-4 w-4" />
            </div>
            <div className="leading-tight">
              <div className="text-sm font-bold tracking-tight text-white">
                ICTC GEOINT AI <span className="text-teal-400">2027</span>
              </div>
              <div className="text-[10px] text-slate-400">
                Vietnam Forensic &amp; Geospatial Workbench
              </div>
            </div>
          </div>

          {/* Primary Navigation */}
          <nav aria-label="Điều hướng chính" className="flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-950/70 p-0.5">
            {[
              { id: "workbench", label: "Phân tích", icon: Cpu },
              { id: "geobrain", label: "Geo Brain (34)", icon: MapPin },
              { id: "solar", label: "Solar Lab", icon: Sun },
              { id: "agents", label: "20 Agents & Hồ sơ", icon: Layers },
            ].map((item) => {
              const Icon = item.icon;
              const active = tab === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setTab(item.id as ActiveTab)}
                  className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium whitespace-nowrap transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-400 ${
                    active
                      ? "bg-teal-500/20 text-teal-200 ring-1 ring-teal-500/40"
                      : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-100"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>

          {/* Adapter Health Strip + Auto-Update */}
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {health ? (
              <div
                className="flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-1 text-[11px] text-emerald-300"
                title={`API v${health.version} | OCR: ${health.ocr_engine_detected} | Ollama: ${health.ollama_status || "offline"}`}
              >
                <Activity className="h-3 w-3 shrink-0" />
                <span>
                  {health.vietnam_provinces_loaded} tỉnh · OCR:{" "}
                  <strong className="font-semibold">{health.ocr_engine_detected}</strong> · 3D:{" "}
                  <strong className="font-semibold">
                    {health.depth_engine_detected === "apple_depth_pro_2"
                      ? "DepthPro2"
                      : health.depth_engine_detected === "depth_anything_v2_onnx"
                      ? "DepthV2"
                      : "off"}
                  </strong>
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-1.5 rounded-full border border-rose-500/40 bg-rose-500/10 px-2.5 py-1 text-[11px] text-rose-300">
                <AlertTriangle className="h-3 w-3" />
                <span>Backend chưa kết nối</span>
              </div>
            )}
            <DesktopUpdateBar fallbackVersion={health?.version || "2.0.0"} />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1440px] px-4 py-4 sm:px-5">
        {backendError && (
          <div
            role="alert"
            className="mb-4 flex items-center gap-2.5 rounded-xl border border-rose-500/40 bg-rose-950/50 px-4 py-2.5 text-xs text-rose-200"
          >
            <AlertTriangle className="h-4 w-4 shrink-0 text-rose-400" />
            <span>{backendError}</span>
          </div>
        )}

        {/* TAB 1: COMPACT COMMERCIAL WORKBENCH */}
        {tab === "workbench" && (
          <div className="grid items-start gap-4 lg:grid-cols-12">
            {/* LEFT INTAKE & POLICY RAIL */}
            <form
              onSubmit={onRunAnalysis}
              className="space-y-3 rounded-xl border border-slate-800/90 bg-[#0b1222] p-4 lg:sticky lg:top-[68px] lg:col-span-4 xl:col-span-3"
            >
              <div className="flex items-center justify-between">
                <h2 className="text-xs font-bold tracking-wider text-teal-300 uppercase">
                  1. Nạp ảnh &amp; Cấu hình
                </h2>
                <span className="inline-flex items-center gap-1 text-[11px] text-emerald-400">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  Không lưu ảnh gốc
                </span>
              </div>

              {/* Compact Dropzone */}
              <label className="group flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-950/70 px-3 py-4 text-center transition hover:border-teal-500/60 hover:bg-slate-900/70 focus-within:ring-2 focus-within:ring-teal-400">
                <Upload className="mb-1.5 h-5 w-5 text-teal-400 transition group-hover:scale-105" />
                <span className="max-w-full truncate text-xs font-medium text-slate-200">
                  {file ? file.name : "Chọn hoặc thả ảnh điều tra (JPG / PNG / WebP)"}
                </span>
                <span className="mt-0.5 text-[10px] text-slate-400">
                  {file
                    ? `${(file.size / 1024).toFixed(1)} KB · Bấm để đổi ảnh`
                    : "Tối đa 25 MB · Giữ nguyên ảnh gốc để đọc EXIF"}
                </span>
                <input
                  type="file"
                  accept="image/*"
                  className="sr-only"
                  onChange={(e) => onFileSelected(e.target.files?.[0] || null)}
                />
              </label>

              {previewUrl && (
                <div className="space-y-2">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={previewUrl}
                    alt="Ảnh đầu vào"
                    className="max-h-40 w-full rounded-lg border border-slate-800 bg-slate-950 object-contain"
                  />
                  <div className="grid grid-cols-2 gap-1.5">
                    <button
                      type="button"
                      onClick={onStripExifDownload}
                      className="flex items-center justify-center gap-1 rounded-lg border border-slate-700 bg-slate-900/90 px-2 py-1.5 text-[11px] font-medium text-slate-200 transition hover:border-teal-500/50 hover:text-teal-200"
                    >
                      <EyeOff className="h-3.5 w-3.5 text-teal-400" />
                      Xóa EXIF
                    </button>
                    <button
                      type="button"
                      onClick={onAnonymizeDownload}
                      className="flex items-center justify-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-2 py-1.5 text-[11px] font-medium text-emerald-200 transition hover:bg-emerald-500/25"
                      title="Xóa toàn bộ EXIF và tự động làm mờ khuôn mặt offline bằng YuNet ONNX"
                    >
                      <ShieldCheck className="h-3.5 w-3.5 text-emerald-300" />
                      Ẩn danh + Mờ mặt
                    </button>
                  </div>
                  {privacyToast && (
                    <div className="rounded-md border border-emerald-500/40 bg-emerald-950/50 px-2.5 py-1.5 text-[11px] text-emerald-200">
                      {privacyToast}
                    </div>
                  )}
                </div>
              )}

              {/* Collapsible Manual Clues & Solar Inputs */}
              <div className="rounded-lg border border-slate-800 bg-slate-950/60">
                <button
                  type="button"
                  onClick={() => setShowAdvancedClues((v) => !v)}
                  className="flex w-full items-center justify-between px-3 py-2 text-left text-[11px] font-semibold text-slate-300 hover:text-white"
                >
                  <span className="flex items-center gap-1.5">
                    <SlidersHorizontal className="h-3.5 w-3.5 text-teal-400" />
                    Manh mối chữ &amp; Hướng nắng (tùy chọn)
                  </span>
                  {showAdvancedClues ? (
                    <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
                  ) : (
                    <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
                  )}
                </button>
                {showAdvancedClues && (
                  <div className="space-y-2 border-t border-slate-800 p-2.5">
                    <textarea
                      rows={2}
                      value={manualTextClues}
                      onChange={(e) => setManualTextClues(e.target.value)}
                      placeholder="Biển số, số ĐT bàn, tên đường, biển hiệu..."
                      className="w-full rounded-lg border border-slate-700 bg-slate-900 p-2 text-xs text-slate-100 focus:border-teal-500 focus:outline-none"
                    />
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        type="text"
                        placeholder="ISO: 2026-06-21T09:30+07"
                        value={observedTimestampIso}
                        onChange={(e) => setObservedTimestampIso(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 font-mono text-[11px] text-slate-100 focus:border-teal-500 focus:outline-none"
                      />
                      <input
                        type="number"
                        min="0"
                        max="360"
                        placeholder="Góc bóng (0-360°)"
                        value={observedShadowAzimuth}
                        onChange={(e) => setObservedShadowAzimuth(e.target.value)}
                        className="w-full rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-[11px] text-slate-100 focus:border-teal-500 focus:outline-none"
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Privacy & Adapter Controls */}
              <div className="space-y-2 rounded-lg border border-slate-800 bg-slate-950/60 p-2.5 text-[11px]">
                <label className="flex cursor-pointer items-center justify-between gap-2">
                  <span className="font-medium text-slate-200">Riêng tư nghiêm ngặt (Offline)</span>
                  <input
                    type="checkbox"
                    checked={privacyMode}
                    onChange={(e) => {
                      setPrivacyMode(e.target.checked);
                      if (e.target.checked) setEnableLiveOsint(false);
                    }}
                    className="h-3.5 w-3.5 accent-teal-500"
                  />
                </label>
                <label className="flex cursor-pointer items-center justify-between gap-2">
                  <span className={privacyMode ? "text-slate-500" : "text-slate-300"}>
                    GIS trực tuyến (ArcGIS / OSM / DEM)
                  </span>
                  <input
                    type="checkbox"
                    disabled={privacyMode}
                    checked={!privacyMode && enableLiveOsint}
                    onChange={(e) => setEnableLiveOsint(e.target.checked)}
                    className="h-3.5 w-3.5 accent-amber-500 disabled:opacity-40"
                  />
                </label>
                <label className="flex cursor-pointer items-center justify-between gap-2">
                  <span className="text-slate-300">VLM cục bộ (Ollama)</span>
                  <input
                    type="checkbox"
                    checked={enableLocalVlm}
                    onChange={(e) => setEnableLocalVlm(e.target.checked)}
                    className="h-3.5 w-3.5 accent-emerald-500"
                  />
                </label>
                {!privacyMode && (
                  <div className="border-t border-slate-800 pt-2">
                    <label className="mb-1 block text-[10px] font-medium text-teal-300">
                      Gemini 2.5 Flash Key (BYOK — không lưu đĩa)
                    </label>
                    <input
                      type="password"
                      placeholder="AIza... (tùy chọn)"
                      value={geminiApiKey}
                      onChange={(e) => setGeminiApiKey(e.target.value)}
                      className="w-full rounded-md border border-slate-700 bg-slate-900 px-2 py-1 font-mono text-[11px] text-slate-100 focus:border-teal-500 focus:outline-none"
                    />
                  </div>
                )}
                <label className="flex cursor-pointer items-start gap-2 border-t border-slate-800 pt-2 text-[10px] text-slate-400">
                  <input
                    type="checkbox"
                    checked={consentChecked}
                    onChange={(e) => setConsentChecked(e.target.checked)}
                    className="mt-0.5 h-3.5 w-3.5 shrink-0 accent-teal-500"
                  />
                  <span>
                    Xác nhận ảnh cảnh quan công cộng / có quyền xử lý; không dùng truy tìm cá nhân.
                  </span>
                </label>
              </div>

              {analysisError && (
                <div
                  role="alert"
                  className="rounded-lg border border-rose-500/40 bg-rose-950/60 p-2 text-[11px] text-rose-200"
                >
                  {analysisError}
                </div>
              )}

              <button
                type="submit"
                disabled={analyzing || !file}
                className="flex w-full items-center justify-center gap-2 rounded-lg bg-teal-500 px-3.5 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-teal-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-300 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Bot className="h-4 w-4" />
                {analyzing ? "Đang chạy 20 AI Agent..." : "Chạy Pipeline 20 AI Agent"}
              </button>
            </form>

            {/* RIGHT COMMERCIAL ANALYSIS DECK */}
            <div className="space-y-3 lg:col-span-8 xl:col-span-9">
              {!result || !derived ? (
                <div className="flex min-h-[480px] flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-[#0b1222]/60 p-8 text-center">
                  <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-teal-500/30 bg-teal-500/10 text-teal-400">
                    <Globe className="h-6 w-6" />
                  </div>
                  <h2 className="text-base font-semibold text-slate-200">
                    Trạm Phân tích GEOINT 20 AI Agent Sẵn sàng
                  </h2>
                  <p className="mt-1.5 max-w-lg text-xs leading-relaxed text-slate-400">
                    Chọn ảnh ở cột trái để thực thi kiểm toán 4 tầng: Pháp y EXIF &amp; ELA →
                    RapidOCR CLAHE &amp; Vietnam Geo Brain (34 tỉnh/thành 2025) → NOAA Solar, Địa hình,
                    GIS ArcGIS/OSM → Hợp nhất Bayesian &amp; Kiểm chứng mâu thuẫn.
                  </p>
                  <div className="mt-5 grid max-w-xl grid-cols-3 gap-2.5 text-left text-[11px]">
                    <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                      <div className="font-semibold text-teal-300">Trung thực bằng chứng</div>
                      <div className="mt-1 text-slate-400">Không gắn marker giả khi thiếu căn cứ.</div>
                    </div>
                    <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                      <div className="font-semibold text-teal-300">Offline Privacy-First</div>
                      <div className="mt-1 text-slate-400">RapidOCR chạy cục bộ, không lưu ảnh gốc.</div>
                    </div>
                    <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
                      <div className="font-semibold text-teal-300">Xuất Kiểm toán</div>
                      <div className="mt-1 text-slate-400">Báo cáo Markdown &amp; JSON chuẩn hóa.</div>
                    </div>
                  </div>
                </div>
              ) : (
                <>
                  {/* Executive Verdict Strip */}
                  <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] font-semibold text-teal-300">
                            {result.case_id}
                          </span>
                          <VerdictBadge verdict={result.verdict} />
                          <span className="text-[11px] text-slate-400">
                            {result.total_execution_ms} ms · {result.agents_executed}/20 tác tử
                          </span>
                        </div>
                        <h2 className="mt-1.5 text-base font-bold text-white">
                          {result.primary_location
                            ? `${result.primary_location.province_name} (${result.primary_location.region})`
                            : result.verdict_label_vi}
                        </h2>
                        {derived.resolvedAddress && (
                          <div className="mt-1 flex items-center gap-1.5 text-xs text-teal-300">
                            <MapPin className="h-3.5 w-3.5 shrink-0" />
                            <span className="truncate">{derived.resolvedAddress}</span>
                          </div>
                        )}
                        <div className="mt-1 font-mono text-[10px] text-slate-500">
                          SHA-256: {result.sha256.slice(0, 20)}… · dHash: {result.dhash}
                        </div>
                      </div>

                      <div className="flex flex-wrap items-center gap-2.5">
                        <div className="rounded-lg border border-slate-800 bg-slate-950/80 px-3 py-1.5 text-right">
                          <div className="text-[10px] text-slate-400">Điểm hợp nhất</div>
                          <div className="font-mono text-lg font-bold text-teal-300">
                            {(result.overall_confidence * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          <button
                            type="button"
                            onClick={onDownloadJsonReport}
                            className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-[11px] font-medium text-slate-200 transition hover:border-teal-500/50 hover:text-teal-200"
                          >
                            <FileJson className="h-3.5 w-3.5 text-teal-400" />
                            JSON
                          </button>
                          {result.candidates.length > 0 && (
                            <>
                              <button
                                type="button"
                                onClick={onDownloadGeoJson}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-[11px] font-medium text-slate-200 transition hover:border-teal-500/50 hover:text-teal-200"
                                title="Xuất GeoJSON cho QGIS / GIS"
                              >
                                <MapPin className="h-3.5 w-3.5 text-amber-400" />
                                GeoJSON
                              </button>
                              <button
                                type="button"
                                onClick={onDownloadKml}
                                className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-[11px] font-medium text-slate-200 transition hover:border-teal-500/50 hover:text-teal-200"
                                title="Xuất KML cho Google Earth Pro"
                              >
                                <Globe className="h-3.5 w-3.5 text-emerald-400" />
                                KML
                              </button>
                            </>
                          )}
                          <button
                            type="button"
                            onClick={onDownloadMarkdownReport}
                            className="inline-flex items-center gap-1 rounded-lg border border-teal-500/40 bg-teal-500/15 px-2.5 py-1.5 text-[11px] font-medium text-teal-200 transition hover:bg-teal-500/25"
                          >
                            <Download className="h-3.5 w-3.5" />
                            .MD
                          </button>
                        </div>
                      </div>
                    </div>

                    {result.contradictions.length > 0 && (
                      <div
                        role="alert"
                        className="mt-3 space-y-1 rounded-lg border border-rose-500/40 bg-rose-950/40 p-2.5 text-xs text-rose-100"
                      >
                        <div className="flex items-center gap-1.5 font-semibold text-rose-300">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          Phát hiện {result.contradictions.length} mâu thuẫn bằng chứng
                        </div>
                        {result.contradictions.map((c, idx) => (
                          <div key={idx} className="text-[11px]">
                            • <strong>[{c.severity.toUpperCase()}]</strong> ({c.agents_involved.join(", ")}):{" "}
                            {c.description_vi}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Deep-Dive Result Sub-Tabs */}
                  <div
                    role="tablist"
                    aria-label="Phân hệ kết quả phân tích"
                    className="flex flex-wrap gap-1 rounded-xl border border-slate-800/90 bg-[#0b1222] p-1"
                  >
                    {[
                      { id: "overview", label: "Tổng quan & Bản đồ", icon: MapPin },
                      {
                        id: "evidence",
                        label: `Bằng chứng & OCR (${derived.allEvidences.length})`,
                        icon: ScanText,
                      },
                      { id: "forensics", label: "Pháp y Ảnh (EXIF / ELA / 3D)", icon: Flame },
                      { id: "agents", label: "Ma trận 20 Agent", icon: Layers },
                      { id: "audit", label: "Báo cáo Kiểm toán", icon: Code2 },
                    ].map((st) => {
                      const Icon = st.icon;
                      const active = resultTab === st.id;
                      return (
                        <button
                          key={st.id}
                          role="tab"
                          aria-selected={active}
                          type="button"
                          onClick={() => setResultTab(st.id as ResultSubTab)}
                          className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-400 ${
                            active
                              ? "bg-teal-500/20 text-teal-200 ring-1 ring-teal-500/40"
                              : "text-slate-400 hover:bg-slate-800/70 hover:text-slate-100"
                          }`}
                        >
                          <Icon className="h-3.5 w-3.5" />
                          <span>{st.label}</span>
                        </button>
                      );
                    })}
                  </div>

                  {/* SUB-TAB 1: OVERVIEW & MAP */}
                  {resultTab === "overview" && (
                    <div className="grid gap-3 md:grid-cols-12">
                      <div className="relative md:col-span-7">
                        <VietnamMap points={mapPoints} heightClass="h-[340px]" />
                        {mapPoints.length === 0 && (
                          <div className="pointer-events-none absolute inset-x-4 top-14 z-[450] rounded-lg border border-slate-700 bg-slate-950/90 px-3 py-2 text-center text-xs text-slate-300 backdrop-blur">
                            Chưa có dữ liệu định vị — Không gắn marker giả trên bản đồ.
                          </div>
                        )}
                      </div>

                      <div className="flex flex-col justify-between space-y-3 rounded-xl border border-slate-800/90 bg-[#0b1222] p-4 md:col-span-5">
                        <div className="space-y-2.5">
                          <h3 className="text-[11px] font-bold tracking-wider text-teal-300 uppercase">
                            Giả thuyết Vùng / Tỉnh (Xếp hạng)
                          </h3>
                          {result.candidates.length === 0 ? (
                            <p className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs text-slate-400">
                              Chưa có bằng chứng định vị (EXIF GPS / Biển số / Mã vùng / Địa danh).
                              Hệ thống báo trung thực trạng thái thiếu dữ liệu.
                            </p>
                          ) : (
                            <div className="space-y-2">
                              {result.candidates.map((c) => (
                                <div
                                  key={c.province_code}
                                  className="rounded-lg border border-slate-800 bg-slate-950/80 p-2.5"
                                >
                                  <div className="flex items-center justify-between gap-2">
                                    <span className="text-xs font-bold text-white">
                                      #{c.rank} {c.province_name}
                                    </span>
                                    <span className="font-mono text-xs font-bold text-emerald-300">
                                      {(c.score * 100).toFixed(1)}%
                                    </span>
                                  </div>
                                  <div className="mt-0.5 text-[11px] text-slate-400">
                                    {c.region} ·{" "}
                                    <code className="text-slate-300">
                                      {c.latitude.toFixed(4)}, {c.longitude.toFixed(4)}
                                    </code>
                                  </div>
                                  <div className="mt-1 text-[11px] text-slate-300">
                                    {c.supporting_evidence[0]}
                                  </div>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>

                        {result.next_steps_vi.length > 0 && (
                          <div className="border-t border-slate-800 pt-2.5">
                            <div className="mb-1 text-[11px] font-semibold text-amber-300">
                              Khuyến nghị kiểm chứng tiếp theo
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
                  )}

                  {/* SUB-TAB 2: EVIDENCE, OCR, GIS & VLM */}
                  {resultTab === "evidence" && (
                    <div className="space-y-3">
                      {/* Evidence Ledger Table */}
                      <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4">
                        <h3 className="mb-2.5 text-xs font-bold tracking-wider text-teal-300 uppercase">
                          Bảng Bằng chứng Trích xuất ({derived.allEvidences.length})
                        </h3>
                        {derived.allEvidences.length === 0 ? (
                          <p className="text-xs text-slate-400">
                            Chưa có bằng chứng địa lý nào được trích xuất từ ảnh này.
                          </p>
                        ) : (
                          <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs">
                              <thead className="border-b border-slate-800 text-[11px] text-slate-400">
                                <tr>
                                  <th className="py-2 pr-3">Tác tử</th>
                                  <th className="py-2 pr-3">Nhóm bằng chứng</th>
                                  <th className="py-2 pr-3">Mô tả phát hiện</th>
                                  <th className="py-2 pr-3">Địa phương</th>
                                  <th className="py-2 text-right">Điểm</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-slate-800/70">
                                {derived.allEvidences.map((ev) => (
                                  <tr key={ev.evidence_id} className="text-slate-200">
                                    <td className="py-2 pr-3 font-mono font-bold text-teal-400">
                                      {ev.agent_id}
                                    </td>
                                    <td className="py-2 pr-3 font-mono text-[11px] text-slate-400">
                                      {ev.category}
                                    </td>
                                    <td className="py-2 pr-3 text-slate-200">{ev.summary_vi}</td>
                                    <td className="py-2 pr-3 text-slate-300">
                                      {ev.province_name || "—"}
                                    </td>
                                    <td className="py-2 text-right font-mono text-emerald-300">
                                      {(ev.confidence * 100).toFixed(0)}%
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        )}
                      </div>

                      <div className="grid gap-3 md:grid-cols-2">
                        {/* A05 OCR Lines */}
                        <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4">
                          <div className="mb-2 flex items-center justify-between">
                            <h3 className="text-xs font-bold tracking-wider text-teal-300 uppercase">
                              A05 — Chữ nhận diện từ ảnh (OCR)
                            </h3>
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                onClick={() => setShowOcrBoxes((v) => !v)}
                                className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 text-[10px] text-slate-300 hover:border-teal-500/50"
                              >
                                {showOcrBoxes ? "Ẩn khung BBox" : "Hiện khung BBox"}
                              </button>
                              <span className="font-mono text-[10px] text-slate-400">
                                {String(derived.a05.ocr_engine || "unavailable")}
                              </span>
                            </div>
                          </div>
                          {showOcrBoxes &&
                            previewUrl &&
                            Array.isArray(derived.a05.auto_ocr_lines) &&
                            derived.a05.auto_ocr_lines.length > 0 && (
                              <div className="relative mb-2.5 overflow-hidden rounded-lg border border-slate-800 bg-slate-950">
                                {/* eslint-disable-next-line @next/next/no-img-element */}
                                <img
                                  src={previewUrl}
                                  alt="OCR preview"
                                  className="max-h-44 w-full object-contain"
                                />
                                <div className="absolute right-2 bottom-2 rounded bg-slate-950/85 px-2 py-0.5 font-mono text-[10px] text-teal-300">
                                  {derived.a05.auto_ocr_lines.length} vùng chữ OCR
                                </div>
                              </div>
                            )}
                          {Array.isArray(derived.a05.auto_ocr_lines) &&
                          derived.a05.auto_ocr_lines.length > 0 ? (
                            <div className="flex max-h-48 flex-wrap gap-1.5 overflow-auto">
                              {(
                                derived.a05.auto_ocr_lines as Array<{
                                  text: string;
                                  confidence: number;
                                }>
                              ).map((ln, idx) => (
                                <span
                                  key={idx}
                                  className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1 text-[11px] text-slate-200"
                                >
                                  {ln.text}{" "}
                                  <span className="font-mono text-[10px] text-teal-400">
                                    {(ln.confidence * 100).toFixed(0)}%
                                  </span>
                                </span>
                              ))}
                            </div>
                          ) : (
                            <p className="text-xs text-slate-400">
                              Không trích xuất được dòng chữ tự động nào từ ảnh.
                            </p>
                          )}
                        </div>

                        {/* A15 GIS / Overpass + A16 VLM */}
                        <div className="space-y-3 rounded-xl border border-slate-800/90 bg-[#0b1222] p-4">
                          <div className="flex items-center justify-between">
                            <h3 className="text-xs font-bold tracking-wider text-teal-300 uppercase">
                              A15 GIS &amp; A16 Thị giác VLM
                            </h3>
                            {typeof derived.a15.overpass_turbo_url === "string" && (
                              <a
                                href={derived.a15.overpass_turbo_url}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 rounded border border-teal-500/40 bg-teal-500/15 px-2 py-0.5 text-[11px] font-medium text-teal-200 hover:bg-teal-500/25"
                              >
                                <ExternalLink className="h-3 w-3" />
                                Overpass Turbo
                              </a>
                            )}
                          </div>
                          {derived.resolvedAddress ? (
                            <div className="rounded-lg border border-teal-500/30 bg-teal-950/30 p-2.5 text-xs text-teal-100">
                              <strong>Địa chỉ GIS:</strong> {derived.resolvedAddress}
                            </div>
                          ) : (
                            <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 text-xs text-slate-400">
                              GIS trực tuyến chưa kết nối (Chế độ riêng tư đang bật hoặc không có truy vấn).
                            </div>
                          )}
                          {typeof derived.a16.vlm_analysis_vi === "string" && (
                            <div className="max-h-40 overflow-auto rounded-lg border border-slate-800 bg-slate-950/80 p-2.5 text-xs whitespace-pre-wrap text-slate-200">
                              <div className="mb-1 font-semibold text-emerald-300">
                                Phân tích VLM ({String(derived.a16.model || "VLM")}):
                              </div>
                              {derived.a16.vlm_analysis_vi}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* SUB-TAB 3: IMAGE FORENSICS (EXIF, ELA, 3D DEPTH, OPTICS) */}
                  {resultTab === "forensics" && (
                    <div className="space-y-3">
                      <div className="grid gap-3 md:grid-cols-3">
                        <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-3.5">
                          <div className="mb-2 text-xs font-bold tracking-wider text-slate-300 uppercase">
                            Ảnh gốc đầu vào
                          </div>
                          {previewUrl ? (
                            /* eslint-disable-next-line @next/next/no-img-element */
                            <img
                              src={previewUrl}
                              alt="Ảnh gốc"
                              className="h-52 w-full rounded-lg border border-slate-800 bg-slate-950 object-contain"
                            />
                          ) : (
                            <div className="flex h-52 items-center justify-center rounded-lg border border-slate-800 bg-slate-950 text-xs text-slate-500">
                              Không lưu ảnh gốc (SQLite)
                            </div>
                          )}
                        </div>
                        <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-3.5">
                          <div className="mb-2 flex items-center justify-between gap-1">
                            <span className="text-xs font-bold tracking-wider text-amber-300 uppercase">
                              Bản đồ nhiệt ELA (A03)
                            </span>
                            <span className="font-mono text-[10px] text-slate-400">
                              {String(derived.a03.tampering_suspicion || "—")}
                            </span>
                          </div>
                          {result.ela_heatmap_data_url ? (
                            /* eslint-disable-next-line @next/next/no-img-element */
                            <img
                              src={result.ela_heatmap_data_url}
                              alt="Bản đồ nhiệt ELA"
                              className="h-52 w-full rounded-lg border border-slate-800 bg-slate-950 object-contain"
                            />
                          ) : (
                            <div className="flex h-52 items-center justify-center rounded-lg border border-slate-800 bg-slate-950 text-xs text-slate-500">
                              Chưa có bản đồ ELA
                            </div>
                          )}
                        </div>
                        <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-3.5">
                          <div className="mb-2 flex items-center justify-between gap-1">
                            <span className="text-xs font-bold tracking-wider text-teal-300 uppercase">
                              Độ sâu 3D (A10)
                            </span>
                            <span className="font-mono text-[10px] text-slate-400">
                              Vàng=Gần · Tím=Xa
                            </span>
                          </div>
                          {result.depth_heatmap_data_url ? (
                            /* eslint-disable-next-line @next/next/no-img-element */
                            <img
                              src={result.depth_heatmap_data_url}
                              alt="Bản đồ độ sâu 3D"
                              className="h-52 w-full rounded-lg border border-slate-800 bg-slate-950 object-contain"
                            />
                          ) : (
                            <div className="flex h-52 items-center justify-center rounded-lg border border-slate-800 bg-slate-950 text-xs text-slate-500">
                              Chưa có bản đồ độ sâu 3D
                            </div>
                          )}
                        </div>
                      </div>

                      <div className="grid gap-3 md:grid-cols-2">
                        <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4 text-xs">
                          <h3 className="mb-2 font-bold tracking-wider text-teal-300 uppercase">
                            Siêu dữ liệu EXIF (A02)
                          </h3>
                          <dl className="grid grid-cols-2 gap-y-1.5 text-[11px]">
                            <dt className="text-slate-400">Trạng thái EXIF</dt>
                            <dd className="font-mono text-slate-200">
                              {derived.a02.has_exif ? `Có (${derived.a02.tag_count} thẻ)` : "Không có EXIF"}
                            </dd>
                            <dt className="text-slate-400">Thiết bị chụp</dt>
                            <dd className="text-slate-200">
                              {[derived.a02.make, derived.a02.model].filter(Boolean).join(" ") || "—"}
                            </dd>
                            <dt className="text-slate-400">Phần mềm chỉnh sửa</dt>
                            <dd className="text-slate-200">{String(derived.a02.software || "Không phát hiện")}</dd>
                            <dt className="text-slate-400">Thời gian chụp</dt>
                            <dd className="font-mono text-slate-200">
                              {String(derived.a02.timestamp_iso || "—")}
                            </dd>
                          </dl>
                        </div>

                        <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4 text-xs">
                          <h3 className="mb-2 font-bold tracking-wider text-teal-300 uppercase">
                            Quang học &amp; Môi trường (A04 / A10 / A11 / A14)
                          </h3>
                          <dl className="grid grid-cols-2 gap-y-1.5 text-[11px]">
                            <dt className="text-slate-400">Độ sáng / Nhiệt độ màu</dt>
                            <dd className="font-mono text-slate-200">
                              {String(derived.a04.mean_luminance ?? "—")} / ~
                              {String(derived.a04.approx_color_temp_k ?? "—")}K
                            </dd>
                            <dt className="text-slate-400">Tỷ lệ bầu trời / Sương mù</dt>
                            <dd className="font-mono text-slate-200">
                              {((Number(derived.a04.sky_ratio_top40) || 0) * 100).toFixed(1)}% /{" "}
                              {String(derived.a14.haze_dark_channel_index ?? "—")}
                            </dd>
                            <dt className="text-slate-400">Phủ xanh ExG / Đất đỏ</dt>
                            <dd className="font-mono text-slate-200">
                              {((Number(derived.a11.vegetation_exg_ratio) || 0) * 100).toFixed(1)}% /{" "}
                              {((Number(derived.a11.red_soil_ratio) || 0) * 100).toFixed(1)}%
                            </dd>
                            <dt className="text-slate-400">Địa hình / Độ cao DEM</dt>
                            <dd className="text-slate-200">
                              {String(derived.a10.terrain_class || "—")}
                              {derived.a10.dem_elevation_m != null
                                ? ` (${derived.a10.dem_elevation_m} m)`
                                : ""}
                            </dd>
                          </dl>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* SUB-TAB 4: 20-AGENT EXECUTION MATRIX */}
                  {resultTab === "agents" && (
                    <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4">
                      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap gap-1">
                          {[
                            { id: "all", label: "Tất cả (20)" },
                            { id: "Tầng 1", label: "Tầng 1 · Pháp y" },
                            { id: "Tầng 2", label: "Tầng 2 · OCR & Geo" },
                            { id: "Tầng 3", label: "Tầng 3 · Môi trường & GIS" },
                            { id: "Tầng 4", label: "Tầng 4 · Hợp nhất" },
                          ].map((f) => (
                            <button
                              key={f.id}
                              type="button"
                              onClick={() => setLayerFilter(f.id)}
                              className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                                layerFilter === f.id
                                  ? "bg-teal-500/20 text-teal-200 ring-1 ring-teal-500/40"
                                  : "bg-slate-900 text-slate-400 hover:text-slate-200"
                              }`}
                            >
                              {f.label}
                            </button>
                          ))}
                        </div>
                        <div className="text-[11px] text-slate-400">
                          Live: {result.agents_live} · Hybrid: {result.agents_hybrid} · Plugin:{" "}
                          {result.agents_plugin_ready}
                        </div>
                      </div>

                      <div className="space-y-1.5">
                        {filteredAgents.map((ag) => {
                          const open = expandedAgent === ag.agent_id;
                          return (
                            <div
                              key={ag.agent_id}
                              className="rounded-lg border border-slate-800 bg-slate-950/75"
                            >
                              <button
                                type="button"
                                onClick={() => setExpandedAgent(open ? null : ag.agent_id)}
                                className="flex w-full items-center justify-between gap-3 px-3 py-2 text-left hover:bg-slate-900/60"
                              >
                                <div className="min-w-0 flex-1">
                                  <div className="flex flex-wrap items-center gap-1.5">
                                    <span className="font-mono text-xs font-bold text-teal-400">
                                      {ag.agent_id}
                                    </span>
                                    <span className="text-xs font-semibold text-slate-100">
                                      {ag.name_vi}
                                    </span>
                                    <CapabilityBadge mode={ag.capability_mode} />
                                    <StatusPill status={ag.status} />
                                  </div>
                                  <p className="mt-0.5 truncate text-[11px] text-slate-400">
                                    {ag.summary_vi}
                                  </p>
                                </div>
                                <span className="shrink-0 font-mono text-[10px] text-slate-500">
                                  {ag.execution_ms} ms
                                </span>
                              </button>
                              {open && (
                                <div className="space-y-2 border-t border-slate-800 p-3 text-xs">
                                  <p className="text-slate-200">{ag.summary_vi}</p>
                                  {ag.warnings.length > 0 && (
                                    <div className="rounded bg-amber-950/40 p-2 text-[11px] text-amber-200">
                                      Cảnh báo: {ag.warnings.join(" | ")}
                                    </div>
                                  )}
                                  {ag.limitations.length > 0 && (
                                    <div className="text-[11px] text-slate-400">
                                      Giới hạn: {ag.limitations.join(" ")}
                                    </div>
                                  )}
                                  <pre className="max-h-48 overflow-auto rounded bg-slate-900 p-2 font-mono text-[11px] text-teal-200">
                                    {JSON.stringify(ag.findings, null, 2)}
                                  </pre>
                                </div>
                              )}
                            </div>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {/* SUB-TAB 5: AUDIT REPORT (MARKDOWN / JSON) */}
                  {resultTab === "audit" && (
                    <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-4">
                      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex gap-1">
                          <button
                            type="button"
                            onClick={() => setAuditFormat("markdown")}
                            className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                              auditFormat === "markdown"
                                ? "bg-teal-500/20 text-teal-200 ring-1 ring-teal-500/40"
                                : "bg-slate-900 text-slate-400"
                            }`}
                          >
                            Markdown (.MD)
                          </button>
                          <button
                            type="button"
                            onClick={() => setAuditFormat("json")}
                            className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                              auditFormat === "json"
                                ? "bg-teal-500/20 text-teal-200 ring-1 ring-teal-500/40"
                                : "bg-slate-900 text-slate-400"
                            }`}
                          >
                            Audit JSON
                          </button>
                        </div>
                        <button
                          type="button"
                          onClick={onCopyAuditText}
                          className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-slate-200 hover:border-teal-500/50"
                        >
                          {copiedAudit ? (
                            <>
                              <Check className="h-3.5 w-3.5 text-emerald-400" />
                              Đã sao chép
                            </>
                          ) : (
                            <>
                              <Copy className="h-3.5 w-3.5" />
                              Sao chép nội dung
                            </>
                          )}
                        </button>
                      </div>
                      <pre className="max-h-[420px] overflow-auto rounded-lg border border-slate-800 bg-slate-950 p-3.5 font-mono text-[11px] leading-relaxed text-slate-200">
                        {auditFormat === "markdown"
                          ? result.markdown_report
                          : JSON.stringify(
                              {
                                ...result,
                                ela_heatmap_data_url: result.ela_heatmap_data_url
                                  ? "[PNG_BASE64_OMITTED]"
                                  : null,
                              },
                              null,
                              2
                            )}
                      </pre>
                    </div>
                  )}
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
          <div className="space-y-4">
            <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-5">
              <div className="mb-3 flex items-center gap-2 text-sm font-bold text-white">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                Lịch sử Hồ sơ Điều tra (SQLite cục bộ — Không lưu ảnh gốc)
              </div>
              {cases.length === 0 ? (
                <p className="text-xs text-slate-500">Chưa có hồ sơ phân tích nào được ghi nhận.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 text-[11px] text-slate-400">
                      <tr>
                        <th className="py-2 pr-4">Mã hồ sơ</th>
                        <th className="py-2 pr-4">Tệp ảnh</th>
                        <th className="py-2 pr-4">Địa phương ứng viên</th>
                        <th className="py-2 pr-4">Phán quyết</th>
                        <th className="py-2 pr-4">Điểm</th>
                        <th className="py-2">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {cases.map((c) => (
                        <tr key={c.case_id} className="text-slate-200">
                          <td className="py-2 pr-4 font-mono text-teal-300">{c.case_id}</td>
                          <td className="py-2 pr-4">{c.filename}</td>
                          <td className="py-2 pr-4">{c.primary_province || "Chưa xác định"}</td>
                          <td className="py-2 pr-4 font-mono text-[11px]">{c.verdict}</td>
                          <td className="py-2 pr-4 font-mono">
                            {(c.overall_confidence * 100).toFixed(1)}%
                          </td>
                          <td className="py-2">
                            <button
                              type="button"
                              onClick={() => onLoadSavedCase(c.case_id)}
                              className="rounded border border-teal-500/40 bg-teal-500/15 px-2 py-1 text-[11px] font-medium text-teal-200 hover:bg-teal-500/25"
                            >
                              Mở lại
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="rounded-xl border border-slate-800/90 bg-[#0b1222] p-5">
              <h2 className="text-sm font-bold text-white">
                Danh mục Kiến trúc 20 AI Agent (Minh bạch Trạng thái)
              </h2>
              <p className="mt-1 text-xs text-slate-400">
                Phân định rõ tác tử chạy thuật toán thực tế (LIVE), tác tử lai (HYBRID) và cổng
                plugin chờ nạp mô hình/API (PLUGIN). Tuyệt đối không giả lập kết quả.
              </p>
              <div className="mt-3 grid gap-2.5 md:grid-cols-2 xl:grid-cols-3">
                {agents.map((a) => (
                  <div
                    key={a.agent_id}
                    className="rounded-lg border border-slate-800 bg-slate-950/75 p-3"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs font-bold text-teal-400">
                        {a.agent_id} · {a.name_vi}
                      </span>
                      <CapabilityBadge mode={a.capability_mode} />
                    </div>
                    <div className="mt-0.5 text-[10px] text-slate-500">{a.layer}</div>
                    <p className="mt-1.5 text-[11px] text-slate-300">{a.description_vi}</p>
                    <div className="mt-2 text-[10px] text-amber-300/80">
                      Giới hạn: {a.limitations_vi}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
