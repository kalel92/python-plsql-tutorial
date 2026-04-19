import { ENDPOINTS } from './config.js';

/**
 * Wrapper genérico: devuelve { ok, status, data } para manejo uniforme de errores.
 * @param {string} url
 * @returns {Promise<{ok: boolean, status: number, data: any}>}
 */
async function request(url) {
  try {
    const res = await fetch(url, { cache: 'no-store' });
    const data = await res.json().catch(() => null);
    return { ok: res.ok, status: res.status, data };
  } catch (err) {
    return { ok: false, status: 0, data: null, error: err.message };
  }
}

export const fetchHealth = () => request(ENDPOINTS.health);
export const fetchDeadlocks = () => request(ENDPOINTS.deadlocks);
