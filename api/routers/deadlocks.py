from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from dependencies import get_deadlock_detector
from schemas import DeadlocksResponse, ErrorResponse
from src.monitoring.deadlock_detector import DeadlockDetector

router = APIRouter(prefix="/deadlocks", tags=["Deadlocks"])


@router.get(
    "",
    response_model=DeadlocksResponse,
    summary="Retorna las sesiones bloqueantes activas en Oracle",
    responses={
        200: {"description": "Consulta ejecutada exitosamente (puede haber 0 bloqueos)"},
        503: {"description": "Base de datos no disponible"},
        500: {"description": "Error interno durante la consulta"},
    },
)
def list_deadlocks(
    detector: DeadlockDetector = Depends(get_deadlock_detector),
) -> JSONResponse:
    """
    Ejecuta la consulta sobre v$session / v$lock y devuelve las relaciones de bloqueo activas.

    - **count == 0**: sin interbloqueos, estado saludable.
    - **count > 0**: existen sesiones bloqueadas; revisar los campos `blocking_*` y `blocked_*`.
    """
    try:
        sessions = detector.get_blocking_sessions()
        payload = DeadlocksResponse(count=len(sessions), data=sessions)
        return JSONResponse(
            content=payload.model_dump(mode="json"),
            status_code=status.HTTP_200_OK,
        )
    except Exception as exc:
        error = ErrorResponse(detail=str(exc))
        return JSONResponse(
            content=error.model_dump(mode="json"),
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
