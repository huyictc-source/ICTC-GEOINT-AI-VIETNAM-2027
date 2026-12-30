"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Download, RefreshCw, RotateCcw } from "lucide-react";

interface UpdateStatusPayload {
  state: "idle" | "checking" | "available" | "up-to-date" | "downloading" | "downloaded" | "error";
  version?: string;
  currentVersion?: string;
  percent?: number;
  message?: string;
}

interface GeointDesktopBridge {
  isDesktop: boolean;
  platform: string;
  getVersion?: () => Promise<string>;
  checkForUpdates?: () => Promise<{ ok: boolean }>;
  downloadUpdate?: () => Promise<{ ok: boolean }>;
  installUpdate?: () => Promise<{ ok: boolean }>;
  onUpdateStatus?: (cb: (payload: UpdateStatusPayload) => void) => () => void;
}

declare global {
  interface Window {
    geointDesktop?: GeointDesktopBridge;
  }
}

export default function DesktopUpdateBar({ fallbackVersion = "1.4.0" }: { fallbackVersion?: string }) {
  const [isDesktop, setIsDesktop] = useState(false);
  const [version, setVersion] = useState(fallbackVersion);
  const [status, setStatus] = useState<UpdateStatusPayload>({ state: "idle" });

  useEffect(() => {
    const bridge = typeof window !== "undefined" ? window.geointDesktop : undefined;
    if (!bridge?.isDesktop) return;
    setIsDesktop(true);
    bridge.getVersion?.().then((v) => v && setVersion(v)).catch(() => {});
    const unsubscribe = bridge.onUpdateStatus?.((payload) => {
      setStatus(payload);
    });
    return () => {
      unsubscribe?.();
    };
  }, []);

  if (!isDesktop) {
    return (
      <a
        href="https://github.com/huyictc-source/ICTC-GEOINT-AI-VIETNAM-2027/releases"
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-900/80 px-3 py-1 text-xs text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-200"
      >
        <RefreshCw className="h-3.5 w-3.5" />
        <span>v{version} · Releases</span>
      </a>
    );
  }

  if (status.state === "available") {
    return (
      <button
        type="button"
        onClick={() => window.geointDesktop?.downloadUpdate?.()}
        className="inline-flex items-center gap-1.5 rounded-full border border-cyan-400/60 bg-cyan-500/20 px-3 py-1 text-xs font-medium text-cyan-200 transition hover:bg-cyan-500/30"
        title={status.message}
      >
        <Download className="h-3.5 w-3.5" />
        <span>Có bản mới v{status.version} · Tải cập nhật</span>
      </button>
    );
  }

  if (status.state === "downloading") {
    return (
      <div className="inline-flex items-center gap-2 rounded-full border border-amber-500/40 bg-amber-500/15 px-3 py-1 text-xs text-amber-200">
        <RefreshCw className="h-3.5 w-3.5 animate-spin" />
        <span>Đang tải cập nhật ({status.percent ?? 0}%)...</span>
      </div>
    );
  }

  if (status.state === "downloaded") {
    return (
      <button
        type="button"
        onClick={() => window.geointDesktop?.installUpdate?.()}
        className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/60 bg-emerald-500/25 px-3 py-1 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-500/35"
        title={status.message}
      >
        <RotateCcw className="h-3.5 w-3.5" />
        <span>Khởi động lại để cài v{status.version}</span>
      </button>
    );
  }

  return (
    <button
      type="button"
      disabled={status.state === "checking"}
      onClick={() => window.geointDesktop?.checkForUpdates?.()}
      className="inline-flex items-center gap-1.5 rounded-full border border-slate-700 bg-slate-900/80 px-3 py-1 text-xs text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-200 disabled:opacity-60"
      title={status.message || "Kiểm tra bản cập nhật mới từ GitHub Releases"}
    >
      {status.state === "checking" ? (
        <RefreshCw className="h-3.5 w-3.5 animate-spin text-cyan-300" />
      ) : status.state === "up-to-date" ? (
        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
      ) : (
        <RefreshCw className="h-3.5 w-3.5" />
      )}
      <span>
        v{version} ·{" "}
        {status.state === "checking"
          ? "Đang kiểm tra..."
          : status.state === "up-to-date"
          ? "Mới nhất"
          : "Cập nhật"}
      </span>
    </button>
  );
}
