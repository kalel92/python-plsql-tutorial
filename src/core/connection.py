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
        if cls._instance is None:
            cls._instance = super(OracleConnectionManager, cls).__new__(cls)
        return cls._instance

    def connect(self) -> Optional[oracledb.Connection]:
        """Establece y retorna la conexión a la base de datos."""
        if self._connection is None or not self._connection.is_healthy():
            try:
                user = os.getenv("DB_USER")
                password = os.getenv("DB_PASSWORD")
                dsn = os.getenv("DB_DSN")

                if not all([user, password, dsn]):
                    logger.error("Faltan variables de entorno para la conexión (DB_USER, DB_PASSWORD, DB_DSN)")
                    return None

                self._connection = oracledb.connect(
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
        """Cierra la conexión de forma segura."""
        if self._connection:
            try:
                self._connection.close()
                logger.info("🔌 Conexión cerrada.")
            except oracledb.Error as e:
                logger.error(f"⚠️ Error al cerrar la conexión: {e}")
            finally:
                self._connection = None
