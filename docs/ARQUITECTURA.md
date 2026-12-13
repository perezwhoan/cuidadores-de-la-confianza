# Arquitectura · Cuidadores de la Confianza (prototipo)

> Prototipo para el reto «Cuidadores de la Confianza» del GovTech Hackathon 2026 (Secretaría General de la Alcaldía Mayor de Bogotá). **No es un sitio oficial.**

## Idea en una línea
Una sola plataforma donde la **Secretaría General** gobierna el entrenamiento, **cada entidad** lo adapta a su realidad y **cada cuidador** practica cinco minutos al día con casos reales del Manual de Servicio a la Ciudadanía v3. Los indicadores que la entidad ya reporta salen solos: **no es más trabajo, es una reconfiguración del trabajo.**

## Tres niveles y cinco flujos
| Nivel | Qué tiene |
|---|---|
| **Distrito** (Secretaría General) | Núcleo común: 26 casos del Manual con su rúbrica, plan de estudios por niveles (*Reconocer · Vivir · Potenciar*), IA de práctica, reglas de certificación y panel distrital |
| **Entidad** (enlace) | Paquete propio (misión, trámites, situaciones frecuentes), sesiones propias con asistencia por código, plan de sesión asistido por IA y panel con su meta |
| **Cuidador** | Buscador, las tres puertas (Guías, Malla y Amador), práctica del día (respuesta única o conversación), repaso a los 14 y 90 días, guías visuales, ayuda en caliente, «me pasó esto», Respira, avatar e insignias, su posición y su pasaporte |

1. **Baja el contenido** (Secretaría → entidad → cuidador).
2. **El contexto de la entidad alimenta a la IA:** cada práctica parte de un caso oficial con su rúbrica; la IA lo adapta a la entidad y al canal, y la rúbrica sigue siendo la del Manual, así que los resultados se pueden comparar.
3. **Sube la experiencia:** prácticas, reportes «me pasó esto» y fallas técnicas forman un banco de retos agrupado por temas.
4. **Salen los indicadores** como fichas exportables para el Comité Institucional de Gestión y Desempeño (trimestral), el PIC y el FURAG (anual).
5. **Entre entidades:** cada una comparte su misión y sus logros («embajadores del Distrito»).

## Piezas
```
frontend/  React + TypeScript (Vite), móvil primero
backend/   Python + FastAPI + SQLAlchemy
           ├─ main.py            núcleo: cuidador, práctica, repaso, guías, ayuda, reportes, paneles, indicadores
           ├─ rutas_reto.py      tu posición, encuesta antes/después, sesiones con código o QR, reservas
           ├─ rutas_ia.py        práctica conversacional, plan de sesión para la entidad, banco por temas
           ├─ rutas_bienestar.py Respira (uso solo agregado) y avatar
           ├─ rutas_malla.py     Malla: la ruta de estudio como mapa de troncales (datos en data/malla.json)
           ├─ rutas_buscador.py  buscador del Manual con sinónimos, registro agregado y alerta roja
           ├─ rutas_amador.py    Amador, el embajador: chat para situaciones difíciles anclado en el protocolo
           ├─ croma.py           verificación de normas en fuentes oficiales con Croma (MCP), con tarjeta «por verificar» sin token
           ├─ ia.py / ia_asistentes.py   proveedor de IA intercambiable con respaldo local
           └─ indicadores.py     los 4 indicadores del reto y fichas CSV/JSON
api/       entrada para Vercel (monta la API en /api)
```

## La IA
- **Proveedor intercambiable:** Claude (SDK oficial de Anthropic, salida estructurada en JSON y respaldo del servidor si el modelo declina) o, en producción, Claude o la familia GPT en **Azure AI Foundry**.
- **Respaldo local sin red:** si no hay clave o la IA falla, un motor por reglas arma el escenario y califica con la misma rúbrica. El demo nunca se cae y la app dice quién calificó.
- **La IA nunca inventa el protocolo:** parte siempre de un caso oficial del Manual y del paquete público de la entidad.

## En Azure (producción)
| Pieza | Servicio |
|---|---|
| Frontend | Azure Static Web Apps o contenedor |
| Backend | Contenedor en Azure Container Apps o AKS (Docker incluido) |
| Base de datos | Azure Database for PostgreSQL (Flexible Server) |
| Identidad | Microsoft Entra ID (cuenta de trabajo del servidor) |
| IA | Azure AI Foundry |
| Documentos de cada entidad | Azure AI Search |
| Guías y videos | Azure Blob Storage |
| Tableros | Conector a Power BI (que la Secretaría ya usa) |
| Avisos | Microsoft Teams o correo de M365 |

## Los cuatro indicadores del reto
| Indicador | Fórmula | De dónde sale |
|---|---|---|
| Cambio en la satisfacción | (después − antes) / antes × 100 | Encuesta de un toque en la app, antes y después |
| Cuidadores recurrentes | certificados del año con una certificación anterior / certificados del año × 100 | Asistencia registrada con código (reemplaza el Forms) |
| Recordación a 3 meses | aciertan el repaso de 90 días / responden × 100 | Repaso espaciado |
| Uso activo | usan la app al menos una vez al mes / con acceso × 100 | Actividad en la app |

Además: avance hacia la meta de la política distrital (10 % del equipo de servicio certificado) y cobertura del PIC. Cada ficha dice qué trabajo manual reemplaza.

## Datos personales (Ley 1581 de 2012)
- No se guardan datos de ciudadanos.
- La Secretaría ve agregados; el enlace ve a su gente solo para la certificación; cada persona ve todo lo suyo.
- El uso de Respira se guarda solo agregado (entidad y mes, sin persona); con menos de 5 usos se muestra «menos de 5».
- En el prototipo, todas las personas y su actividad son de ejemplo; las cifras por entidad son las públicas del tablero de Cuidadores (corte 11/26).

## API
Documentación interactiva en `/docs` (local) o `/api/docs` (desplegado). En el prototipo, el perfil se elige con el encabezado `X-Demo-Usuario` (`GET /demo/perfiles`); en producción, con el token de Entra ID.
