import { LOCK_MODES, LOCK_TYPE_LABELS, POLL_INTERVAL_MS } from './config.js';

// ── Cached DOM references ──────────────────────────────────────────────────
const $ = (id) => document.getElementById(id);

export const DOM = {
  alertBanner:      $('alert-banner'),
  alertTitle:       $('alert-title'),
  alertSub:         $('alert-sub'),
  healthValue:      $('health-value'),
  healthCard:       $('card-health'),
  deadlockCount:    $('deadlock-count'),
  deadlockCard:     $('card-deadlocks'),
  nextRefreshLabel: $('next-refresh'),
  totalQueriesVal:  $('total-queries'),
  deadlocksPanel:   $('deadlocks-panel'),
  deadlocksBody:    $('deadlocks-body'),
  lastUpdated:      $('last-updated'),
  btnRefresh:       $('btn-refresh'),
  countdownBar:     $('countdown-bar'),
  countdownLabel:   $('countdown-label'),
};

// ── Countdown ring ─────────────────────────────────────────────────────────
const CIRCUMFERENCE = 2 * Math.PI * 16; // r=16 → 100.53

export function updateCountdown(remainingMs) {
  const fraction = Math.max(0, remainingMs / POLL_INTERVAL_MS);
  const offset = CIRCUMFERENCE * (1 - fraction);
  DOM.countdownBar.style.strokeDashoffset = offset;
  DOM.countdownLabel.textContent = Math.ceil(remainingMs / 1000) + 's';

  // Colour shift: cyan → amber → red as time elapses
  if (fraction > 0.4) {
    DOM.countdownBar.style.stroke = 'var(--clr-cyan)';
  } else if (fraction > 0.15) {
    DOM.countdownBar.style.stroke = 'var(--clr-amber)';
  } else {
    DOM.countdownBar.style.stroke = 'var(--clr-red)';
  }
}

// ── Health card ────────────────────────────────────────────────────────────
export function renderHealth(healthData, apiError) {
  const card = DOM.healthCard;
  const val  = DOM.healthValue;

  card.classList.remove('stat-card--green', 'stat-card--red');
  val.classList.remove('stat-value--green', 'stat-value--red', 'stat-value--amber');
  val.querySelector('.status-dot')?.remove();

  const dot = document.createElement('span');

  if (apiError) {
    dot.className = 'status-dot status-dot--disconnected';
    val.prepend(dot);
    val.childNodes[1]?.remove();
    val.append(document.createTextNode('API Error'));
    val.classList.add('stat-value--red');
    card.classList.add('stat-card--red');
    return;
  }

  if (!healthData) {
    dot.className = 'status-dot status-dot--loading';
    val.prepend(dot);
    val.append(document.createTextNode('Verificando…'));
    return;
  }

  const connected = healthData.database === 'connected';
  dot.className = connected
    ? 'status-dot status-dot--connected'
    : 'status-dot status-dot--disconnected';

  val.innerHTML = '';
  val.appendChild(dot);
  val.appendChild(document.createTextNode(connected ? 'Conectado' : 'Desconectado'));
  val.classList.add(connected ? 'stat-value--green' : 'stat-value--red');
  card.classList.add(connected ? 'stat-card--green' : 'stat-card--red');
}

// ── Deadlock count card ────────────────────────────────────────────────────
let _prevCount = null;

export function renderDeadlockCount(count) {
  const el   = DOM.deadlockCount;
  const card = DOM.deadlockCard;

  card.classList.remove('stat-card--green', 'stat-card--red', 'stat-card--cyan');
  el.classList.remove('stat-value--green', 'stat-value--red', 'stat-value--cyan');

  el.textContent = count;

  if (count === null) {
    el.textContent = '—';
    card.classList.add('stat-card--cyan');
    el.classList.add('stat-value--cyan');
    return;
  }

  if (count > 0) {
    el.classList.add('stat-value--red');
    card.classList.add('stat-card--red');
  } else {
    el.classList.add('stat-value--green');
    card.classList.add('stat-card--green');
  }

  // Pop animation when value changes
  if (_prevCount !== count) {
    el.classList.remove('value-pop');
    void el.offsetWidth; // reflow
    el.classList.add('value-pop');
  }
  _prevCount = count;
}

// ── Alert banner ───────────────────────────────────────────────────────────
export function renderAlert(count) {
  if (count > 0) {
    DOM.alertBanner.removeAttribute('hidden');
    DOM.alertTitle.textContent =
      `⚠ ${count} relación${count > 1 ? 'es' : ''} de bloqueo detectada${count > 1 ? 's' : ''}`;
    DOM.alertSub.textContent =
      'Intervención recomendada. Revisa las sesiones en la tabla inferior.';
  } else {
    DOM.alertBanner.setAttribute('hidden', '');
  }
}

// ── Deadlocks panel ────────────────────────────────────────────────────────
export function renderDeadlocksTable(deadlocks, isLoading) {
  const panel = DOM.deadlocksPanel;
  const body  = DOM.deadlocksBody;

  panel.classList.remove('panel--alert');

  if (isLoading) {
    body.innerHTML = _buildSkeletonRows(4);
    return;
  }

  if (!deadlocks || deadlocks.length === 0) {
    body.innerHTML = _buildEmptyState();
    return;
  }

  // Flash panel red on new deadlocks
  void panel.offsetWidth;
  panel.classList.add('panel--alert');

  body.innerHTML = deadlocks.map((dl, i) => _buildRow(dl, i)).join('');
}

function _buildRow(dl, i) {
  const lockBadgeClass = _lockBadgeClass(dl.lock_type);
  const lockLabel = LOCK_TYPE_LABELS[dl.lock_type] ?? dl.lock_type ?? '—';
  const modeHeld  = LOCK_MODES[dl.lock_mode_held]       ?? `Mode ${dl.lock_mode_held}`;
  const modeReq   = LOCK_MODES[dl.lock_mode_requested]  ?? `Mode ${dl.lock_mode_requested}`;

  return `
    <tr style="animation-delay: ${i * 50}ms">
      <td>
        <span class="session-chip session-chip--blocker">
          SID ${dl.blocking_sid}
        </span>
      </td>
      <td>
        <span class="user-text">${_esc(dl.blocking_user ?? 'SYS')}</span>
      </td>
      <td>
        <span class="lock-arrow">→</span>
      </td>
      <td>
        <span class="session-chip session-chip--blocked">
          SID ${dl.blocked_sid}
        </span>
      </td>
      <td>
        <span class="user-text">${_esc(dl.blocked_user ?? 'SYS')}</span>
      </td>
      <td>
        <span class="lock-badge ${lockBadgeClass}">${_esc(dl.lock_type ?? '—')}</span>
        <span class="lock-mode-text" style="margin-left:6px">${_esc(lockLabel)}</span>
      </td>
      <td>
        <span class="lock-mode-text">${_esc(modeHeld)}</span>
      </td>
      <td>
        <span class="lock-mode-text">${_esc(modeReq)}</span>
      </td>
    </tr>`;
}

function _buildEmptyState() {
  return `
    <tr>
      <td colspan="8">
        <div class="empty-state">
          <div class="empty-icon">🛡</div>
          <p class="empty-title">Sin interbloqueos activos</p>
          <p class="empty-sub">
            Todas las sesiones de Oracle operan con normalidad.<br>
            El monitor actualiza automáticamente cada 10 segundos.
          </p>
        </div>
      </td>
    </tr>`;
}

function _buildSkeletonRows(n) {
  return Array.from({ length: n }, (_, i) => `
    <tr style="animation-delay: ${i * 80}ms">
      ${Array.from({ length: 8 }, () =>
        `<td><span class="skeleton" style="display:block;height:22px;width:80%;border-radius:6px"></span></td>`
      ).join('')}
    </tr>`
  ).join('');
}

function _lockBadgeClass(type) {
  if (type === 'TX') return 'lock-badge--tx';
  if (type === 'TM') return 'lock-badge--tm';
  return 'lock-badge--other';
}

// ── Last updated timestamp ─────────────────────────────────────────────────
export function renderLastUpdated(date) {
  if (!date) return;
  DOM.lastUpdated.textContent = date.toLocaleTimeString('es-MX', {
    hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
}

// ── Total queries counter ──────────────────────────────────────────────────
export function renderTotalQueries(n) {
  DOM.totalQueriesVal.textContent = n;
}

// ── Refresh button spinner ─────────────────────────────────────────────────
export function setRefreshSpinning(spinning) {
  DOM.btnRefresh.classList.toggle('is-spinning', spinning);
  DOM.btnRefresh.disabled = spinning;
}

// ── Escape HTML ────────────────────────────────────────────────────────────
function _esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}
