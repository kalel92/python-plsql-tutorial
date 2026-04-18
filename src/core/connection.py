import oracledb
import os
from typing import Optional
from dotenv import load_dotenv
from src.utils.logger import setup_logger

load_dotenv()
logger = setup_logger("DatabaseConnection")

class OracleConnectionManager:
    """Gestiona la conexión a la base de datos Oracle usando el patrón Singleton."""
    _instance = None
    _connection = None

    def __new__(cls):
        """
        Implementación del patrón Singleton.
        Garantiza que solo exista una instancia de esta clase en toda la aplicación,
        evitando múltiples conexiones redundantes a la base de datos.
        """
        if cls._instance is None:
            cls._instance = super(OracleConnectionManager, cls).__new__(cls)
        return cls._instance

    def connect(self) -> Optional[oracledb.Connection]:
        """
        Establece y retorna la conexión a la base de datos.
        Incluye lógica de re-conexión automática si la conexión actual falla o expira.
        """
        # Verificamos si la conexión no existe o si ha perdido comunicación (is_healthy)
        if self._connection is None or not self._connection.is_healthy():
            try:
                # Recuperamos configuración desde variables de entorno para seguridad
                user = os.getenv("DB_USER")
                password = os.getenv("DB_PASSWORD")
                dsn = os.getenv("DB_DSN")

                # Validación crítica: No intentar conectar si faltan parámetros
                if not all([user, password, dsn]):
                    logger.error("Faltan variables de entorno para la conexión (DB_USER, DB_PASSWORD, DB_DSN)")
                    return None

                # Creación de la conexión física
                self._connection = oracledb.connect(
                    user=user,
                    password=password,
                    dsn=dsn
                )
                    user=user,
                    password=password,
                    dsn=dsn
                )
                logger.info("✅ Conexión establecida exitosamente con Oracle")
            except oracledb.Error as e:
                logger.error(f"❌ Error crítico de conexión: {e}")
                self._connection = None
        
        return self._connection

    def close(self):
        """
        Cierra la conexión de forma segura y libera los recursos.
        Establece la conexión a None para que el próximo llamado a connect() inicie una nueva.
        """
        if self._connection:
            try:
                self._connection.close()
                logger.info("🔌 Conexión cerrada.")
            except oracledb.Error as e:
                # Manejo de excepción en caso de que la red ya esté caída al intentar cerrar
                logger.error(f"⚠️ Error al cerrar la conexión: {e}")
            finally:
                self._connection = None
