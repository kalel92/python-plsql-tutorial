'use strict';

const { contextBridge, ipcRenderer } = require('electron');

// ── State tracked inside the preload (not exposed to renderer) ────────────
let _lastKnownDeadlockCount = 0;

/**
 * Safe bridge between the Renderer (untrusted) and the Main Process.
 * Only the explicitly listed functions are accessible via window.electronAPI.
 * The renderer never gets a direct reference to ipcRenderer.
 */
contextBridge.exposeInMainWorld('electronAPI', {

  /** Called by the renderer after every poll cycle with the latest count. */
  reportDeadlocks(count) {
    const n = Number(count) || 0;

    // Only notify the main process when NEW deadlocks appear (rising edge)
    if (n > 0 && n > _lastKnownDeadlockCount) {
      ipcRenderer.send('deadlocks-detected', { count: n, previous: _lastKnownDeadlockCount });
    }

    // Also send every update so the main process can keep tray tooltip in sync
    ipcRenderer.send('deadlocks-update', { count: n });

    _lastKnownDeadlockCount = n;
  },

  /** Lets the renderer know it is running inside Electron. */
  isElectron: true,

  /** Window management — invoked by custom close/minimize buttons if added. */
  minimize() { ipcRenderer.send('window-minimize'); },
  maximize() { ipcRenderer.send('window-maximize'); },
  close()    { ipcRenderer.send('window-close');    },
});
