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
        Identifica sesiones que están bloqueando a otras en la BD.
        Utiliza las vistas dinámicas de rendimiento de Oracle para cruzar sesiones y bloqueos.
        """
        # Esta consulta busca relaciones donde una sesión tiene un candado (lock) 
        # que otra sesión está solicitando activamente y esperando por él.
        query = """
        SELECT 
            blocking_session.sid as blocking_sid,           -- ID de la sesión que bloquea
            blocking_session.serial# as blocking_serial,    -- Serial para identificación única
            blocking_session.username as blocking_user,     -- Nombre de usuario DB
            blocked_session.sid as blocked_sid,             -- ID de la sesión sufrida (bloqueada)
            blocked_session.serial# as blocked_serial,      -- Serial de la bloqueada
            blocked_session.username as blocked_user,       -- Usuario bloqueado
            L.type as lock_type,                            -- Tipo de lock (e.g., TX = Transacción, TM = DML)
            L.lmode as lock_mode_held,                      -- Modo en que se mantiene el lock
            L.request as lock_mode_requested                -- Modo que la sesión bloqueada solicita
        FROM 
            v$session blocking_session
        JOIN 
            v$lock L ON blocking_session.sid = L.sid        -- Unimos la sesión con sus registros de locks
        JOIN 
            v$session blocked_session ON L.id1 = blocked_session.id1 
            AND L.id2 = blocked_session.id2                 -- Cruzamos con la sesión que espera el mismo objeto
        WHERE 
            L.block = 1                                     -- Filtramos solo sesiones que están bloqueando a otros
            AND blocked_session.sid != blocking_session.sid -- Evitamos falsos positivos de auto-bloqueo
        """
        
        # Una alternativa más moderna y simple para DBAs:
        # SELECT sid, serial#, username, blocking_session, status FROM v$session WHERE blocking_session IS NOT NULL
        
        results = []
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)
                # Obtenemos los nombres de las columnas para mapear los resultados a un diccionario
                columns = [col[0] for col in cursor.description]
                for row in cursor.fetchall():
                    # Combina nombres de columnas con valores para crear un JSON-like object por fila
                    results.append(dict(zip(columns, row)))
        except oracledb.Error as e:
            logger.error(f"Error al ejecutar consulta de interbloqueo: {e}")
        
        return results

    def report_deadlocks(self):
        """
        Analiza los resultados obtenidos y genera alertas legibles en el log.
        Diferencia entre estado OK y estado Crítico.
        """
        deadlocks = self.get_blocking_sessions()
        
        if not deadlocks:
            logger.info("🟢 No se detectaron interbloqueos activos.")
            return

        # Si hay bloqueos, los recorremos para imprimirlos individualmente
        logger.warning(f"🔴 ALERTA: Se detectaron {len(deadlocks)} relaciones de bloqueo:")
        for dl in deadlocks:
            # Construcción de mensaje descriptivo con SID y Usuarios involucrados
            msg = (f"Sesión Origen {dl['BLOCKING_SID']} ({dl['BLOCKING_USER']}) "
                   f"BLOQUEA a Sesión Destino {dl['BLOCKED_SID']} ({dl['BLOCKED_USER']}) "
                   f"Recurso en conflicto: {dl['LOCK_TYPE']}")
            logger.warning(msg)
