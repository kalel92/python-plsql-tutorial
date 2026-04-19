/**
 * Store reactivo minimalista: sin dependencias externas.
 * Notify-on-change via suscriptores.
 */
const _state = {
  health: null,          // 'connected' | 'disconnected' | 'loading' | 'error'
  deadlocks: [],         // Array<BlockingSession>
  deadlocksCount: 0,
  lastUpdated: null,     // Date
  totalQueries: 0,
  isLoading: false,
  apiError: false,
};

const _listeners = new Set();

export function getState() {
  return { ..._state };
}

export function setState(partial) {
  Object.assign(_state, partial);
  _listeners.forEach((fn) => fn({ ..._state }));
}

export function subscribe(fn) {
  _listeners.add(fn);
  return () => _listeners.delete(fn);
}
