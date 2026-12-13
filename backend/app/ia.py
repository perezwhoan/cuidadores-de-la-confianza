"""Proveedor de IA intercambiable.

- ClaudeProveedor: SDK oficial de Anthropic (créditos del evento). En Azure, el mismo
  código corre contra Claude en Azure AI Foundry cambiando el cliente por AnthropicFoundry.
- EjemploProveedor: sin red. Arma escenarios y califica con la rúbrica del Manual de forma
  determinista. Sirve de respaldo si no hay clave o si la IA falla, para que el demo nunca se caiga.

La IA nunca inventa el protocolo: siempre parte de un caso oficial del Manual v3 (con su
rúbrica) y del paquete público de la entidad. La rúbrica es la misma para todas las entidades,
así que los puntajes se pueden comparar.
"""
from __future__ import annotations

import json
import logging
import random
import re
import unicodedata
from typing import Any

from . import config

log = logging.getLogger("cuidadores.ia")

# --------------------------------------------------------------------------- esquemas (JSON Schema)
ESQUEMA_ESCENARIO = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string"},
        "situacion": {"type": "string", "description": "2 a 4 frases, en segunda persona: lo que pasa frente al servidor"},
        "lo_que_dice": {"type": "string", "description": "Lo que dice la persona ciudadana, entre comillas, una o dos frases"},
        "pregunta": {"type": "string"},
    },
    "required": ["titulo", "situacion", "lo_que_dice", "pregunta"],
    "additionalProperties": False,
}

ESQUEMA_EVALUACION = {
    "type": "object",
    "properties": {
        "criterios": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "criterio": {"type": "string"},
                    "cumple": {"type": "boolean"},
                    "comentario": {"type": "string"},
                },
                "required": ["criterio", "cumple", "comentario"],
                "additionalProperties": False,
            },
        },
        "errores_detectados": {"type": "array", "items": {"type": "string"}},
        "retro": {"type": "string", "description": "2 o 3 frases cálidas y concretas, en segunda persona"},
    },
    "required": ["criterios", "errores_detectados", "retro"],
    "additionalProperties": False,
}

ESQUEMA_AYUDA = {
    "type": "object",
    "properties": {
        "pasos": {"type": "array", "items": {"type": "string"}},
        "que_no_hacer": {"type": "array", "items": {"type": "string"}},
        "cuando_escalar": {"type": "string"},
    },
    "required": ["pasos", "que_no_hacer", "cuando_escalar"],
    "additionalProperties": False,
}

ESQUEMA_REPORTE = {
    "type": "object",
    "properties": {
        "tipo": {"type": "string", "enum": ["tecnico", "humano"]},
        "habilidad": {"type": "string", "enum": ["tecnica", "socioemocional", "estrategica"]},
        "resumen": {"type": "string"},
    },
    "required": ["tipo", "habilidad", "resumen"],
    "additionalProperties": False,
}

SISTEMA = (
    "Eres el entrenador de práctica de «Cuidadores de la Confianza», la estrategia de la Secretaría "
    "General de la Alcaldía de Bogotá que entrena a servidores y contratistas que atienden a la ciudadanía. "
    "Hablas en español de Colombia, claro, cálido y respetuoso. Te basas SOLO en el caso oficial del "
    "Manual de Servicio a la Ciudadanía v3 y en el contexto público de la entidad que se te entregan; "
    "no inventas normas, trámites, cifras ni nombres de funcionarios. Las personas de los escenarios son "
    "ficticias. Nunca pides ni usas datos personales reales."
)


# --------------------------------------------------------------------------- utilidades
def _norm(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


_STOP = set("de la el los las un una y o a en con por para que se su sus al del lo le les es no si mas muy ya como pero".split())


def _palabras(t: str) -> set[str]:
    return {w for w in re.findall(r"[a-zñ]{4,}", _norm(t)) if w not in _STOP}


def _contexto_entidad(paquete: dict | None) -> str:
    if not paquete:
        return "Entidad sin paquete propio: usa solo el caso."
    partes = [f"Entidad: {paquete['nombre']}. Misión (resumen público): {paquete['mision']}"]
    if paquete.get("tramites_frecuentes"):
        partes.append("Trámites y servicios frecuentes: " + "; ".join(paquete["tramites_frecuentes"]))
    if paquete.get("situaciones_frecuentes"):
        partes.append("Situaciones frecuentes en la atención: " + "; ".join(paquete["situaciones_frecuentes"]))
    if paquete.get("tono"):
        partes.append("Cómo suele llegar la gente: " + paquete["tono"])
    return "\n".join(partes)


# --------------------------------------------------------------------------- proveedor de ejemplo (sin red)
class EjemploProveedor:
    nombre = "ejemplo"
    ultimo_origen = "ejemplo"

    def escenario(self, caso: dict, paquete: dict | None, canal: str) -> dict:
        # Sin IA: el caso del Manual tal cual (no se mezcla con la entidad para no forzarlo).
        dice = {"socioemocional": "«No aguanto más, necesito que alguien me ayude.»",
                "tecnica": "«¿Qué tengo que hacer exactamente? Nadie me explica.»",
                "estrategica": "«¿Y ahora qué va a pasar con todos nosotros?»"}.get(caso["habilidad"], "«Necesito ayuda, por favor.»")
        donde = {"telefonico": "Te tocó por la línea telefónica", "virtual": "Te tocó por el canal virtual",
                 "calle": "Te tocó en territorio", "presencial": "Te tocó en tu punto de atención"}.get(canal, "Te tocó a ti")
        return {
            "titulo": caso["protocolo"].split(" ", 1)[-1][:80],
            "situacion": caso["caso_resumen"],
            "lo_que_dice": dice,
            "pregunta": f"{donde}. ¿Qué haces, paso a paso?",
        }

    def evaluar(self, caso: dict, escenario: dict, respuesta: str) -> dict:
        r = _palabras(respuesta)
        criterios = []
        for c in caso["que_hace_bien_el_servidor"]:
            clave = _palabras(c)
            coincide = len(clave & r) >= max(1, min(2, len(clave) // 4))
            criterios.append({"criterio": c, "cumple": coincide,
                              "comentario": "Lo mencionas." if coincide else "No aparece en tu respuesta."})
        errores = [e for e in caso["errores_a_evitar"] if len(_palabras(e) & r) >= 3]
        ok = sum(c["cumple"] for c in criterios)
        retro = (f"Cubriste {ok} de {len(criterios)} pautas del protocolo. "
                 + ("Vas muy bien. " if ok >= len(criterios) * 0.75 else "Repasa las pautas que faltan en la guía visual. ")
                 + "Recuerda: escucha activa y lenguaje claro en cada paso.")
        return {"criterios": criterios, "errores_detectados": errores, "retro": retro}

    def ayuda(self, situacion: str, caso: dict) -> dict:
        return {"pasos": caso["que_hace_bien_el_servidor"][:5],
                "que_no_hacer": caso["errores_a_evitar"][:4],
                "cuando_escalar": "Si hay riesgo para la vida, violencia o la persona no se calma, pide apoyo a tu líder de punto o a seguridad."}

    def clasificar_reporte(self, texto: str) -> dict:
        t = _norm(texto)
        tecnico = any(p in t for p in ["boton", "plataforma", "sistema", "pagina", "carga", "link", "enlace", "formulario", "app", "caido", "error"])
        if any(p in t for p in ["grit", "agresiv", "llor", "crisis", "molest", "amenaz"]):
            hab = "socioemocional"
        elif any(p in t for p in ["fila", "llegaron", "decid", "turno", "cupo"]):
            hab = "estrategica"
        else:
            hab = "tecnica"
        return {"tipo": "tecnico" if tecnico else "humano", "habilidad": hab, "resumen": texto[:140]}


# --------------------------------------------------------------------------- Claude
class ClaudeProveedor:
    nombre = "claude"

    def __init__(self) -> None:
        import anthropic  # SDK oficial
        self._anthropic = anthropic
        # Credenciales: ANTHROPIC_API_KEY o `ant auth login`. Pocos reintentos: si falla, el demo sigue con el respaldo.
        self.client = anthropic.Anthropic(max_retries=1, timeout=60)
        self.respaldo = EjemploProveedor()
        self.sin_credenciales = False
        self.ultimo_origen = "claude"   # "claude" o "ejemplo": quién produjo la última respuesta

    def _json(self, prompt: str, esquema: dict, max_tokens: int = 4000) -> dict | None:
        """Una llamada con salida estructurada. Devuelve None si algo falla (el llamador usa el respaldo)."""
        self.ultimo_origen = "ejemplo"
        if self.sin_credenciales:
            return None
        kwargs: dict[str, Any] = dict(
            model=config.CLAUDE_MODEL,
            max_tokens=max_tokens,
            system=SISTEMA,
            messages=[{"role": "user", "content": prompt}],
            output_config={"effort": config.CLAUDE_EFFORT,
                           "format": {"type": "json_schema", "schema": esquema}},
        )
        try:
            try:
                # Respaldo del servidor si el modelo declina (beta de fallbacks).
                resp = self.client.beta.messages.create(betas=["server-side-fallback-2026-07-01"],
                                                        fallbacks="default", **kwargs)
            except TypeError as e:
                if "authentication" in str(e).lower():
                    raise
                resp = self.client.messages.create(**kwargs)   # SDK sin el parámetro de fallbacks
        except TypeError as e:
            # El SDK no encontró ninguna credencial (ni ANTHROPIC_API_KEY ni `ant auth login`).
            log.warning("Sin credenciales para Claude (%s); el resto de la sesión usa el respaldo", e)
            self.sin_credenciales = True
            return None
        except (self._anthropic.AuthenticationError, self._anthropic.PermissionDeniedError):
            log.warning("Sin credenciales válidas para Claude; el resto de la sesión usa el respaldo")
            self.sin_credenciales = True
            return None
        except self._anthropic.APIStatusError as e:
            log.warning("Claude respondió %s: %s", e.status_code, e.message)
            return None
        except self._anthropic.APIConnectionError:
            log.warning("Sin conexión con la API de Claude; se usa el respaldo")
            return None
        except Exception as e:   # nunca tumbar el demo por la IA
            log.warning("Falla inesperada de la IA (%s); se usa el respaldo", e)
            return None
        if resp.stop_reason in ("refusal", "max_tokens"):
            log.warning("Claude terminó con %s; se usa el respaldo", resp.stop_reason)
            return None
        texto = next((b.text for b in resp.content if getattr(b, "type", "") == "text"), None)
        if not texto:
            return None
        try:
            datos = json.loads(texto)
        except json.JSONDecodeError:
            return None
        self.ultimo_origen = "claude"
        return datos

    def escenario(self, caso: dict, paquete: dict | None, canal: str) -> dict:
        prompt = (
            "Crea un escenario de práctica corto (se lee en 30 segundos) para un servidor que atiende "
            f"por el canal «{canal}».\n\n"
            f"CASO OFICIAL DEL MANUAL v3 ({caso['protocolo']}, {caso['fuente']}):\n{caso['caso_resumen']}\n\n"
            f"CONTEXTO PÚBLICO DE LA ENTIDAD:\n{_contexto_entidad(paquete)}\n\n"
            "Adapta el caso a la entidad y al canal sin cambiar lo que pone a prueba el protocolo. "
            "La situación va en segunda persona («Te llega…»). Termina con una pregunta abierta: qué haces."
        )
        return self._json(prompt, ESQUEMA_ESCENARIO, 2000) or self.respaldo.escenario(caso, paquete, canal)

    def evaluar(self, caso: dict, escenario: dict, respuesta: str) -> dict:
        pautas = "\n".join(f"- {c}" for c in caso["que_hace_bien_el_servidor"])
        errores = "\n".join(f"- {e}" for e in caso["errores_a_evitar"])
        prompt = (
            "Califica la respuesta del servidor con la rúbrica oficial. Un criterio por cada pauta, en el mismo "
            "orden y con el mismo texto. «cumple» es verdadero si la respuesta lo hace o lo dice con claridad, "
            "aunque use otras palabras. En «errores_detectados» pon solo errores de la lista que la respuesta "
            "comete. La retroalimentación es breve, cálida y concreta: qué hizo bien y qué le falta.\n\n"
            f"ESCENARIO: {escenario.get('situacion', '')} {escenario.get('lo_que_dice', '')}\n\n"
            f"PAUTAS DEL PROTOCOLO ({caso['protocolo']}):\n{pautas}\n\nERRORES A EVITAR:\n{errores}\n\n"
            f"RESPUESTA DEL SERVIDOR:\n{respuesta}"
        )
        res = self._json(prompt, ESQUEMA_EVALUACION, 3000)
        if not res or len(res.get("criterios", [])) != len(caso["que_hace_bien_el_servidor"]):
            self.ultimo_origen = "ejemplo"
            return self.respaldo.evaluar(caso, escenario, respuesta)
        return res

    def ayuda(self, situacion: str, caso: dict) -> dict:
        prompt = (
            "Un servidor está atendiendo AHORA y necesita una tarjeta de decisión: máximo 5 pasos cortos, "
            "en imperativo, basados solo en el protocolo; máximo 3 cosas que no hacer; y cuándo escalar.\n\n"
            f"SITUACIÓN QUE DESCRIBE: {situacion}\n\nPROTOCOLO ({caso['protocolo']}, {caso['fuente']}):\n"
            + "\n".join(f"- {c}" for c in caso["que_hace_bien_el_servidor"])
            + "\nNO HACER:\n" + "\n".join(f"- {e}" for e in caso["errores_a_evitar"])
        )
        return self._json(prompt, ESQUEMA_AYUDA, 1500) or self.respaldo.ayuda(situacion, caso)

    def clasificar_reporte(self, texto: str) -> dict:
        prompt = ("Clasifica este reporte de un servidor. «tecnico» si es una falla de una plataforma, un formulario "
                  "o un trámite; «humano» si es una situación de atención. Indica qué habilidad pone a prueba y "
                  "resúmelo en una frase SIN datos personales.\n\nREPORTE: " + texto)
        return self._json(prompt, ESQUEMA_REPORTE, 800) or self.respaldo.clasificar_reporte(texto)


# --------------------------------------------------------------------------- selección
_proveedor = None


def proveedor():
    global _proveedor
    if _proveedor is None:
        if config.PROVEEDOR_IA == "claude":
            try:
                _proveedor = ClaudeProveedor()
            except Exception as e:  # sin SDK o sin credenciales
                log.warning("No se pudo iniciar Claude (%s); se usa el proveedor de ejemplo", e)
                _proveedor = EjemploProveedor()
        else:
            # "azure": en producción, Claude en Azure AI Foundry con AnthropicFoundry (ver arquitectura).
            _proveedor = EjemploProveedor()
    return _proveedor


def caso_mas_parecido(situacion: str, casos: list[dict]) -> dict:
    s = _palabras(situacion)
    def score(c: dict) -> int:
        return len(s & _palabras(c["caso_resumen"] + " " + c["canal_o_poblacion"] + " " + c["protocolo"]))
    return max(casos, key=score)
