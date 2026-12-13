# Cuidadores de la Confianza · prototipo

[![Abrir en GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/perezwhoan/cuidadores-de-la-confianza?quickstart=1)

> **Prototipo para el reto «Cuidadores de la Confianza» del GovTech Hackathon 2026** (Secretaría General de la Alcaldía Mayor de Bogotá). **No es un sitio oficial.** Las personas y su actividad son **de ejemplo**. Las cifras por entidad vienen del tablero público de Power BI de Cuidadores de la Confianza (corte 11/26) y los 26 casos, del Manual de Servicio a la Ciudadanía v3 (parafraseados).

**Pregunta del reto:** ¿cómo acompañar y fortalecer en el día a día las habilidades técnicas, socioemocionales y estratégicas de los servidores públicos que atienden a la ciudadanía?

## Qué hace
- **Para el cuidador** (celular o PC):
  - **Práctica del día** de 3 a 5 minutos: un caso oficial del Manual, adaptado por IA a su entidad y su canal, y calificado con la rúbrica del Manual.
  - **Repaso** a los 14 y a los 90 días.
  - Puntos, racha, insignias y niveles *Reconocer · Vivir · Potenciar*, con **validador**: con 80 % sostenido sube y no repite lo que ya domina.
  - Guías visuales de los protocolos, ayuda en caliente, «me pasó esto», embajadores del Distrito y su trayectoria («pasaporte»).
- **Para la entidad** (enlace): su gente y la certificación, su meta del 10 %, los temas débiles, el banco de retos y su paquete de contexto.
- **Para la Secretaría General:** las 57 entidades, los **4 indicadores del reto** (satisfacción, recurrentes, recordación a 3 meses y uso activo) y **fichas exportables** para el Comité Institucional, el PIC y el FURAG. Cada ficha dice qué trabajo manual **reemplaza**: no es trabajo extra, es una reconfiguración del trabajo.

## Estructura
```
backend/    Python + FastAPI + SQLAlchemy (PostgreSQL en producción, SQLite en el demo). IA intercambiable (Claude / Azure AI Foundry) con respaldo local.
frontend/   React + TypeScript (Vite), móvil primero, identidad de Cuidadores.
api/        Entrada para Vercel (monta la API en /api).
docs/       Arquitectura.
docker-compose.yml   PostgreSQL + backend + frontend en contenedores.
```

## Probarlo en GitHub Codespaces (sin instalar nada)
1. Pulsa el botón **Abrir en GitHub Codespaces** de arriba (o *Code → Codespaces → Create codespace on main*).
2. Espera a que termine de preparar el entorno (la primera vez tarda unos minutos: instala Python y Node).
3. La app arranca sola y se abre en el puerto **5173**. Si no se abre, ve a la pestaña **Puertos** y pulsa el globo del 5173. Si no aparece, corre `bash .devcontainer/arrancar.sh` en la terminal.
4. Para mostrarla a otra persona: en **Puertos**, clic derecho en el 5173 → *Port visibility → Public*. El enlace funciona mientras el codespace esté encendido.

La IA es opcional: si guardas `ANTHROPIC_API_KEY` como secreto de Codespaces (*Settings → Codespaces → Secrets*, con acceso a este repositorio), las prácticas las adapta y califica Claude. Sin clave, el motor local califica con la misma rúbrica y la app lo dice.

## Correr en local
```bash
# Backend (Python 3.12+)
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt   # en Mac/Linux: .venv/bin/pip
.venv/Scripts/python -m uvicorn app.main:app --port 8000
# Frontend (Node 20+), en otra terminal
cd frontend && npm ci && npm run dev    # http://localhost:5173 (llama a /api y Vite la pasa al puerto 8000)
```
Perfiles de demo: el encabezado `X-Demo-Usuario` (ver `GET /demo/perfiles`). En producción se entra con la cuenta de Microsoft del trabajo (Entra ID).

**IA:** con `ANTHROPIC_API_KEY` en el entorno usa Claude (`claude-opus-5-5`, salida estructurada). Sin clave, el motor local califica con la misma rúbrica y la app lo dice.

**En contenedores:** `docker compose up --build` levanta PostgreSQL, el backend y el frontend.

## Pruebas
```bash
cd backend && python -m pytest -q tests
```

## Datos personales (Ley 1581 de 2012)
No se guardan datos de ciudadanos. La Secretaría ve agregados; el enlace ve a su gente solo para la certificación; cada persona ve todo lo suyo; lo emocional, solo agregado.

## Fuentes y créditos
- **Casos y rúbricas:** Manual Distrital de Servicio a la Ciudadanía v3, Secretaría General de la Alcaldía Mayor de Bogotá (parafraseados).
- **Cifras por entidad:** tablero público de Power BI de Cuidadores de la Confianza (corte 11/26), solo agregados, sin datos de personas.
- **Logos** de la Alcaldía Mayor de Bogotá, la Secretaría General y «Cuidadores de la Confianza» (`frontend/src/assets/oficial/`): son de sus titulares y se usan solo para presentar este prototipo en el hackatón. No hacen parte de la licencia del código.
- **Paquetes de Movilidad y Bomberos:** armados solo con información pública y marcados como ejemplo.

## Aviso
Prototipo hecho para el GovTech Hackathon 2026 (Colombia Tech, Open Society y Universidad del Rosario). **No es un sitio oficial** ni está avalado por la Secretaría General. Las personas, los puntajes y la actividad que muestra son de ejemplo.

## Licencia
El código se publica con la [licencia MIT](LICENSE). Ver arriba lo que no cubre.

---
Hecho por Juan Camilo Pérez Cuervo ([@perezwhoan](https://github.com/perezwhoan)) con el equipo [nombres del equipo] · GovTech Hackathon 2026 · reto Empleabilidad · Cuidadores de la Confianza.
