const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("geointDesktop", {
  isDesktop: true,
  platform: process.platform,
  getVersion: () => ipcRenderer.invoke("geoint:get-version"),
  checkForUpdates: () => ipcRenderer.invoke("geoint:check-updates"),
  downloadUpdate: () => ipcRenderer.invoke("geoint:download-update"),
  installUpdate: () => ipcRenderer.invoke("geoint:install-update"),
  onUpdateStatus: (callback) => {
    const listener = (_event, payload) => callback(payload);
    ipcRenderer.on("geoint:update-status", listener);
    return () => ipcRenderer.removeListener("geoint:update-status", listener);
  },
});
