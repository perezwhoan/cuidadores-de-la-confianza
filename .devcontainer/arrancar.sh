#!/usr/bin/env bash
# Levanta el backend (8000) y la app (5173) en segundo plano. Se puede correr varias veces:
# si ya están arriba, no hace nada. Registros en /tmp/cuidadores-api.log y /tmp/cuidadores-web.log
set -u
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"

arriba() { curl -s -o /dev/null "http://localhost:$1" ; }

if ! arriba 8000; then
  (cd "$RAIZ/backend" && setsid nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 \
     > /tmp/cuidadores-api.log 2>&1 &)
fi
if ! arriba 5173; then
  (cd "$RAIZ/frontend" && setsid nohup npx vite --host 0.0.0.0 --port 5173 --strictPort \
     > /tmp/cuidadores-web.log 2>&1 &)
fi

for _ in $(seq 1 60); do
  if arriba 8000 && arriba 5173; then
    echo "Cuidadores de la Confianza está corriendo. Abre la pestaña «Puertos» y entra al puerto 5173."
    exit 0
  fi
  sleep 1
done
echo "Algo no arrancó. Revisa /tmp/cuidadores-api.log y /tmp/cuidadores-web.log"
