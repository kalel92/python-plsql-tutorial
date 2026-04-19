import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import deadlocks, health
from src.core.connection import OracleConnectionManager
from src.utils.logger import setup_logger

logger = setup_logger("FastAPI")

# Orígenes permitidos — ajustar según el dominio del frontend en producción
_ALLOWED_ORIGINS = [
    "http://localhost",
    "http://localhost:3000",   # React / Vite dev server
    "http://localhost:5173",   # Vite default
    "http://localhost:8080",   # Vue CLI / genérico
    "http://127.0.0.1:5500",   # VS Code Live Server
]


def _mock_mode() -> bool:
    return os.getenv("MOCK_DB", "false").lower() in ("true", "1", "yes")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    if _mock_mode():
        logger.info("Iniciando API en modo MOCK — sin conexion Oracle.")
        yield
        return

    logger.info("Iniciando API — conectando a Oracle...")
    OracleConnectionManager().connect()
    yield
    logger.info("Deteniendo API — cerrando conexion Oracle...")
    OracleConnectionManager().close()


app = FastAPI(
    title="Oracle Deadlock Monitor API",
    description=(
        "API REST para monitoreo en tiempo real de interbloqueos y sesiones "
        "bloqueantes en bases de datos Oracle."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET"],       # La API es sólo lectura; restringimos los métodos
    allow_headers=["*"],
)

# ── Routers ──────────────────────────────────────────────────────────────────
_API_PREFIX = "/api/v1"

app.include_router(health.router, prefix=_API_PREFIX)
app.include_router(deadlocks.router, prefix=_API_PREFIX)
