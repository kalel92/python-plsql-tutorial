'use strict';

const { BrowserWindow, nativeImage } = require('electron');
const path = require('path');

const WINDOW_OPTIONS = {
  width:  1280,
  height: 820,
  minWidth:  900,
  minHeight: 600,
  show: false,               // shown only after 'ready-to-show' to avoid white flash

  // ── Frameless with native OS window controls ──────────────────────────
  titleBarStyle: 'hidden',
  titleBarOverlay: {
    color:       '#07090f',   // matches --clr-bg
    symbolColor: '#a0aec0',   // subtle grey controls
    height: 38,
  },

  webPreferences: {
    preload:          path.join(__dirname, 'preload.js'),
    contextIsolation: true,   // renderer cannot access Node APIs directly
    nodeIntegration:  false,  // explicit deny
    sandbox:          true,   // maximum renderer isolation
    webSecurity:      true,
  },
};

/**
 * Creates and returns the main BrowserWindow.
 * Injects drag-region CSS after the page loads so the header acts as a
 * native title bar drag handle — without touching the web-ui source files.
 */
function createWindow() {
  const win = new BrowserWindow(WINDOW_OPTIONS);

  // Show only after first paint (eliminates white flash on startup)
  win.once('ready-to-show', () => win.show());

  // Inject header drag region + top padding for the 38px titlebar overlay
  win.webContents.on('did-finish-load', () => {
    win.webContents.insertCSS(`
      /* Push content below the native title-bar overlay */
      .app { padding-top: calc(38px + var(--sp-6)) !important; }

      /* Make the header region draggable (native OS move behaviour) */
      .header { -webkit-app-region: drag; }

      /* Interactive elements inside the header must opt out of drag */
      .header button,
      .header a,
      .header-meta { -webkit-app-region: no-drag; }
    `);
  });

  return win;
}

module.exports = { createWindow };
