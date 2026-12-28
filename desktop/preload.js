const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("geointDesktop", {
  isDesktop: true,
  platform: process.platform,
  getVersion: () => ipcRenderer.invoke("geoint:get-version"),
  checkForUpdates: () => ipcRenderer.invoke("geoint:check-updates"),
});
