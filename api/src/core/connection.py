import os
from typing import Any, Optional

from dotenv import load_dotenv

from src.utils.logger import setup_logger

# Import opcional: solo requerido cuando MOCK_DB=false
try:
    import oracledb
    _ORACLEDB_AVAILABLE = True
except ImportError:
    oracledb = None  # type: ignore[assignment]
    _ORACLEDB_AVAILABLE = False

load_dotenv()
logger = setup_logger("DatabaseConnection")


class OracleConnectionManager:
    """Gestiona la conexion a Oracle con patron Singleton."""

    _instance: Optional["OracleConnectionManager"] = None
    _connection: Optional[Any] = None

    def __new__(cls) -> "OracleConnectionManager":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def connect(self) -> Optional[Any]:
        """Establece o reutiliza la conexion; reconecta automaticamente si esta caida."""
        if not _ORACLEDB_AVAILABLE:
            logger.error(
                "python-oracledb no esta instalado. "
                "Activa MOCK_DB=true o ejecuta: pip install python-oracledb"
            )
            return None

        if self._connection is None or not self._connection.is_healthy():
            try:
                user     = os.getenv("DB_USER")
                password = os.getenv("DB_PASSWORD")
                dsn      = os.getenv("DB_DSN")

                if not all([user, password, dsn]):
                    logger.error("Faltan variables de entorno: DB_USER, DB_PASSWORD, DB_DSN")
                    return None

                self._connection = oracledb.connect(
                    user=user,
                    password=password,
                    dsn=dsn,
                )
                logger.info("Conexion establecida exitosamente con Oracle")

            except oracledb.Error as e:
                logger.error(f"Error critico de conexion: {e}")
                self._connection = None

        return self._connection

    def close(self) -> None:
        """Cierra la conexion de forma segura y libera recursos."""
        if self._connection:
            try:
                self._connection.close()
                logger.info("Conexion cerrada.")
            except Exception as e:
                logger.error(f"Error al cerrar la conexion: {e}")
            finally:
                self._connection = None
