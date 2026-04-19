import os
from typing import Union

from fastapi import HTTPException, status

from src.core.connection import OracleConnectionManager
from src.monitoring.deadlock_detector import DeadlockDetector
from src.monitoring.mock_deadlock_detector import MockDeadlockDetector


def _mock_mode() -> bool:
    """Lee MOCK_DB en cada llamada para que el cambio sea efectivo sin reiniciar."""
    return os.getenv("MOCK_DB", "false").lower() in ("true", "1", "yes")


def get_deadlock_detector() -> Union[DeadlockDetector, MockDeadlockDetector]:
    """
    Fábrica de detectores.

    MOCK_DB=true  → MockDeadlockDetector (sin Oracle, datos ciclados)
    MOCK_DB=false → DeadlockDetector real  (requiere Oracle en .env)
    """
    if _mock_mode():
        return MockDeadlockDetector()

    manager = OracleConnectionManager()
    conn    = manager.connect()

    if conn is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo establecer conexión con la base de datos Oracle.",
        )

    return DeadlockDetector(conn)
