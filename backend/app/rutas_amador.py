"""Amador, el embajador: el chat para situaciones difíciles de la atención.

Amador es el personaje del Portal: un embajador de Bogotá que se destaca por su servicio y «le pone amor».
Responde corto y práctico (qué hacer ya, qué decir y a dónde remitir), siempre anclado en un protocolo
oficial del Manual de Servicio a la Ciudadanía v3 (`data/casos_protocolos.json`), y lo cita.

- Con Claude cuando hay credenciales (la misma llamada con salida estructurada de `ia.py`). Sin clave, o si la
  IA falla, responde el motor local con la tarjeta del protocolo más cercano. La respuesta dice quién respondió.
- Riesgo: si la persona servidora muestra estrés o ansiedad, ofrece Respira; si hay una emergencia, la línea 123.
  Esta detección corre SIEMPRE con reglas locales, haya o no IA: es la red de seguridad.
- Normas: si el mensaje menciona una ley, un decreto o una sentencia, Amador no la afirma de memoria. Con el token
  de Croma, la llamada a Claude lleva el servidor MCP de Croma y verifica la norma en la fuente oficial; sin token,
  la app muestra la tarjeta «Verificar con Croma» (ver `croma.py`).
- Privacidad: la conversación NO se guarda. El navegador manda el historial en cada turno y el servidor solo
  suma, sin persona y sin texto, cuántas veces se consultó cada protocolo por entidad y por mes. La entidad lo
  ve solo si el grupo llega a un mínimo (como Respira).
"""
from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, Integer, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from . import croma, ia, practica
from .contenidos import casos, casos_por_id
from .db import Base, get_db
from .modelos import Cuidador, Entidad

router = APIRouter(tags=["Amador"])

MINIMO_GRUPO = 5          # por debajo de 5 consultas en un mes, el supervisor ve «menos de 5»
MAX_MENSAJES = 12          # el historial que manda el navegador (6 idas y vueltas)

SALUDO = ("¡Hola! Soy Amador, embajador de Bogotá. Cuéntame qué te está pasando en la atención y te digo, "
          "con el Manual de Servicio, qué hacer ya, qué decir y a dónde remitir.")
SUGERIDAS = [
    "Un ciudadano me grita por teléfono",
    "Llegó una persona mayor sin documento",
    "Una señora se puso a llorar y no puedo calmarla",
    "Estoy muy estresado y no aguanto más",
    "El ciudadano dice que por la Ley 1755 le tengo que responder ya",
]
AVISO = ("Amador orienta con el Manual de Servicio a la Ciudadanía v3; no reemplaza a tu líder de punto ni a un "
         "profesional. La conversación no se guarda.")


# --------------------------------------------------------------------------- tabla agregada (sin persona ni texto)
class TemaAmador(Base):
    """Contador agregado: entidad + mes + protocolo consultado. Sin `cuidador_id`, sin hora y sin texto."""
    __tablename__ = "tema_amador"
    __table_args__ = (UniqueConstraint("entidad_id", "periodo", "caso_id", "es_ejemplo"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entidad_id: Mapped[str] = mapped_column(String(90))
    periodo: Mapped[str] = mapped_column(String(7))          # "2026-12": el mes, nunca el día
    caso_id: Mapped[str] = mapped_column(String(20))
    veces: Mapped[int] = mapped_column(Integer, default=0)
    es_ejemplo: Mapped[bool] = mapped_column(Boolean, default=False)


def _sumar_tema(db: Session, entidad_id: str, caso_id: str) -> None:
    periodo = date.today().strftime("%Y-%m")
    fila = db.execute(select(TemaAmador).where(TemaAmador.entidad_id == entidad_id, TemaAmador.periodo == periodo,
                                               TemaAmador.caso_id == caso_id, TemaAmador.es_ejemplo.is_(False))).scalar()
    if fila is None:
        fila = TemaAmador(entidad_id=entidad_id, periodo=periodo, caso_id=caso_id, veces=0, es_ejemplo=False)
        db.add(fila)
    fila.veces = (fila.veces or 0) + 1


# --------------------------------------------------------------------------- qué protocolo aplica
# Pistas por palabras (sin tildes) → caso del Manual v3. Van en orden: la primera que coincide gana.
PISTAS: list[tuple[str, list[str]]] = [
    ("C3-2.9", ["desmay", "no respira", "convuls", "infarto", "inconsciente", "se cayo al piso", "ataque al corazon", "le dio algo"]),
    ("C3-2.8", ["fallec", "murio", "se murio", "muerto", "sin signos vitales"]),
    ("C3-2.3", ["apagon", "evacua", "incendio", "humo", "temblor", "sismo", "alerta de seguridad", "se fue la luz"]),
    ("C3-2.1", ["violencia", "maltrat", "golpe", "abuso", "la pega", "le pega", "moretones", "violacion", "acoso"]),
    ("C3-2.6", ["estoy estresad", "no aguanto", "no puedo mas", "estoy agotad", "me siento mal", "ansiedad", "angustia",
                "me tiembla", "quiero llorar", "estoy desbordad", "estoy cansad", "me quiero ir", "me siento sol", "estresad"]),
    ("C3-2.10", ["borrach", "embriag", "tragos", "aliento a alcohol", "alicorad"]),
    ("C3-2.5", ["llor", "crisis", "panico", "desesper", "se quiere matar", "suicid", "hacerse dano", "no quiere vivir"]),
    ("C3-2.2", ["se cayo el sistema", "sistema caido", "no carga", "plataforma", "se cayo la linea", "no hay sistema", "sin sistema", "pagina no"]),
    ("C3-2.7", ["grit", "alterad", "agresiv", "insult", "groser", "amenaz", "bravo", "furios", "molest", "ofend", "desconfi", "frustrad"]),
    ("C3-1.9", ["persona mayor", "adulto mayor", "abuel", "anciano", "senor mayor", "senora mayor", "tercera edad"]),
    ("C3-1.12", ["victima", "desplaz", "conflicto armado", "conflicto"]),
    ("C3-1.8", ["migrante", "venezolan", "extranjer", "refugiad", "retornad", "permiso de proteccion", "ppt"]),
    ("C3-1.10", ["discapacidad", "silla de ruedas", "sordo", "ciego", "lengua de senas", "baston", "autis"]),
    ("C3-1.11b", ["indigena", "lengua nativa", "no habla espanol", "embera", "wayuu"]),
    ("C3-1.11a", ["afro", "raizal", "palenquer", "rrom", "gitan", "etnic"]),
    ("C3-1.14", ["persona trans", "mujer trans", "hombre trans", "lgbti", "gay", "lesbiana", "nombre identitario", "pronombre"]),
    ("C3-1.1", ["embarazad", "gestante", "lactan", "bebe", "brazos"]),
    ("C3-1.2", ["nino", "nina", "menor de edad", "adolescente"]),
    ("C3-1.3", ["habitante de calle", "vive en la calle"]),
    ("C3-1.13", ["campesin", "vereda", "rural"]),
    ("C3-1.7", ["perro", "animal de apoyo", "animal de asistencia", "mascota"]),
    ("C3-1.4", ["policia", "militar", "uniformad", "soldado"]),
    ("C3-1.5", ["veterano"]),
    ("C3-1.6", ["escolta", "proteccion personal"]),
    ("C2-01", ["feria", "supercade movil", "carpa"]),
    ("C3-1.15", ["mujer", "genero"]),
]

_ESTRES = ["estoy estresad", "estresad", "no aguanto", "no puedo mas", "ansiedad", "ansios", "angustia", "me tiembla",
           "quiero llorar", "estoy llorando", "desbordad", "agotad", "me siento mal", "no doy mas", "me bloquee", "nervios",
           "tengo miedo", "me duele el pecho"]
_EMERGENCIA = ["desmay", "no respira", "convuls", "infarto", "inconsciente", "sangr", "herid", "un arma", "con arma", "armado con", "cuchillo", "pistola",
               "incendio", "humo", "fuego", "se quiere matar", "suicid", "hacerse dano", "quitarse la vida", "amenaza de muerte",
               "me quiere pegar", "nos quiere pegar", "le esta pegando", "fallec", "murio", "sin signos vitales", "ataque al corazon"]


def _tiene(t: str, claves: list[str]) -> bool:
    return any(k in t for k in claves)


def riesgo_local(texto: str) -> str:
    """'emergencia', 'servidor' (estrés o ansiedad de quien atiende) o 'ninguno'. Corre siempre, con o sin IA."""
    t = ia._norm(texto)
    if _tiene(t, _EMERGENCIA):
        return "emergencia"
    if _tiene(t, _ESTRES):
        return "servidor"
    return "ninguno"


def caso_por_pistas(texto: str) -> dict | None:
    t = ia._norm(texto)
    por_id = casos_por_id()
    for cid, claves in PISTAS:
        if cid in por_id and _tiene(t, claves):
            return por_id[cid]
    return None


def elegir_caso(mensajes: list[dict], caso_anterior: str | None) -> dict:
    """El protocolo que aplica: por pistas en el último mensaje; si no hay, el de antes; si no, el más parecido."""
    mios = [m["texto"] for m in mensajes if m["quien"] == "yo"]
    ultimo = mios[-1] if mios else ""
    caso = caso_por_pistas(ultimo)
    if caso:
        return caso
    if caso_anterior and caso_anterior in casos_por_id():
        return casos_por_id()[caso_anterior]
    return caso_por_pistas(" ".join(mios)) or ia.caso_mas_parecido(" ".join(mios), casos())


def candidatos(caso: dict, mensajes: list[dict], n: int = 4) -> list[dict]:
    """El caso elegido y los más parecidos: Claude escoge entre estos (nunca inventa uno)."""
    texto = " ".join(m["texto"] for m in mensajes if m["quien"] == "yo")
    s = ia._palabras(texto)
    resto = sorted((c for c in casos() if c["id"] != caso["id"]),
                   key=lambda c: -len(s & ia._palabras(c["caso_resumen"] + " " + c["canal_o_poblacion"] + " " + c["protocolo"])))
    return [caso] + resto[: n - 1]


def nombre_protocolo(caso: dict) -> str:
    """«Protocolo 1.12 · Víctimas del conflicto armado»."""
    num, _, resto = caso["protocolo"].partition(" ")
    return f"Protocolo {num} · {resto}" if resto else f"Protocolo {caso['protocolo']}"


# --------------------------------------------------------------------------- motor local (sin clave)
_DECIR = {
    "socioemocional": "«Entiendo que esto le tiene así. Estoy aquí para ayudarle y vamos a resolverlo paso a paso.»",
    "tecnica": "«Le explico con calma lo que sigue y lo que necesita. Si algo no queda claro, me pregunta.»",
    "estrategica": "«Ya mismo organizo cómo le vamos a atender. Le voy contando cada paso.»",
}
_DECIR_CASO = {
    "C3-2.7": "«Entiendo su molestia y quiero ayudarle. Para hacerlo bien necesito que hablemos con calma; ¿me cuenta qué necesita?»",
    "C3-2.5": "«Aquí estoy con usted. Tómese su tiempo; respiremos juntos un momento.»",
    "C3-2.6": "Dile a tu compañero o a tu líder: «Necesito un minuto, ¿me cubres?». Pedirlo también es parte del protocolo.",
    "C3-1.9": "«Con gusto le atiendo. Vamos con calma; ¿me cuenta qué trámite necesita?»",
    "C3-2.9": "«Ya pedí ayuda. Quédese aquí conmigo.» (Y llama al 123.)",
}
_REMITIR = {
    "emergencia": "Llama ya a la línea 123 (emergencias) y avisa a tu líder de punto y a seguridad.",
    "C3-2.6": "Si el malestar sigue, habla con tu líder o con el equipo de Seguridad y Salud en el Trabajo de tu entidad.",
}
_REMITIR_BASE = ("Si no se resuelve en tu punto, escala a tu líder de punto. Si hay riesgo para la vida o violencia, "
                 "llama al 123.")


def respuesta_local(caso: dict, riesgo: str, seguimiento: bool) -> dict:
    nombre = nombre_protocolo(caso)
    if riesgo == "emergencia":
        abre = f"Primero la vida: si hay riesgo, llama ya al 123. Mientras llega la ayuda, aplica el {nombre}."
    elif caso["id"] == "C3-2.6":
        abre = f"Gracias por contármelo: también te cuidamos a ti. Para esto está el {nombre}."
    elif seguimiento:
        abre = f"Seguimos con el {nombre}. Esto es lo que te sirve ahora:"
    else:
        abre = f"Respira, esto tiene manejo. Aquí aplica el {nombre}."
    if riesgo == "servidor" and caso["id"] != "C3-2.6":
        abre += " Y si te está afectando a ti, tómate un minuto con Respira."
    return {
        "respuesta": abre,
        "pasos": caso["que_hace_bien_el_servidor"][:3],
        "que_decir": _DECIR_CASO.get(caso["id"], _DECIR.get(caso["habilidad"], _DECIR["tecnica"])),
        "evitar": caso["errores_a_evitar"][:2],
        "remitir": _REMITIR["emergencia"] if riesgo == "emergencia" else _REMITIR.get(caso["id"], _REMITIR_BASE),
    }


# --------------------------------------------------------------------------- con Claude
ESQUEMA_AMADOR = {
    "type": "object",
    "properties": {
        "caso_id": {"type": "string", "description": "Id del protocolo que aplica, uno de los candidatos"},
        "respuesta": {"type": "string", "description": "1 o 2 frases cálidas y directas, de tú, al servidor"},
        "pasos": {"type": "array", "items": {"type": "string"}, "description": "2 o 3 pasos cortos en imperativo: qué hacer ya"},
        "que_decir": {"type": "string", "description": "Una frase que el servidor puede decirle a la persona, entre «»"},
        "evitar": {"type": "array", "items": {"type": "string"}, "description": "1 o 2 cosas que no hacer, de los errores a evitar"},
        "remitir": {"type": "string", "description": "A dónde escalar o remitir, solo con lo que dice el protocolo; si no lo dice, al líder de punto"},
        "riesgo": {"type": "string", "enum": ["ninguno", "servidor", "emergencia"]},
    },
    "required": ["caso_id", "respuesta", "pasos", "que_decir", "evitar", "remitir", "riesgo"],
    "additionalProperties": False,
}


def _ficha(c: dict) -> str:
    return (f"[{c['id']}] {c['protocolo']} ({c['canal_o_poblacion']}; {c['fuente']})\n"
            f"Caso: {c['caso_resumen']}\nLo que hace bien el servidor:\n"
            + "\n".join(f"- {x}" for x in c["que_hace_bien_el_servidor"])
            + "\nErrores a evitar:\n" + "\n".join(f"- {x}" for x in c["errores_a_evitar"]))


def respuesta_claude(prov, caso: dict, mensajes: list[dict], normas: list[dict] | None = None) -> dict | None:
    """Con `normas` y token de Croma, la misma llamada lleva el servidor MCP de Croma y la respuesta trae «croma»
    (el bloque ya validado). Si esa llamada falla, se repite sin Croma y la norma queda por verificar."""
    cands = candidatos(caso, mensajes)
    charla = "\n".join(f"{'SERVIDOR' if m['quien'] == 'yo' else 'AMADOR'}: {m['texto']}" for m in mensajes)
    prompt = (
        "Eres AMADOR, el embajador de los Cuidadores de la Confianza de Bogotá: un servidor público con mucha "
        "experiencia que le pone amor al servicio. Un compañero te escribe EN MEDIO de una atención difícil y "
        "necesita ayuda ya. Respóndele corto y práctico, de tú, en español de Colombia: qué hacer ya, qué decir y a "
        "dónde remitir.\n"
        "- Usa SOLO el protocolo oficial que aplique, de los candidatos de abajo; pon su id en «caso_id». No inventes "
        "normas, trámites, teléfonos, entidades ni cifras. La única línea que puedes nombrar es la 123 (emergencias).\n"
        "- «riesgo»: «emergencia» si hay riesgo para la vida o la integridad de alguien; «servidor» si quien te "
        "escribe muestra estrés, ansiedad o que está desbordado; si no, «ninguno».\n"
        "- No pidas ni repitas nombres, documentos ni datos de la persona ciudadana.\n"
        "- Si alguien menciona una ley, un decreto o una sentencia, no digas qué dice de memoria: sin verificarla en la "
        "fuente oficial, solo recomienda verificarla antes de afirmar nada.\n\n"
        "PROTOCOLOS CANDIDATOS (Manual de Servicio a la Ciudadanía v3):\n\n"
        + "\n\n".join(_ficha(c) for c in cands)
        + f"\n\nCONVERSACIÓN:\n{charla}"
    )
    bloque = None
    r = None
    if normas and croma.configurado():
        datos, respondio = croma.llamar(prov, prompt + croma.instrucciones(normas), croma.esquema_con_croma(ESQUEMA_AMADOR), 4000)
        if datos and datos.get("respuesta") and datos.get("pasos"):
            r = datos
            bloque = croma.bloque_verificado(normas, datos.pop("croma", None), respondio)
    if r is None:
        r = prov._json(prompt, ESQUEMA_AMADOR, 1500)
    if not r or not r.get("respuesta") or not r.get("pasos"):
        return None
    if normas:
        r["croma"] = bloque or croma.sin_verificar(normas, "sin_respuesta" if croma.configurado() else "sin_token")
    ids = {c["id"] for c in cands}
    if r.get("caso_id") not in ids:
        r["caso_id"] = caso["id"]          # nunca un protocolo inventado
    if r.get("riesgo") not in ("ninguno", "servidor", "emergencia"):
        r["riesgo"] = "ninguno"
    r["pasos"] = [p for p in r["pasos"] if p][:3]
    r["evitar"] = [p for p in r.get("evitar", []) if p][:2]
    return r


# --------------------------------------------------------------------------- respuesta completa
_ORDEN = {"ninguno": 0, "servidor": 1, "emergencia": 2}


def responder(mensajes: list[dict], caso_anterior: str | None) -> dict:
    caso = elegir_caso(mensajes, caso_anterior)
    ultimo = next((m["texto"] for m in reversed(mensajes) if m["quien"] == "yo"), "")
    riesgo = riesgo_local(ultimo)
    normas = croma.detectar(ultimo)
    if normas and not caso_por_pistas(ultimo) and not caso_anterior:
        # Solo la mención de una norma (p. ej. «por la Ley 1755 me tiene que responder ya»): el protocolo que aplica
        # mientras se verifica es el de la persona que presiona o está molesta. [Supuesto: validar con la Secretaría.]
        caso = casos_por_id().get("C3-2.7", caso)
    seguimiento = sum(1 for m in mensajes if m["quien"] == "yo") > 1 and caso["id"] == caso_anterior
    prov = ia.proveedor()
    r, origen = None, "ejemplo"
    if isinstance(prov, ia.ClaudeProveedor) and not prov.sin_credenciales:
        r = respuesta_claude(prov, caso, mensajes, normas)
        if r:
            origen = "claude"
            caso = casos_por_id()[r.pop("caso_id")]
            if _ORDEN[r["riesgo"]] > _ORDEN[riesgo]:
                riesgo = r["riesgo"]          # la regla local nunca baja el riesgo; Claude puede subirlo
            r.pop("riesgo", None)
    if r is None:
        r = respuesta_local(caso, riesgo, seguimiento)
        if normas:
            nombres = " y ".join(n["nombre"] for n in normas[:2])
            r["respuesta"] = (f"Mencionó {nombres}. No le afirmes qué dice sin verificarla en la fuente oficial: "
                              "dile que la vas a verificar y sigue con la atención. " + r["respuesta"])
            r["croma"] = croma.sin_verificar(normas, "sin_token" if not croma.configurado() else "sin_respuesta")
    bloque_croma = r.pop("croma", None)
    if riesgo == "emergencia" and "123" not in r["remitir"]:
        r["remitir"] = _REMITIR["emergencia"] + " " + r["remitir"]
    return {
        **r,
        "protocolo": {"caso_id": caso["id"], "nombre": nombre_protocolo(caso), "fuente": caso["fuente"],
                      "guia": f"#/guias/{caso['id']}"},
        "riesgo": riesgo,
        "ofrecer_respira": riesgo == "servidor" or caso["id"] == "C3-2.6",
        "emergencia_123": riesgo == "emergencia",
        "proveedor": origen,
        "quien_respondio": "Claude (IA) con el Manual v3" if origen == "claude" else "Motor local con el Manual v3 (sin IA)",
        "croma": bloque_croma,
    }


# --------------------------------------------------------------------------- rutas
def _usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


@router.get("/amador")
def amador_inicio(c: Cuidador = Depends(_usuario)):
    prov = ia.proveedor()
    con_ia = isinstance(prov, ia.ClaudeProveedor) and not prov.sin_credenciales
    return {"saludo": SALUDO, "sugeridas": SUGERIDAS, "aviso": AVISO, "proveedor": "claude" if con_ia else "ejemplo",
            "croma": con_ia and croma.configurado(),
            "privacidad": "No se guarda lo que escribes. Solo se cuenta, sin tu nombre, qué protocolo se consultó, "
                          "por entidad y por mes."}


class Mensaje(BaseModel):
    quien: Literal["yo", "amador"]
    texto: str = Field(min_length=1, max_length=1500)


class PedirAmador(BaseModel):
    mensajes: list[Mensaje] = Field(min_length=1, max_length=40)
    caso_anterior: str | None = None


@router.post("/amador/chat")
def amador_chat(body: PedirAmador, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    mensajes = [m.model_dump() for m in body.mensajes][-MAX_MENSAJES:]
    if not mensajes or mensajes[-1]["quien"] != "yo" or len(mensajes[-1]["texto"].strip()) < 3:
        raise HTTPException(422, "Cuéntale a Amador qué está pasando (el último mensaje es tuyo).")
    res = responder(mensajes, body.caso_anterior)
    if res["protocolo"]["caso_id"] != body.caso_anterior and c.entidad_id:
        _sumar_tema(db, c.entidad_id, res["protocolo"]["caso_id"])   # tema agregado: sin persona y sin texto
    if res.get("croma") and c.entidad_id:
        for n in res["croma"]["normas"]:
            _sumar_tema(db, c.entidad_id, "N:" + n["clave"])          # qué norma se mencionó, agregado; sin texto
    practica.registrar_uso(db, c.id, "amador")                       # uso activo (CC-04), como la ayuda en caliente
    db.commit()
    return res


@router.get("/amador/temas")
def amador_temas(entidad: str | None = None, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    """Para el supervisor: qué protocolos se consultan, agregado por entidad y mes. Grupos chicos, ocultos."""
    if c.rol not in ("enlace", "secretaria"):
        raise HTTPException(403, "Esta vista no es para tu rol.")
    if c.rol == "enlace":
        entidad = c.entidad_id
    q = select(TemaAmador)
    if entidad:
        q = q.where(TemaAmador.entidad_id == entidad)
    cuenta: dict[str, int] = {}
    for (f,) in db.execute(q):
        cuenta[f.caso_id] = cuenta.get(f.caso_id, 0) + f.veces
    por_id = casos_por_id()
    def _nombre(k: str) -> str:
        if k.startswith("N:"):
            return "Norma mencionada · " + croma.nombre_de_clave(k[2:])
        return nombre_protocolo(por_id[k]) if k in por_id else k
    temas = sorted(({"caso_id": k, "protocolo": _nombre(k),
                     "veces": v if v >= MINIMO_GRUPO else None} for k, v in cuenta.items()),
                   key=lambda x: -(cuenta[x["caso_id"]]))
    nombre = None
    if entidad:
        e = db.get(Entidad, entidad)
        nombre = e.nombre if e else entidad
    return {"entidad": nombre or "Distrito", "minimo_grupo": MINIMO_GRUPO, "temas": temas,
            "nota": f"Sin nombres ni textos. Con menos de {MINIMO_GRUPO} consultas, el tema aparece como «menos de "
                    f"{MINIMO_GRUPO}»."}
