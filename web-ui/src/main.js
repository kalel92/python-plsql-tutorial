import './styles/main.css';
import './styles/components.css';
import './styles/animations.css';

import { POLL_INTERVAL_MS } from './config.js';
import { fetchHealth, fetchDeadlocks } from './api.js';
import { getState, setState } from './store.js';
import {
  DOM,
  renderHealth,
  renderDeadlockCount,
  renderAlert,
  renderDeadlocksTable,
  renderLastUpdated,
  renderTotalQueries,
  setRefreshSpinning,
  updateCountdown,
} from './ui.js';

// ── Core poll cycle ────────────────────────────────────────────────────────

async function poll() {
  setRefreshSpinning(true);
  setState({ isLoading: true });
  renderDeadlocksTable(null, true);

  const [healthRes, deadlocksRes] = await Promise.all([
    fetchHealth(),
    fetchDeadlocks(),
  ]);

  const now        = new Date();
  const apiError   = !healthRes.ok && healthRes.status === 0;
  const deadlocks  = deadlocksRes.ok ? (deadlocksRes.data?.data ?? []) : [];
  const totalQ     = getState().totalQueries + 1;

  setState({
    health:         healthRes.ok ? healthRes.data : null,
    deadlocks,
    deadlocksCount: deadlocksRes.ok ? deadlocks.length : null,
    lastUpdated:    now,
    totalQueries:   totalQ,
    isLoading:      false,
    apiError,
  });

  const s = getState();
  renderHealth(s.health, s.apiError);
  renderDeadlockCount(s.deadlocksCount);
  renderAlert(s.deadlocksCount ?? 0);
  renderDeadlocksTable(s.deadlocks, false);
  renderLastUpdated(s.lastUpdated);
  renderTotalQueries(s.totalQueries);
  setRefreshSpinning(false);

  // Electron desktop integration: optional chaining means this is a no-op in the browser.
  // The preload script tracks rising-edge transitions and fires OS notifications.
  window.electronAPI?.reportDeadlocks(s.deadlocksCount ?? 0);
}

// ── Countdown ring ─────────────────────────────────────────────────────────

let _nextPollAt = Date.now() + POLL_INTERVAL_MS;
let _pollTimer  = null;

function schedulePoll() {
  clearTimeout(_pollTimer);
  _nextPollAt = Date.now() + POLL_INTERVAL_MS;
  _pollTimer  = setTimeout(async () => {
    await poll();
    schedulePoll();
  }, POLL_INTERVAL_MS);
}

function tickCountdown() {
  const remaining = _nextPollAt - Date.now();
  updateCountdown(Math.max(0, remaining));
  requestAnimationFrame(tickCountdown);
}

// ── Manual refresh ─────────────────────────────────────────────────────────

DOM.btnRefresh.addEventListener('click', async () => {
  clearTimeout(_pollTimer);
  await poll();
  schedulePoll();
});

// ── Boot ───────────────────────────────────────────────────────────────────

(async function init() {
  await poll();
  schedulePoll();
  requestAnimationFrame(tickCountdown);
})();
