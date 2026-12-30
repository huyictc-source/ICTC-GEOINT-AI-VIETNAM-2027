export type CapabilityMode = "live" | "hybrid" | "plugin_ready";
export type AgentStatus = "completed" | "degraded" | "skipped" | "plugin_required" | "error";

export interface EvidenceItem {
  evidence_id: string;
  agent_id: string;
  category: string;
  summary_vi: string;
  province_code?: string | null;
  province_name?: string | null;
  region?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  confidence: number;
  weight: number;
  raw_value?: unknown;
  is_contradiction: boolean;
}

export interface AgentOutput {
  agent_id: string;
  code: string;
  name_vi: string;
  layer: string;
  capability_mode: CapabilityMode;
  status: AgentStatus;
  execution_ms: number;
  summary_vi: string;
  findings: Record<string, unknown>;
  evidences: EvidenceItem[];
  warnings: string[];
  limitations: string[];
}

export interface CandidateLocation {
  rank: number;
  province_code: string;
  province_name: string;
  region: string;
  latitude: number;
  longitude: number;
  score: number;
  supporting_agents: string[];
  supporting_evidence: string[];
}

export interface ContradictionItem {
  severity: "high" | "medium" | "low";
  agents_involved: string[];
  description_vi: string;
}

export interface AnalysisSummary {
  case_id: string;
  created_at: string;
  filename: string;
  sha256: string;
  dhash: string;
  verdict: string;
  verdict_label_vi: string;
  overall_confidence: number;
  privacy_mode: boolean;
  live_osint_used: boolean;
  ela_heatmap_data_url?: string | null;
  depth_heatmap_data_url?: string | null;
  primary_location?: CandidateLocation | null;
  candidates: CandidateLocation[];
  contradictions: ContradictionItem[];
  agents_executed: number;
  agents_live: number;
  agents_hybrid: number;
  agents_plugin_ready: number;
  total_execution_ms: number;
  agent_results: AgentOutput[];
  markdown_report: string;
  next_steps_vi: string[];
}

export interface AgentDescriptor {
  agent_id: string;
  code: string;
  name_vi: string;
  layer: string;
  capability_mode: CapabilityMode;
  description_vi: string;
  open_source_stack: string[];
  limitations_vi: string;
}

export interface ProvinceRecord {
  code: string;
  name: string;
  region: string;
  lat: number;
  lon: number;
  plates: string[];
  phone_codes: string[];
  postal_prefixes: string[];
  terrain: string[];
  biomes: string[];
  elevation_m: number[];
  highways: string[];
}

export interface SolarResponse {
  latitude: number;
  longitude: number;
  timestamp_iso: string;
  solar_elevation_deg: number;
  solar_azimuth_deg: number;
  expected_shadow_azimuth_deg: number;
  shadow_length_ratio: number | null;
  is_daylight: boolean;
  shadow_match_delta_deg: number | null;
  shadow_consistency: string | null;
}

export interface CaseHistoryItem {
  case_id: string;
  created_at: string;
  filename: string;
  sha256: string;
  verdict: string;
  overall_confidence: number;
  primary_province?: string | null;
  latitude?: number | null;
  longitude?: number | null;
}

export interface HealthResponse {
  status: string;
  app: string;
  version: string;
  agents_total: number;
  vietnam_provinces_loaded: number;
  ocr_engine_detected: string;
  depth_engine_detected?: string;
  ollama_status?: string;
  ollama_models?: string[];
  privacy_default: boolean;
}
