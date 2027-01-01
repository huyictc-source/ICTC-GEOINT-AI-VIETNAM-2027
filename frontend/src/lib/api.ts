import type {
  AgentDescriptor,
  AnalysisSummary,
  CaseHistoryItem,
  HealthResponse,
  ProvinceRecord,
  SolarResponse,
} from "@/types/geoint";

function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_BASE_URL) {
    return process.env.NEXT_PUBLIC_API_BASE_URL;
  }
  if (typeof window !== "undefined") {
    const { protocol, hostname, port, origin } = window.location;
    if (
      (protocol === "http:" || protocol === "https:") &&
      (hostname === "127.0.0.1" || hostname === "localhost") &&
      port !== "3000"
    ) {
      return `${origin}/api/v1`;
    }
  }
  return "http://127.0.0.1:8000/api/v1";
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Lỗi máy chủ (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) detail = String(data.detail);
    } catch {
      // ignore JSON parse failure
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${getApiBase()}/health`, { cache: "no-store" });
  return handleResponse<HealthResponse>(res);
}

export async function fetchAgents(): Promise<AgentDescriptor[]> {
  const res = await fetch(`${getApiBase()}/agents`, { cache: "no-store" });
  return handleResponse<AgentDescriptor[]>(res);
}

export async function fetchProvinces(
  q = "",
  region = ""
): Promise<{ count: number; provinces: ProvinceRecord[] }> {
  const params = new URLSearchParams();
  if (q) params.set("q", q);
  if (region) params.set("region", region);
  const res = await fetch(`${getApiBase()}/geo-brain/provinces?${params.toString()}`, {
    cache: "no-store",
  });
  return handleResponse<{ count: number; provinces: ProvinceRecord[] }>(res);
}

export async function fetchCases(limit = 15): Promise<CaseHistoryItem[]> {
  const res = await fetch(`${getApiBase()}/cases?limit=${limit}`, { cache: "no-store" });
  return handleResponse<CaseHistoryItem[]>(res);
}

export async function fetchCaseDetail(caseId: string): Promise<AnalysisSummary> {
  const res = await fetch(`${getApiBase()}/cases/${encodeURIComponent(caseId)}`, {
    cache: "no-store",
  });
  return handleResponse<AnalysisSummary>(res);
}

export async function calculateSolar(payload: {
  latitude: number;
  longitude: number;
  timestamp_iso: string;
  observed_shadow_azimuth?: number | null;
}): Promise<SolarResponse> {
  const res = await fetch(`${getApiBase()}/tools/solar`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return handleResponse<SolarResponse>(res);
}

export async function analyzeImage(params: {
  file: File;
  manualTextClues: string;
  observedTimestampIso: string;
  observedShadowAzimuth: string;
  privacyMode: boolean;
  enableLiveOsint: boolean;
  enableLocalVlm: boolean;
  geminiApiKey?: string;
}): Promise<AnalysisSummary> {
  const form = new FormData();
  form.append("file", params.file);
  form.append("manual_text_clues", params.manualTextClues);
  if (params.observedTimestampIso.trim()) {
    form.append("observed_timestamp_iso", params.observedTimestampIso.trim());
  }
  if (params.observedShadowAzimuth.trim()) {
    form.append("observed_shadow_azimuth", params.observedShadowAzimuth.trim());
  }
  form.append("privacy_mode", String(params.privacyMode));
  form.append("enable_live_osint", String(params.enableLiveOsint));
  form.append("enable_local_vlm", String(params.enableLocalVlm));
  if (!params.privacyMode && params.geminiApiKey?.trim()) {
    form.append("gemini_api_key", params.geminiApiKey.trim());
  }

  const res = await fetch(`${getApiBase()}/analyze`, {
    method: "POST",
    body: form,
  });
  return handleResponse<AnalysisSummary>(res);
}

export async function downloadStrippedExif(file: File): Promise<Blob> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${getApiBase()}/tools/strip-exif`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    throw new Error(`Không thể xóa EXIF (mã ${res.status})`);
  }
  return await res.blob();
}

export async function downloadAnonymizedImage(
  file: File
): Promise<{ blob: Blob; facesBlurred: number }> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${getApiBase()}/tools/anonymize-image`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    throw new Error(`Không thể ẩn danh ảnh (mã ${res.status})`);
  }
  const facesBlurred = Number(res.headers.get("X-Faces-Blurred") || "0");
  return { blob: await res.blob(), facesBlurred };
}
