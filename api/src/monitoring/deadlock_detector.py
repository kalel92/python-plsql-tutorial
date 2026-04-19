from typing import Any, Dict, List

from src.utils.logger import setup_logger

logger = setup_logger("DeadlockDetector")

_BLOCKING_SESSIONS_QUERY = """
SELECT
    blocking_session.sid          AS blocking_sid,
    blocking_session.serial#      AS blocking_serial,
    blocking_session.username     AS blocking_user,
    blocked_session.sid           AS blocked_sid,
    blocked_session.serial#       AS blocked_serial,
    blocked_session.username      AS blocked_user,
    L.type                        AS lock_type,
    L.lmode                       AS lock_mode_held,
    L.request                     AS lock_mode_requested
FROM
    v$session blocking_session
JOIN
    v$lock L ON blocking_session.sid = L.sid
JOIN
    v$session blocked_session
        ON  L.id1 = blocked_session.id1
        AND L.id2 = blocked_session.id2
WHERE
    L.block = 1
    AND blocked_session.sid != blocking_session.sid
"""


class DeadlockDetector:
    """Encapsula la lógica de detección de sesiones bloqueantes en Oracle."""

    def __init__(self, connection: Any) -> None:
        self._connection = connection

    def get_blocking_sessions(self) -> List[Dict[str, Any]]:
        """
        Ejecuta la consulta de bloqueos y devuelve una lista de diccionarios.
        Cada entrada representa una relación bloqueante-bloqueada.
        """
        results: List[Dict[str, Any]] = []
        try:
            with self._connection.cursor() as cursor:
                cursor.execute(_BLOCKING_SESSIONS_QUERY)
                columns = [col[0].lower() for col in cursor.description]
                for row in cursor.fetchall():
                    results.append(dict(zip(columns, row)))
        except Exception as e:
            logger.error(f"Error al ejecutar consulta de interbloqueo: {e}")
        return results

    def report_deadlocks(self) -> List[Dict[str, Any]]:
        """Registra en el log el estado de bloqueos y retorna los datos para consumo externo."""
        deadlocks = self.get_blocking_sessions()

        if not deadlocks:
            logger.info("🟢 No se detectaron interbloqueos activos.")
            return deadlocks

        logger.warning(f"🔴 ALERTA: {len(deadlocks)} relación(es) de bloqueo detectada(s).")
        for dl in deadlocks:
            logger.warning(
                f"Sesión {dl['blocking_sid']} ({dl['blocking_user']}) "
                f"BLOQUEA a Sesión {dl['blocked_sid']} ({dl['blocked_user']}) "
                f"— Recurso: {dl['lock_type']}"
            )
        return deadlocks
