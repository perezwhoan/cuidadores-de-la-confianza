"""Configuración por variables de entorno. Nada de claves en el código."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent          # app/backend
DATA = BASE / "data"
STATIC = BASE / "static"

# Base de datos: PostgreSQL en Azure (Flexible Server) o en Docker; SQLite para el demo local.
# La base local vive fuera de OneDrive para que no la sincronice a cada cambio.
# Cada copia del código (rama o carpeta) tiene su propia base, para que no se pisen.
_huella = hashlib.sha1(str(BASE).encode("utf-8")).hexdigest()[:8]
_local_db = Path(os.getenv("CUIDADORES_DATA_DIR", Path.home() / ".cuidadores-demo" / _huella))
_local_db.mkdir(parents=True, exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(_local_db / 'cuidadores_demo.db').as_posix()}")

# Proveedor de IA: "claude" (créditos del evento), "ejemplo" (sin red) o "azure" (Foundry, en producción).
PROVEEDOR_IA = os.getenv("PROVEEDOR_IA", "claude")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_EFFORT = os.getenv("CLAUDE_EFFORT", "low")   # prácticas cortas: respuesta rápida

# Año de la vigencia que se mide (la certificación vence cada año).
VIGENCIA = int(os.getenv("VIGENCIA", "2026"))
META_PCT_ENTIDAD = float(os.getenv("META_PCT_ENTIDAD", "10"))   # CONPES D.C. 42 de 2026 [10 % o 6 %: verificar]
SESIONES_PARA_CERTIFICAR = 3
UMBRAL_VALIDADOR = 0.8   # con 80 % de dominio sostenido, la habilidad sube de nivel

CORS_ORIGENES = [o.strip() for o in os.getenv("CORS_ORIGENES", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

# Croma: API de datos oficiales del Estado colombiano, con servidor MCP. Amador la usa para verificar en la fuente
# oficial las normas que menciona el ciudadano. El token va en la variable CROMA_API_KEY (la pone Juan; nunca en el
# código ni en el repo). Sin token, Amador muestra la tarjeta «Verificar con Croma» y no afirma nada de la norma.
CROMA_MCP_URL = os.getenv("CROMA_MCP_URL", "https://api.croma.run/mcp")
