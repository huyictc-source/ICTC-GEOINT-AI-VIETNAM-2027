const { app, BrowserWindow, Menu, dialog, ipcMain, session, shell } = require("electron");
const { autoUpdater } = require("electron-updater");
const { spawn } = require("child_process");
const http = require("http");
const net = require("net");
const path = require("path");
const fs = require("fs");

let mainWindow = null;
let splashWindow = null;
let backendProcess = null;
let backendPort = 8000;
let backendLogs = [];
let manualUpdateCheck = false;
let isDownloadingUpdate = false;

const GITHUB_REPO_URL = "https://github.com/huyictc-source/ICTC-GEOINT-AI-VIETNAM-2027";

const gotSingleInstanceLock = app.requestSingleInstanceLock();
if (!gotSingleInstanceLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}

function getFreePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const { port } = server.address();
      server.close(() => resolve(port));
    });
  });
}

function appendLog(chunk) {
  const text = chunk.toString("utf8").trim();
  if (!text) return;
  backendLogs.push(text);
  if (backendLogs.length > 80) {
    backendLogs = backendLogs.slice(-80);
  }
}

function resolveRuntimePaths() {
  const userDataDir = app.getPath("userData");
  if (app.isPackaged) {
    return {
      command: path.join(process.resourcesPath, "backend", "geoint-backend.exe"),
      argsPrefix: [],
      staticDir: path.join(process.resourcesPath, "frontend"),
      dataDir: userDataDir,
      cwd: path.join(process.resourcesPath, "backend"),
    };
  }
  const repoRoot = path.resolve(__dirname, "..");
  return {
    command: path.join(repoRoot, "backend", ".venv", "Scripts", "python.exe"),
    argsPrefix: [path.join(repoRoot, "backend", "desktop_entry.py")],
    staticDir: path.join(repoRoot, "frontend", "out"),
    dataDir: userDataDir,
    cwd: path.join(repoRoot, "backend"),
  };
}

function startBackend(port) {
  const paths = resolveRuntimePaths();
  if (!fs.existsSync(paths.command)) {
    throw new Error(`Không tìm thấy tệp thực thi Backend: ${paths.command}`);
  }

  const args = [
    ...paths.argsPrefix,
    "--host",
    "127.0.0.1",
    "--port",
    String(port),
    "--data-dir",
    paths.dataDir,
    "--static-dir",
    paths.staticDir,
  ];

  backendProcess = spawn(paths.command, args, {
    cwd: paths.cwd,
    windowsHide: true,
    stdio: ["ignore", "pipe", "pipe"],
  });

  backendProcess.stdout.on("data", appendLog);
  backendProcess.stderr.on("data", appendLog);
  backendProcess.on("exit", (code) => {
    appendLog(`Backend exited with code ${code}`);
    backendProcess = null;
  });
}

function stopBackend() {
  if (!backendProcess || backendProcess.killed) return;
  const pid = backendProcess.pid;
  try {
    if (process.platform === "win32" && pid) {
      spawn("taskkill", ["/pid", String(pid), "/T", "/F"], { windowsHide: true });
    } else {
      backendProcess.kill("SIGTERM");
    }
  } catch {
    // ignore cleanup error
  }
  backendProcess = null;
}

function waitForBackendReady(port, timeoutMs = 35000) {
  const start = Date.now();
  return new Promise((resolve, reject) => {
    const poll = () => {
      if (!backendProcess) {
        return reject(new Error("Tiến trình Backend đã dừng bất ngờ trước khi sẵn sàng."));
      }
      if (Date.now() - start > timeoutMs) {
        return reject(new Error("Hết thời gian chờ khởi động máy chủ Backend nội bộ (35s)."));
      }
      const req = http.get(`http://127.0.0.1:${port}/api/v1/health`, (res) => {
        if (res.statusCode === 200) {
          res.resume();
          resolve();
        } else {
          res.resume();
          setTimeout(poll, 350);
        }
      });
      req.on("error", () => setTimeout(poll, 350));
      req.setTimeout(1500, () => {
        req.destroy();
        setTimeout(poll, 350);
      });
    };
    poll();
  });
}

function emitUpdateStatus(payload) {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("geoint:update-status", {
      currentVersion: app.getVersion(),
      ...payload,
    });
  }
}

function setupAutoUpdater() {
  autoUpdater.autoDownload = false;
  autoUpdater.autoInstallOnAppQuit = true;

  autoUpdater.on("checking-for-update", () => {
    emitUpdateStatus({ state: "checking", message: "Đang kiểm tra bản cập nhật trên GitHub..." });
  });

  autoUpdater.on("update-available", async (info) => {
    emitUpdateStatus({
      state: "available",
      version: info.version,
      message: `Đã có phiên bản mới v${info.version} (hiện tại v${app.getVersion()}).`,
    });
    if (!mainWindow || mainWindow.isDestroyed()) return;
    if (manualUpdateCheck) {
      const { response } = await dialog.showMessageBox(mainWindow, {
        type: "info",
        buttons: ["Tải về & Cập nhật ngay", "Để sau"],
        defaultId: 0,
        cancelId: 1,
        title: "Có phiên bản mới",
        message: `Đã có phiên bản mới v${info.version} (hiện tại: v${app.getVersion()})`,
        detail:
          "Bạn có muốn tải về bản cập nhật từ GitHub Releases ngay bây giờ không?\n" +
          "Ứng dụng vẫn hoạt động bình thường trong khi tải nền.",
      });
      if (response === 0 && !isDownloadingUpdate) {
        startUpdateDownload(info.version);
      }
    }
    manualUpdateCheck = false;
  });

  autoUpdater.on("update-not-available", () => {
    emitUpdateStatus({
      state: "up-to-date",
      message: `Bạn đang dùng phiên bản mới nhất (v${app.getVersion()}).`,
    });
    if (manualUpdateCheck && mainWindow && !mainWindow.isDestroyed()) {
      dialog.showMessageBox(mainWindow, {
        type: "info",
        title: "Kiểm tra cập nhật",
        message: "Bạn đang sử dụng phiên bản mới nhất!",
        detail: `Phiên bản hiện tại: v${app.getVersion()}`,
      });
    }
    manualUpdateCheck = false;
  });

  autoUpdater.on("download-progress", (progress) => {
    const pct = Math.max(0, Math.min(100, Math.round(progress.percent || 0)));
    emitUpdateStatus({
      state: "downloading",
      percent: pct,
      message: `Đang tải bản cập nhật (${pct}%)...`,
    });
    if (!mainWindow || mainWindow.isDestroyed()) return;
    mainWindow.setProgressBar(pct / 100);
    mainWindow.setTitle(`ICTC GEOINT AI VIETNAM 2027 — Đang tải cập nhật (${pct}%)...`);
  });

  autoUpdater.on("update-downloaded", async (info) => {
    isDownloadingUpdate = false;
    emitUpdateStatus({
      state: "downloaded",
      version: info.version,
      percent: 100,
      message: `Đã tải xong v${info.version}. Sẵn sàng khởi động lại để cài đặt.`,
    });
    if (!mainWindow || mainWindow.isDestroyed()) return;
    mainWindow.setProgressBar(-1);
    mainWindow.setTitle("ICTC GEOINT AI VIETNAM PROFESSIONAL 2027");

    const { response } = await dialog.showMessageBox(mainWindow, {
      type: "info",
      buttons: ["Khởi động lại & Cài đặt ngay", "Cài khi thoát ứng dụng"],
      defaultId: 0,
      cancelId: 1,
      title: "Bản cập nhật đã sẵn sàng",
      message: `Đã tải xong phiên bản v${info.version}`,
      detail: "Khởi động lại ứng dụng ngay bây giờ để hoàn tất cài đặt bản cập nhật?",
    });
    if (response === 0) {
      stopBackend();
      autoUpdater.quitAndInstall(false, true);
    }
  });

  autoUpdater.on("error", (err) => {
    isDownloadingUpdate = false;
    emitUpdateStatus({
      state: "error",
      message: `Không kiểm tra được cập nhật: ${err.message || err}`,
    });
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.setProgressBar(-1);
      mainWindow.setTitle("ICTC GEOINT AI VIETNAM PROFESSIONAL 2027");
      if (manualUpdateCheck) {
        dialog.showMessageBox(mainWindow, {
          type: "warning",
          title: "Không thể kiểm tra cập nhật",
          message: "Không kết nối được tới máy chủ phát hành GitHub.",
          detail: `${err.message || err}\n\nBạn có thể kiểm tra thủ công tại:\n${GITHUB_REPO_URL}/releases`,
        });
      }
    }
    manualUpdateCheck = false;
  });
}

function startUpdateDownload(versionLabel = "") {
  if (isDownloadingUpdate) return;
  isDownloadingUpdate = true;
  emitUpdateStatus({
    state: "downloading",
    percent: 0,
    version: versionLabel,
    message: `Đang bắt đầu tải cập nhật${versionLabel ? ` v${versionLabel}` : ""}...`,
  });
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.setTitle(
      `ICTC GEOINT AI VIETNAM 2027 — Đang tải cập nhật${versionLabel ? ` v${versionLabel}` : ""}...`
    );
  }
  autoUpdater.downloadUpdate().catch((err) => {
    isDownloadingUpdate = false;
    emitUpdateStatus({
      state: "error",
      message: `Lỗi tải bản cập nhật: ${err.message || err}`,
    });
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.setProgressBar(-1);
      mainWindow.setTitle("ICTC GEOINT AI VIETNAM PROFESSIONAL 2027");
    }
  });
}

function checkForUpdates(isManual = false) {
  if (!app.isPackaged) {
    if (isManual && mainWindow && !mainWindow.isDestroyed()) {
      dialog.showMessageBox(mainWindow, {
        type: "info",
        title: "Chế độ phát triển",
        message: "Tính năng tự động cập nhật chỉ hoạt động trên bản cài đặt Windows (.exe).",
        detail: `Phiên bản hiện tại: v${app.getVersion()}`,
      });
    }
    return;
  }
  manualUpdateCheck = isManual;
  autoUpdater.checkForUpdates().catch(() => {
    // Handled by autoUpdater 'error' listener
  });
}

function createSplashWindow() {
  splashWindow = new BrowserWindow({
    width: 460,
    height: 290,
    frame: false,
    resizable: false,
    center: true,
    backgroundColor: "#020617",
    show: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  splashWindow.loadFile(path.join(__dirname, "splash.html"));
}

function buildAppMenu() {
  const template = [
    {
      label: "Ứng dụng",
      submenu: [
        {
          label: "Tải lại giao diện",
          accelerator: "CmdOrCtrl+R",
          click: () => mainWindow && mainWindow.reload(),
        },
        {
          label: "Mở thư mục dữ liệu hồ sơ",
          click: () => shell.openPath(app.getPath("userData")),
        },
        { type: "separator" },
        {
          label: "Thoát",
          accelerator: "Alt+F4",
          click: () => app.quit(),
        },
      ],
    },
    {
      label: "Hiển thị",
      submenu: [
        { role: "resetZoom", label: "Tỷ lệ mặc định" },
        { role: "zoomIn", label: "Phóng to" },
        { role: "zoomOut", label: "Thu nhỏ" },
        { type: "separator" },
        { role: "togglefullscreen", label: "Toàn màn hình" },
        {
          label: "Công cụ nhà phát triển (DevTools)",
          accelerator: "Ctrl+Shift+I",
          click: () => mainWindow && mainWindow.webContents.toggleDevTools(),
        },
      ],
    },
    {
      label: "Trợ giúp",
      submenu: [
        {
          label: "Kiểm tra cập nhật...",
          click: () => checkForUpdates(true),
        },
        {
          label: "Mở trang phát hành GitHub",
          click: () => shell.openExternal(`${GITHUB_REPO_URL}/releases`),
        },
        { type: "separator" },
        {
          label: "Giới thiệu ICTC GEOINT AI Vietnam 2027",
          click: () => {
            dialog.showMessageBox(mainWindow, {
              type: "info",
              title: "ICTC GEOINT AI VIETNAM PROFESSIONAL 2027",
              message: "ICTC GEOINT AI VIETNAM PROFESSIONAL 2027",
              detail:
                `Phiên bản: v${app.getVersion()}\n` +
                "Kiến trúc: 20 AI Agents • Vietnam Geo Brain (63 tỉnh/thành) • EXIF/ELA • NOAA Solar • OSM GIS\n" +
                "Chế độ riêng tư mặc định: Không lưu ảnh gốc, không gửi dữ liệu ra ngoài khi chưa opt-in.\n" +
                `Kho mã nguồn: ${GITHUB_REPO_URL}\n` +
                `Cổng nội bộ hiện tại: http://127.0.0.1:${backendPort}`,
            });
          },
        },
      ],
    },
  ];
  Menu.setApplicationMenu(Menu.buildFromTemplate(template));
}

function createMainWindow(port) {
  const appUrl = `http://127.0.0.1:${port}`;
  const iconPath = path.join(__dirname, "assets", "icon.ico");

  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1024,
    minHeight: 700,
    title: "ICTC GEOINT AI VIETNAM PROFESSIONAL 2027",
    backgroundColor: "#020617",
    icon: fs.existsSync(iconPath) ? iconPath : undefined,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("http://") || url.startsWith("https://")) {
      shell.openExternal(url);
    }
    return { action: "deny" };
  });

  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (!url.startsWith(appUrl)) {
      event.preventDefault();
      if (url.startsWith("http://") || url.startsWith("https://")) {
        shell.openExternal(url);
      }
    }
  });

  mainWindow.once("ready-to-show", () => {
    if (splashWindow && !splashWindow.isDestroyed()) {
      splashWindow.close();
      splashWindow = null;
    }
    mainWindow.show();

    // Non-intrusive background update check 5s after launch
    if (app.isPackaged) {
      setTimeout(() => checkForUpdates(false), 5000);
    }
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  mainWindow.loadURL(appUrl);
}

ipcMain.handle("geoint:check-updates", () => {
  checkForUpdates(true);
  return { ok: true };
});

ipcMain.handle("geoint:download-update", () => {
  startUpdateDownload();
  return { ok: true };
});

ipcMain.handle("geoint:install-update", () => {
  stopBackend();
  autoUpdater.quitAndInstall(false, true);
  return { ok: true };
});

ipcMain.handle("geoint:get-version", () => app.getVersion());

app.whenReady().then(async () => {
  // Send a compliant User-Agent to OpenStreetMap tile servers so OSM never returns 403 in Electron
  session.defaultSession.webRequest.onBeforeSendHeaders(
    {
      urls: [
        "https://*.tile.openstreetmap.org/*",
        "https://tile.openstreetmap.org/*",
      ],
    },
    (details, callback) => {
      details.requestHeaders["User-Agent"] =
        "ICTC-GEOINT-AI-Vietnam-2027/1.0 (+https://openstreetmap.org/copyright)";
      details.requestHeaders["Referer"] = "https://www.openstreetmap.org/";
      callback({ requestHeaders: details.requestHeaders });
    }
  );

  setupAutoUpdater();
  buildAppMenu();
  createSplashWindow();

  try {
    backendPort = await getFreePort();
    startBackend(backendPort);
    await waitForBackendReady(backendPort);
    createMainWindow(backendPort);
  } catch (err) {
    if (splashWindow && !splashWindow.isDestroyed()) {
      splashWindow.close();
    }
    const logTail = backendLogs.slice(-15).join("\n");
    dialog.showErrorBox(
      "Không thể khởi động ICTC GEOINT AI Vietnam 2027",
      `${err.message}\n\nNhật ký Backend:\n${logTail || "(không có nhật ký)"}`
    );
    stopBackend();
    app.quit();
  }
});

app.on("before-quit", () => {
  stopBackend();
});

app.on("window-all-closed", () => {
  stopBackend();
  app.quit();
});
