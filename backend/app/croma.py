"""Croma: verificar en la fuente oficial las normas que menciona el ciudadano, antes de afirmar nada.

El ciudadano puede citar leyes, decretos o sentencias que la persona servidora no conoce («por la Ley 1755 me
tiene que responder ya»). Amador no responde de memoria sobre normas: las verifica en la fuente oficial.

- Croma (https://croma.run) es una API de datos oficiales del Estado colombiano (Función Pública, Corte
  Constitucional, Consejo de Estado, Imprenta Nacional…) con un servidor MCP. Con `ANTHROPIC_API_KEY` y
  `CROMA_API_KEY`, la llamada de Amador a Claude lleva ese servidor MCP con el conector MCP de la API de Mensajes
  (beta `mcp-client-2025-11-20`): Claude consulta la norma con las herramientas de Croma y la respuesta trae
  «Verificado con Croma». Los nombres de las herramientas los descubre el modelo por MCP; no van en el código.
- Sin token (o si Croma no responde), el detector local de este archivo reconoce la mención y la app muestra la
  tarjeta «Verificar con Croma»: qué norma se mencionó, que Amador no la afirma sin la fuente oficial y qué decir
  mientras tanto. El catálogo local trae solo el título oficial de 5 normas muy conocidas, sin resumen.
- El token se lee de la variable de entorno al hacer la llamada. Nunca se imprime, se registra ni se devuelve.
- Privacidad: la conversación no se guarda. Como mucho se cuenta, agregado por entidad y mes, qué norma se
  mencionó (ver `rutas_amador._sumar_tema`).
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

from . import config, ia

log = logging.getLogger("cuidadores.croma")

SERVIDOR = "croma"                         # nombre del servidor MCP dentro de la llamada
BETA_MCP = "mcp-client-2025-11-20"
MAX_NORMAS = 4

QUE_DECIR_MIENTRAS = ("«Déjeme verificar la norma en la fuente oficial y ya le confirmo. Mientras tanto, sigo "
                      "con su solicitud.»")
AVISO = "Amador no afirma qué dice una norma sin la fuente oficial."

# Catálogo mínimo: SOLO el título oficial (tal como lo publica la norma), sin resumen de su contenido.
CATALOGO: dict[str, str] = {
    "ley-1437-2011": "Por la cual se expide el Código de Procedimiento Administrativo y de lo Contencioso Administrativo",
    "ley-1581-2012": "Por la cual se dictan disposiciones generales para la protección de datos personales",
    "ley-1712-2014": ("Por medio de la cual se crea la Ley de Transparencia y del Derecho de Acceso a la Información "
                      "Pública Nacional y se dictan otras disposiciones"),
    "ley-1755-2015": ("Por medio de la cual se regula el Derecho Fundamental de Petición y se sustituye un título del "
                      "Código de Procedimiento Administrativo y de lo Contencioso Administrativo"),
    "constitucion-23": "Constitución Política de Colombia, artículo 23",
}
_ANIO_LEY = {"1437": "2011", "1581": "2012", "1712": "2014", "1755": "2015"}


def configurado() -> bool:
    """¿Hay token de Croma? Solo dice sí o no: el valor nunca sale de aquí."""
    return bool(os.getenv("CROMA_API_KEY", "").strip())


# --------------------------------------------------------------------------- detector local
_ANIO = r"(?:\s*(?:de|del|/)\s*(?:ano\s+)?(\d{4}|\d{2}))?"
_REGLAS: list[tuple[str, re.Pattern]] = [
    ("constitucion", re.compile(r"\bart(?:iculo|\.|s)?\s*(\d{1,3})\s+(?:de\s+)?(?:la\s+)?constitucion")),
    ("ley", re.compile(r"\bley\s+(?:n[o°]\.?\s*)?(\d{2,5})" + _ANIO)),
    ("decreto", re.compile(r"\bdecreto(?:\s+(?:ley|distrital|nacional|reglamentario))?\s+(?:n[o°]\.?\s*)?(\d{1,5})" + _ANIO)),
    ("resolucion", re.compile(r"\bresolucion\s+(?:n[o°]\.?\s*)?(\d{1,6})" + _ANIO)),
    ("acuerdo", re.compile(r"\bacuerdo(?:\s+distrital)?\s+(?:n[o°]\.?\s*)?(\d{1,4})" + _ANIO)),
    ("sentencia", re.compile(r"\b(?:sentencia\s+)?(su|t|c)\s*-\s*(\d{2,4})" + _ANIO)),
]
_FRASES: list[tuple[str, str, str]] = [        # (clave, cómo se muestra, tipo)
    ("codigo-policia", "Código de Policía", "codigo"),
    ("codigo-transito", "Código de Tránsito", "codigo"),
    ("cpaca", "Código de Procedimiento Administrativo (CPACA)", "codigo"),
    ("derecho-peticion", "Derecho de petición", "derecho"),
    ("habeas-data", "Habeas data", "derecho"),
    ("tutela", "Acción de tutela", "derecho"),
    ("constitucion", "Constitución Política de Colombia", "constitucion"),
]
_PISTAS_FRASES = {
    "codigo-policia": ["codigo de policia", "codigo nacional de policia", "codigo nacional de seguridad y convivencia"],
    "codigo-transito": ["codigo de transito", "codigo nacional de transito"],
    "cpaca": ["cpaca", "codigo de procedimiento administrativo", "codigo contencioso"],
    "derecho-peticion": ["derecho de peticion", "un derecho de peticion", "derechos de peticion"],
    "habeas-data": ["habeas data", "habeasdata"],
    "tutela": ["tutela"],
    "constitucion": ["constitucion"],
}
FUENTE_SUGERIDA = {"ley": "Función Pública", "decreto": "Función Pública", "resolucion": "Función Pública",
                   "acuerdo": "Función Pública", "constitucion": "Función Pública", "codigo": "Función Pública",
                   "derecho": "Función Pública", "sentencia": "Corte Constitucional"}


def _anio(a: str | None) -> str | None:
    if not a:
        return None
    if len(a) == 2:                        # «T-760/08»: el año corto se completa solo para mostrarlo
        return ("20" if int(a) <= 40 else "19") + a
    return a


def _norma(clave: str, nombre: str, tipo: str, numero: str | None = None, anio: str | None = None) -> dict:
    n: dict[str, Any] = {"clave": clave[:18], "nombre": nombre, "tipo": tipo, "fuente_sugerida": FUENTE_SUGERIDA[tipo],
                         "titulo_oficial": CATALOGO.get(clave)}
    if tipo == "ley" and numero in _ANIO_LEY:
        bien = _ANIO_LEY[numero]
        if anio and anio != bien:
            n["titulo_oficial"] = None
            n["nota"] = f"El año no coincide con la Ley {numero} de {bien}: confírmalo en la fuente oficial."
        else:
            n["clave"] = f"ley-{numero}-{bien}"
            n["nombre"] = f"Ley {numero} de {bien}"
            n["titulo_oficial"] = CATALOGO[n["clave"]]
    return n


def detectar(texto: str) -> list[dict]:
    """Menciones de normas en el texto (ley, decreto, sentencia, artículo de la Constitución, códigos y derechos).
    No interpreta su contenido: solo dice qué se mencionó y dónde verificarlo."""
    t = ia._norm(texto)
    halladas: list[dict] = []
    vistos: set[str] = set()
    ocupado: list[tuple[int, int]] = []

    def agregar(n: dict, ini: int = -1, fin: int = -1) -> None:
        if n["clave"] not in vistos and len(halladas) < MAX_NORMAS:
            vistos.add(n["clave"])
            halladas.append(n)
        if ini >= 0:
            ocupado.append((ini, fin))

    for tipo, rx in _REGLAS:
        for m in rx.finditer(t):
            if any(a <= m.start() < b for a, b in ocupado):
                continue
            if tipo == "constitucion":
                art = m.group(1)
                agregar(_norma(f"constitucion-{art}", f"Constitución Política, artículo {art}", tipo), m.start(), m.end())
            elif tipo == "sentencia":
                sala, num, anio = m.group(1).upper(), m.group(2), _anio(m.group(3))
                nombre = f"Sentencia {sala}-{num}" + (f" de {anio}" if anio else "")
                agregar(_norma(f"sent-{sala.lower()}-{num}-{anio or ''}".rstrip("-"), nombre, tipo), m.start(), m.end())
            else:
                num, anio = m.group(1), _anio(m.group(2))
                etiqueta = {"ley": "Ley", "decreto": "Decreto", "resolucion": "Resolución", "acuerdo": "Acuerdo"}[tipo]
                nombre = f"{etiqueta} {num}" + (f" de {anio}" if anio else "")
                agregar(_norma(f"{tipo[:3]}-{num}-{anio or ''}".rstrip("-"), nombre, tipo, num, anio), m.start(), m.end())
    for clave, nombre, tipo in _FRASES:
        if clave == "constitucion" and any(n["tipo"] == "constitucion" for n in halladas):
            continue                       # ya está el artículo
        if any(p in t for p in _PISTAS_FRASES[clave]):
            agregar(_norma(clave, nombre, tipo))
    return halladas


def nombre_de_clave(clave: str) -> str:
    """Para el panel agregado: «ley-1755-2015» → «Ley 1755 de 2015». Sin la conversación, solo la clave."""
    for c, nombre, _ in _FRASES:
        if c == clave:
            return nombre
    partes = clave.split("-")
    if partes[0] == "constitucion" and len(partes) > 1:
        return f"Constitución Política, artículo {partes[1]}"
    if partes[0] == "sent" and len(partes) >= 3:
        return f"Sentencia {partes[1].upper()}-{partes[2]}" + (f" de {partes[3]}" if len(partes) > 3 else "")
    etiqueta = {"ley": "Ley", "dec": "Decreto", "res": "Resolución", "acu": "Acuerdo"}.get(partes[0])
    if etiqueta and len(partes) >= 2:
        return f"{etiqueta} {partes[1]}" + (f" de {partes[2]}" if len(partes) > 2 else "")
    return clave


def sin_verificar(normas: list[dict], motivo: str = "sin_token") -> dict:
    """La tarjeta «Verificar con Croma» cuando no hay token o Croma no respondió: no afirma nada de la norma."""
    quien = {"sin_token": "Sin Croma: por verificar",
             "sin_respuesta": "Croma no respondió: por verificar",
             "no_encontrada": "Croma no la encontró: por verificar"}.get(motivo, "Sin Croma: por verificar")
    return {"estado": "por_verificar", "quien": quien, "normas": normas, "verificaciones": [],
            "que_decir": QUE_DECIR_MIENTRAS, "aviso": AVISO, "configurado": configurado()}


# --------------------------------------------------------------------------- con Claude y el servidor MCP de Croma
ESQUEMA_VERIFICACION = {
    "type": "object",
    "properties": {
        "verificaciones": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "norma": {"type": "string", "description": "La norma como la nombra la fuente oficial"},
                    "encontrada": {"type": "boolean", "description": "true solo si una herramienta de Croma la devolvió"},
                    "que_dice": {"type": "string", "description": "1 o 2 frases SOLO con lo que trae la fuente; vacío si no se encontró"},
                    "fuente": {"type": "string", "description": "La fuente oficial que la devolvió, p. ej. «Función Pública» o «Corte Constitucional»"},
                    "enlace": {"type": "string", "description": "El enlace oficial si la fuente lo trae; si no, vacío"},
                },
                "required": ["norma", "encontrada", "que_dice", "fuente", "enlace"],
                "additionalProperties": False,
            },
        },
        "que_decir": {"type": "string", "description": "Una frase para el ciudadano sobre la norma, entre «», solo con lo verificado"},
    },
    "required": ["verificaciones", "que_decir"],
    "additionalProperties": False,
}


def instrucciones(normas: list[dict]) -> str:
    lista = "\n".join(f"- {n['nombre']} (fuente sugerida: {n['fuente_sugerida']})" for n in normas)
    return (
        "\n\nVERIFICACIÓN DE NORMAS (obligatoria): el servidor o el ciudadano mencionan estas normas:\n" + lista + "\n"
        "Antes de responder, consulta cada una con las herramientas del servidor MCP «croma» (datos oficiales del "
        "Estado colombiano: Función Pública para leyes, decretos y la Constitución; Corte Constitucional para "
        "sentencias). En «croma.verificaciones», una entrada por norma: si una herramienta la devolvió, "
        "«encontrada» es true, «que_dice» resume en 1 o 2 frases SOLO lo que trae la fuente, «fuente» es la fuente "
        "oficial y «enlace» el enlace si viene. Si no la encontraste, «encontrada» es false y «que_dice» queda "
        "vacío. Nunca digas de memoria qué dice una norma, ni en «croma» ni en «respuesta», «pasos» o «que_decir»."
    )


def esquema_con_croma(esquema_base: dict) -> dict:
    e = json.loads(json.dumps(esquema_base))
    e["properties"]["croma"] = ESQUEMA_VERIFICACION
    e["required"] = [*e["required"], "croma"]
    return e


def llamar(prov, prompt: str, esquema: dict, max_tokens: int = 4000) -> tuple[dict | None, bool]:
    """La llamada de Amador con el servidor MCP de Croma. Devuelve (datos, croma_respondio) o (None, False) si algo
    falla: el llamador sigue sin Croma. `croma_respondio` es True solo si la respuesta trae un resultado de una
    herramienta de Croma: sin eso, nada se marca como verificado."""
    token = os.getenv("CROMA_API_KEY", "").strip()
    if not token or getattr(prov, "sin_credenciales", True):
        return None, False
    an = prov._anthropic
    try:
        # Sin `fallbacks` aquí: si Claude declina, se sigue con la llamada normal (con su propio respaldo) y la
        # norma queda «por verificar».
        resp = prov.client.beta.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=max_tokens,
            system=ia.SISTEMA,
            messages=[{"role": "user", "content": prompt}],
            output_config={"effort": config.CLAUDE_EFFORT, "format": {"type": "json_schema", "schema": esquema}},
            betas=[BETA_MCP],
            mcp_servers=[{"type": "url", "url": config.CROMA_MCP_URL, "name": SERVIDOR, "authorization_token": token}],
            tools=[{"type": "mcp_toolset", "mcp_server_name": SERVIDOR}],
        )
    except (an.AuthenticationError, an.PermissionDeniedError):
        log.warning("Claude o Croma rechazaron las credenciales; Amador sigue sin Croma")
        return None, False
    except an.APIStatusError as e:
        log.warning("La llamada con Croma respondió %s; Amador sigue sin Croma", e.status_code)
        return None, False
    except an.APIConnectionError:
        log.warning("Sin conexión para la llamada con Croma; Amador sigue sin Croma")
        return None, False
    except Exception as e:   # nunca tumbar el chat por Croma
        log.warning("Falla inesperada con Croma (%s); Amador sigue sin Croma", type(e).__name__)
        return None, False
    if resp.stop_reason in ("refusal", "max_tokens", "pause_turn"):
        log.warning("La llamada con Croma terminó con %s; Amador sigue sin Croma", resp.stop_reason)
        return None, False
    croma_respondio = any(getattr(b, "type", "") == "mcp_tool_result" and not getattr(b, "is_error", False)
                          for b in resp.content)
    texto = next((b.text for b in reversed(resp.content) if getattr(b, "type", "") == "text"), None)
    if not texto:
        return None, False
    try:
        return json.loads(texto), croma_respondio
    except json.JSONDecodeError:
        return None, False


def bloque_verificado(normas: list[dict], datos: dict | None, croma_respondio: bool) -> dict:
    """Arma el bloque «Verificado con Croma» con lo que devolvió Claude. Si Croma no respondió de verdad, o no
    encontró ninguna norma, queda «por verificar»: nunca se marca verificado algo que no vino de la fuente."""
    if not datos or not croma_respondio:
        return sin_verificar(normas, "sin_respuesta")
    vs = []
    for v in (datos.get("verificaciones") or [])[:MAX_NORMAS]:
        if not isinstance(v, dict) or not v.get("norma"):
            continue
        ok = bool(v.get("encontrada")) and bool((v.get("que_dice") or "").strip()) and bool((v.get("fuente") or "").strip())
        enlace = (v.get("enlace") or "").strip()
        vs.append({"norma": v["norma"].strip(), "encontrada": ok, "que_dice": v["que_dice"].strip() if ok else "",
                   "fuente": (v.get("fuente") or "").strip() if ok else "",
                   "enlace": enlace if ok and enlace.startswith("https://") else ""})
    halladas = [v for v in vs if v["encontrada"]]
    if not halladas:
        return sin_verificar(normas, "no_encontrada")
    fuentes = list(dict.fromkeys(v["fuente"] for v in halladas))
    que_decir = (datos.get("que_decir") or "").strip() or QUE_DECIR_MIENTRAS
    return {"estado": "verificado", "quien": "Croma · " + " y ".join(fuentes), "normas": normas, "verificaciones": vs,
            "que_decir": que_decir, "aviso": "Verificado en la fuente oficial con Croma. Lo que no se encontró sigue por verificar.",
            "configurado": True}
