import os

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from schemas import HealthResponse
from src.core.connection import OracleConnectionManager

router = APIRouter(prefix="/health", tags=["Health"])


@router.get(
    "",
    response_model=HealthResponse,
    summary="Verifica el estado de la API y la conexión a Oracle",
    responses={
        200: {"description": "Servicio operativo"},
        503: {"description": "Base de datos no disponible"},
    },
)
def health_check() -> JSONResponse:
    """
    En modo MOCK_DB=true devuelve siempre 'connected' sin tocar Oracle.
    En modo real comprueba la conexión activa del Singleton.
    """
    if os.getenv("MOCK_DB", "false").lower() in ("true", "1", "yes"):
        payload = HealthResponse(status="ok", database="connected")
        return JSONResponse(
            content=payload.model_dump(mode="json"),
            status_code=status.HTTP_200_OK,
        )

    manager = OracleConnectionManager()
    connection = manager.connect()

    if connection is None:
        payload = HealthResponse(status="error", database="disconnected")
        return JSONResponse(
            content=payload.model_dump(mode="json"),
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    payload = HealthResponse(status="ok", database="connected")
    return JSONResponse(
        content=payload.model_dump(mode="json"),
        status_code=status.HTTP_200_OK,
    )
