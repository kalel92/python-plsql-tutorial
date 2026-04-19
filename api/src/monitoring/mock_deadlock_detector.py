import time
from typing import Any, Dict, List

from src.utils.logger import setup_logger

logger = setup_logger("MockDeadlockDetector")

# ─────────────────────────────────────────────────────────────────────────────
#  Escenarios predefinidos que simulan un ciclo realista de vida de deadlocks.
#
#  Ciclo de 120 segundos  →  con polling cada 10 s verás ~3 lecturas por estado:
#
#    0 – 29 s  │ CLEAN      │ Sin bloqueos          → dashboard verde
#   30 – 69 s  │ LIGHT      │ 2 bloqueos TX         → primera alerta
#   70 – 99 s  │ CASCADE    │ 4 bloqueos (cadena)   → alerta crítica
#  100 – 119 s │ RESOLVING  │ 1 bloqueo residual    → recuperación parcial
# ─────────────────────────────────────────────────────────────────────────────

_SCENARIOS: List[List[Dict[str, Any]]] = [

    # ── ESTADO 0 · CLEAN ─────────────────────────────────────────────────────
    [],

    # ── ESTADO 1 · LIGHT  (2 conflictos TX independientes) ───────────────────
    [
        {
            "blocking_sid":        142,
            "blocking_serial":    2891,
            "blocking_user":   "APP_USER",
            "blocked_sid":          89,
            "blocked_serial":     4102,
            "blocked_user":    "APP_USER",
            "lock_type":           "TX",
            "lock_mode_held":        6,   # Exclusive
            "lock_mode_requested":   6,   # Exclusive
        },
        {
            "blocking_sid":        203,
            "blocking_serial":     771,
            "blocking_user":   "REPORT_USR",
            "blocked_sid":         167,
            "blocked_serial":     3344,
            "blocked_user":    "APP_USER",
            "lock_type":           "TX",
            "lock_mode_held":        6,   # Exclusive
            "lock_mode_requested":   4,   # Share
        },
    ],

    # ── ESTADO 2 · CASCADE  (cadena de bloqueo + lock TM de ETL) ─────────────
    #
    #   BATCH_JOB (78) ──TX──▶ APP_USER (142) ──TX──▶ APP_USER   (89)
    #                                          └──TX──▶ REPORT_USR (203)
    #   ETL_USER  (315) ──TM──▶ APP_USER (401)
    [
        {
            "blocking_sid":         78,
            "blocking_serial":    1205,
            "blocking_user":   "BATCH_JOB",
            "blocked_sid":         142,
            "blocked_serial":     2891,
            "blocked_user":    "APP_USER",
            "lock_type":           "TX",
            "lock_mode_held":        6,
            "lock_mode_requested":   6,
        },
        {
            "blocking_sid":        142,
            "blocking_serial":    2891,
            "blocking_user":   "APP_USER",
            "blocked_sid":          89,
            "blocked_serial":     4102,
            "blocked_user":    "APP_USER",
            "lock_type":           "TX",
            "lock_mode_held":        6,
            "lock_mode_requested":   6,
        },
        {
            "blocking_sid":        142,
            "blocking_serial":    2891,
            "blocking_user":   "APP_USER",
            "blocked_sid":         203,
            "blocked_serial":      771,
            "blocked_user":    "REPORT_USR",
            "lock_type":           "TX",
            "lock_mode_held":        6,
            "lock_mode_requested":   4,
        },
        {
            "blocking_sid":        315,
            "blocking_serial":    4023,
            "blocking_user":   "ETL_USER",
            "blocked_sid":         401,
            "blocked_serial":      890,
            "blocked_user":    "APP_USER",
            "lock_type":           "TM",
            "lock_mode_held":        3,   # Row-X (SX)
            "lock_mode_requested":   5,   # S/Row-X (SSX)
        },
    ],

    # ── ESTADO 3 · RESOLVING  (cola residual, sistema recuperándose) ──────────
    [
        {
            "blocking_sid":         78,
            "blocking_serial":    1205,
            "blocking_user":   "BATCH_JOB",
            "blocked_sid":         142,
            "blocked_serial":     2891,
            "blocked_user":    "APP_USER",
            "lock_type":           "TX",
            "lock_mode_held":        6,
            "lock_mode_requested":   6,
        },
    ],
]

# Duración en segundos de cada estado dentro del ciclo de 120 s
_DURATIONS = [30, 40, 30, 20]
_CYCLE_S   = sum(_DURATIONS)   # 120 s


def _current_scenario_index() -> int:
    """Devuelve el índice del escenario activo basándose en time.time()."""
    pos = int(time.time()) % _CYCLE_S
    acc = 0
    for i, d in enumerate(_DURATIONS):
        acc += d
        if pos < acc:
            return i
    return 0


class MockDeadlockDetector:
    """
    Sustituto del DeadlockDetector real para entornos sin Oracle.

    Implementa la misma interfaz pública que DeadlockDetector para que el
    sistema de inyección de dependencias de FastAPI sea transparente al cambio
    (Principio de Sustitución de Liskov).

    El estado interno cicla automáticamente cada ~120 s simulando un episodio
    completo: calma → contención leve → cascada crítica → recuperación.
    """

    def get_blocking_sessions(self) -> List[Dict[str, Any]]:
        idx     = _current_scenario_index()
        results = _SCENARIOS[idx]

        label = ["CLEAN", "LIGHT", "CASCADE", "RESOLVING"][idx]
        if results:
            logger.warning(f"[MOCK] Estado {label} — {len(results)} bloqueo(s) simulado(s)")
        else:
            logger.info(f"[MOCK] Estado {label} — sin bloqueos")

        return results

    def report_deadlocks(self) -> List[Dict[str, Any]]:
        deadlocks = self.get_blocking_sessions()

        if not deadlocks:
            logger.info("[MOCK] 🟢 No se detectaron interbloqueos activos.")
            return deadlocks

        logger.warning(f"[MOCK] 🔴 ALERTA: {len(deadlocks)} relación(es) de bloqueo simulada(s).")
        for dl in deadlocks:
            logger.warning(
                f"[MOCK] Sesión {dl['blocking_sid']} ({dl['blocking_user']}) "
                f"BLOQUEA a Sesión {dl['blocked_sid']} ({dl['blocked_user']}) "
                f"— Recurso: {dl['lock_type']}"
            )
        return deadlocks
