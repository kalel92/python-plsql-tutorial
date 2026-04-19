export const API_BASE = '/api/v1';

export const ENDPOINTS = {
  health: `${API_BASE}/health`,
  deadlocks: `${API_BASE}/deadlocks`,
};

export const POLL_INTERVAL_MS = 10_000;

export const LOCK_MODES = {
  0: 'None',
  1: 'Null',
  2: 'Row-S (SS)',
  3: 'Row-X (SX)',
  4: 'Share (S)',
  5: 'S/Row-X (SSX)',
  6: 'Exclusive (X)',
};

export const LOCK_TYPE_LABELS = {
  TX: 'Transacción',
  TM: 'DML',
  UL: 'User',
  RT: 'Redo Thread',
  CF: 'Control File',
};
