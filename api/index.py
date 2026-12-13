"""Entrada para Vercel: la API de FastAPI montada en /api.

En Vercel la base es SQLite en /tmp con los datos de ejemplo: se siembra sola al arrancar
y se reinicia cuando la función se recicla. En producción (Azure) va PostgreSQL."""
import os
import sys
from pathlib import Path

os.environ.setdefault("CUIDADORES_DATA_DIR", "/tmp/cuidadores")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

from fastapi import FastAPI  # noqa: E402

from app import semillas  # noqa: E402
from app.db import SesionLocal  # noqa: E402
from app.main import app as api  # noqa: E402

semillas.crear_tablas()
with SesionLocal() as _db:
    semillas.sembrar(_db)

app = FastAPI(title="Cuidadores de la Confianza · prototipo", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", api)
