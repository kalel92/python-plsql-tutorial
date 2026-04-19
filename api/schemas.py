from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class BlockingSessionSchema(BaseModel):
    blocking_sid: int = Field(..., description="SID de la sesión que bloquea")
    blocking_serial: int = Field(..., description="Serial# de la sesión bloqueante")
    blocking_user: Optional[str] = Field(None, description="Usuario DB de la sesión bloqueante")
    blocked_sid: int = Field(..., description="SID de la sesión bloqueada")
    blocked_serial: int = Field(..., description="Serial# de la sesión bloqueada")
    blocked_user: Optional[str] = Field(None, description="Usuario DB de la sesión bloqueada")
    lock_type: Optional[str] = Field(None, description="Tipo de lock (TX, TM, etc.)")
    lock_mode_held: int = Field(..., description="Modo en que se mantiene el lock")
    lock_mode_requested: int = Field(..., description="Modo que la sesión bloqueada solicita")

    model_config = {"from_attributes": True}


class DeadlocksResponse(BaseModel):
    status: Literal["ok", "error"] = "ok"
    count: int = Field(..., description="Número de relaciones de bloqueo activas")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data: List[Dict[str, Any]] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded", "error"]
    database: Literal["connected", "disconnected"]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ErrorResponse(BaseModel):
    status: Literal["error"] = "error"
    detail: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
