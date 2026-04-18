from typing import List, Dict, Any
import oracledb
from src.utils.logger import setup_logger

logger = setup_logger("DeadlockDetector")

class DeadlockDetector:
    """Encapsula la lógica de detección de interbloqueos y sesiones bloqueadas."""
    
    def __init__(self, connection: oracledb.Connection):
        self.connection = connection

    def get_blocking_sessions(self) -> List[Dict[str, Any]]:
        """
        Identifica sesiones que están bloqueando a otras.
        Utiliza vistas dinámicas de Oracle.
        """
        query = """
        SELECT 
            blocking_session.sid as blocking_sid,
            blocking_session.serial# as blocking_serial,
            blocking_session.username as blocking_user,
            blocked_session.sid as blocked_sid,
            blocked_session.serial# as blocked_serial,
            blocked_session.username as blocked_user,
            L.type as lock_type,
            L.lmode as lock_mode_held,
            L.request as lock_mode_requested
        FROM 
            v$session blocking_session
        JOIN 
            v$lock L ON blocking_session.sid = L.sid
        JOIN 
            v$session blocked_session ON L.id1 = blocked_session.id1 
            AND L.id2 = blocked_session.id2
        WHERE 
            L.block = 1
            AND blocked_session.sid != blocking_session.sid
        """
        
        # Una alternativa más moderna y simple para DBAs:
        # SELECT sid, serial#, username, blocking_session, status FROM v$session WHERE blocking_session IS NOT NULL
        
        results = []
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)
                columns = [col[0] for col in cursor.description]
                for row in cursor.fetchall():
                    results.append(dict(zip(columns, row)))
        except oracledb.Error as e:
            logger.error(f"Error al ejecutar consulta de interbloqueo: {e}")
        
        return results

    def report_deadlocks(self):
        """Genera un reporte legible de los bloqueos encontrados."""
        deadlocks = self.get_blocking_sessions()
        
        if not deadlocks:
            logger.info("🟢 No se detectaron interbloqueos activos.")
            return

        logger.warning(f"🔴 Se detectaron {len(deadlocks)} relaciones de bloqueo:")
        for dl in deadlocks:
            msg = (f"Sesión {dl['BLOCKING_SID']} ({dl['BLOCKING_USER']}) "
                   f"BLOQUEA a Sesión {dl['BLOCKED_SID']} ({dl['BLOCKED_USER']}) "
                   f"Tipo de Bloqueo: {dl['LOCK_TYPE']}")
            logger.warning(msg)
