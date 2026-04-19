'use strict';

/**
 * ─────────────────────────────────────────────────────────────────────────────
 *  MAIN PROCESS  —  Oracle Monitor Desktop
 *
 *  Responsibilities:
 *    1. Register a custom 'app://' protocol that serves web-ui/dist static files
 *       AND proxies all /api/* requests to the local FastAPI server (no CORS issues).
 *    2. Create the BrowserWindow via windowManager (frameless, dark title-bar overlay).
 *    3. Build a system-tray icon with a context menu.
 *    4. Handle IPC from the renderer/preload to fire OS native notifications
 *       when new deadlocks are detected.
 *    5. Wire up window-control IPC (minimize / maximize / close).
 * ─────────────────────────────────────────────────────────────────────────────
 */

const {
  app,
  ipcMain,
  Notification,
  Tray,
  Menu,
  nativeImage,
  protocol,
  net,
  shell,
} = require('electron');
const path = require('path');
const { pathToFileURL } = require('url');
const { createWindow } = require('./windowManager');

// ── Constants ──────────────────────────────────────────────────────────────

const IS_DEV        = process.env.NODE_ENV === 'development';
const FASTAPI_BASE  = 'http://localhost:8000';
const APP_PROTOCOL  = 'app';
const APP_HOST      = 'oracle-monitor';

/**
 * Resolve the web-ui dist folder depending on whether the app is packaged.
 *   Dev  → sibling folder  ../../web-ui/dist  (relative to /desktop-app/src)
 *   Prod → inside the ASAR extraResources     process.resourcesPath/web-ui-dist
 */
const WEB_UI_DIST = app.isPackaged
  ? path.join(process.resourcesPath, 'web-ui-dist')
  : path.join(__dirname, '..', '..', 'web-ui', 'dist');

// ── Privileged scheme registration (MUST be called before app.whenReady) ──

protocol.registerSchemesAsPrivileged([
  {
    scheme: APP_PROTOCOL,
    privileges: {
      standard:        true,   // treat like https:// for security model
      secure:          true,
      supportFetchAPI: true,   // window.fetch works inside the renderer
      corsEnabled:     true,
    },
  },
]);

// ── Single-instance lock ───────────────────────────────────────────────────

const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
  process.exit(0);
}

// ── Module-level references ────────────────────────────────────────────────

let mainWindow = null;
let tray       = null;

// ─────────────────────────────────────────────────────────────────────────────
//  Protocol handler
//  Routes:
//    app://oracle-monitor/api/*   → proxy → http://localhost:8000/api/*
//    app://oracle-monitor/*       → serve  → web-ui/dist/*
// ─────────────────────────────────────────────────────────────────────────────

function registerProtocol() {
  protocol.handle(APP_PROTOCOL, async (request) => {
    const url      = new URL(request.url);
    const pathname = url.pathname; // e.g.  /api/v1/health  or  /assets/main.js

    // ── API Proxy ──────────────────────────────────────────────────────────
    if (pathname.startsWith('/api')) {
      try {
        // net.fetch runs in the privileged main-process network stack —
        // no CORS restrictions, no browser security model applies here.
        const upstream = await net.fetch(`${FASTAPI_BASE}${pathname}${url.search}`);
        return upstream;
      } catch {
        return new Response(
          JSON.stringify({ status: 'error', detail: 'FastAPI server is not running on port 8000.' }),
          { status: 503, headers: { 'Content-Type': 'application/json' } }
        );
      }
    }

    // ── Static file serving ────────────────────────────────────────────────
    let filePath = pathname === '/' ? '/index.html' : pathname;
    // SPA fallback: paths without a file extension are React/Vite routes
    if (!path.extname(filePath)) filePath = '/index.html';

    const absolute   = path.join(WEB_UI_DIST, filePath);
    const fileUrl    = pathToFileURL(absolute).toString();

    try {
      return await net.fetch(fileUrl);
    } catch {
      // Asset not found — serve index.html so the SPA can handle the route
      const indexUrl = pathToFileURL(path.join(WEB_UI_DIST, 'index.html')).toString();
      return net.fetch(indexUrl);
    }
  });
}

// ─────────────────────────────────────────────────────────────────────────────
//  System Tray
// ─────────────────────────────────────────────────────────────────────────────

function buildTrayIcon() {
  // A simple 16×16 dark-cyan circle rendered as an inline base64 PNG.
  // Replace assets/icon.png with a proper icon for production branding.
  const iconPath = path.join(__dirname, '..', 'assets', 'icon.png');
  let icon;
  try {
    icon = nativeImage.createFromPath(iconPath);
    if (icon.isEmpty()) throw new Error('empty');
  } catch {
    // Fallback: 16×16 solid cyan pixel created programmatically
    icon = nativeImage.createFromDataURL(
      'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/' +
      '9hAAAABmJLR0QA/wD/AP+gvaeTAAAARUlEQVQ4jWNgGAVkAkYGBob/DAwM/6mg' +
      'nhFPAxMDA8N/KqhnxNPAxMDA8J8K6hnxNDAxMDD8p4J6RjwNTAwMDP+poB4AADZ' +
      'iBiUZnFDRAAAAAElFTkSuQmCC'
    );
  }

  tray = new Tray(icon.resize({ width: 16, height: 16 }));
  tray.setToolTip('Oracle Monitor — No deadlocks detected');

  const menu = Menu.buildFromTemplate([
    { label: 'Show Dashboard', click: () => { mainWindow?.show(); mainWindow?.focus(); } },
    { type: 'separator' },
    {
      label: 'Open FastAPI Docs',
      click: () => shell.openExternal(`${FASTAPI_BASE}/docs`),
    },
    { type: 'separator' },
    { label: 'Quit', role: 'quit' },
  ]);

  tray.setContextMenu(menu);
  tray.on('double-click', () => { mainWindow?.show(); mainWindow?.focus(); });
}

// ─────────────────────────────────────────────────────────────────────────────
//  IPC handlers
// ─────────────────────────────────────────────────────────────────────────────

function registerIpcHandlers() {
  // ── Native OS notification on new deadlocks ──────────────────────────────
  ipcMain.on('deadlocks-detected', (_event, { count, previous }) => {
    if (!Notification.isSupported()) return;

    const n = new Notification({
      title: '⚠ Oracle Monitor — Deadlock Alert',
      body: `${count} blocking session${count > 1 ? 's' : ''} detected` +
            (previous > 0 ? ` (was ${previous})` : '') + '.',
      urgency: 'critical',   // Linux
      timeoutType: 'default',
    });

    n.on('click', () => { mainWindow?.show(); mainWindow?.focus(); });
    n.show();
  });

  // ── Keep tray tooltip in sync with latest deadlock count ────────────────
  ipcMain.on('deadlocks-update', (_event, { count }) => {
    if (!tray) return;
    tray.setToolTip(
      count > 0
        ? `Oracle Monitor — ⚠ ${count} active deadlock${count > 1 ? 's' : ''}!`
        : 'Oracle Monitor — No deadlocks detected'
    );
  });

  // ── Window controls (for potential custom buttons in the renderer) ────────
  ipcMain.on('window-minimize', () => mainWindow?.minimize());
  ipcMain.on('window-maximize', () => {
    mainWindow?.isMaximized() ? mainWindow.unmaximize() : mainWindow?.maximize();
  });
  ipcMain.on('window-close', () => mainWindow?.close());
}

// ─────────────────────────────────────────────────────────────────────────────
//  App lifecycle
// ─────────────────────────────────────────────────────────────────────────────

app.whenReady().then(() => {
  registerProtocol();
  registerIpcHandlers();
  buildTrayIcon();

  mainWindow = createWindow();
  mainWindow.loadURL(`${APP_PROTOCOL}://${APP_HOST}/`);

  if (IS_DEV) {
    mainWindow.webContents.openDevTools({ mode: 'detach' });
  }

  // macOS: re-create window when dock icon is clicked and no windows exist
  app.on('activate', () => {
    if (!mainWindow || mainWindow.isDestroyed()) {
      mainWindow = createWindow();
      mainWindow.loadURL(`${APP_PROTOCOL}://${APP_HOST}/`);
    }
  });
});

// Keep the app alive in the system tray when all windows are closed
app.on('window-all-closed', () => {
  // On macOS the convention is to keep the process alive
  if (process.platform !== 'darwin') {
    // On Windows/Linux: minimise to tray instead of quitting
    mainWindow = null; // GC the window but keep the tray
  }
});

// Second-instance guard: focus existing window
app.on('second-instance', () => {
  if (mainWindow) {
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.focus();
  }
});
