"""IA de la ronda 1 (frente «ia»):

1. Práctica conversacional: la persona ciudadana simulada reacciona a lo que dice el servidor en 2 o 3 turnos
   y al final se califica toda la conversación con la rúbrica del caso oficial del Manual v3.
2. Asistente para que la entidad diseñe su sesión de entrenamiento a partir del núcleo común.
3. Banco de retos («me pasó esto») agrupado en temas para la Secretaría.

Con Claude cuando hay credenciales (misma llamada con salida estructurada y respaldo del servidor de `ia.py`).
Sin clave, o si la IA falla, todo sale de reglas sencillas sobre los casos oficiales: el demo nunca se cae.
La IA nunca inventa protocolos: los casos, los pasos y los indicadores salen de los datos del prototipo.
"""
from __future__ import annotations

import random
import re
from collections import Counter

from . import ia
from .contenidos import HABILIDADES, casos, casos_para, casos_por_id

# --------------------------------------------------------------------------- utilidades
TURNOS_MAX = 3          # turnos del servidor
TURNOS_MIN = 2          # desde aquí puede terminar y calificar
ANIMOS = ["Muy alterada", "Molesta", "Inquieta", "Más tranquila", "Tranquila"]   # 0 … 4 («la persona»)
_ANIMO_CLAUDE = ["muy_alterada", "molesta", "inquieta", "mas_tranquila", "tranquila"]
LO = {"tecnica": "lo técnico", "socioemocional": "lo socioemocional", "estrategica": "lo estratégico"}


def _claude() -> "ia.ClaudeProveedor | None":
    prov = ia.proveedor()
    return prov if isinstance(prov, ia.ClaudeProveedor) and not prov.sin_credenciales else None


def _tiene(t: str, claves: list[str]) -> bool:
    return any(k in t for k in claves)


def _pautas_cubiertas(caso: dict, texto: str) -> set[int]:
    """Mismo criterio que el calificador local (`EjemploProveedor.evaluar`)."""
    r = ia._palabras(texto)
    out = set()
    for i, c in enumerate(caso["que_hace_bien_el_servidor"]):
        clave = ia._palabras(c)
        if len(clave & r) >= max(1, min(2, len(clave) // 4)):
            out.add(i)
    return out


# =========================================================================== 1. práctica conversacional
def animo_inicial(caso: dict) -> int:
    return 1 if caso["habilidad"] == "socioemocional" else 2


_ESCUCHA = ["entiendo", "comprendo", "lamento", "siento mucho", "que pena", "escucho", "tranquil", "con gusto",
            "le ayudo", "te ayudo", "la ayudo", "lo ayudo", "vamos a", "cuenteme", "cuentame", "tiene razon", "tienes razon",
            "gracias por", "disculpe", "disculpa", "perdon", "mi nombre es", "buenos dias", "buenas tardes", "bienvenid",
            "acompano", "aqui estoy", "no se preocupe", "no te preocupes", "respiremos", "su situacion", "lo que me cuenta"]
_CLARO = ["primero", "luego", "despues", "paso", "le explico", "te explico", "le indico", "le confirmo", "le doy",
          "te doy", "hoy mismo", "ahora mismo", "el siguiente", "lo que vamos a hacer", "necesita", "necesitas",
          "puede", "puedes", "turno", "le muestro", "le acompano", "la remito", "lo remito", "le comunico"]
_MALO = ["no es mi problema", "no puedo hacer nada", "calmese", "calmate", "no me grite", "no grite", "eso no es aqui",
         "vuelva manana", "vuelva otro dia", "yo no se", "ni idea", "es su culpa", "lea la pagina", "busque en internet",
         "no hay nada que hacer", "son las reglas", "no es conmigo", "haga la fila", "no tengo tiempo", "deje de"]

_PREGUNTAS = {
    "tecnica": ["¿Y entonces qué tengo que hacer exactamente?", "¿Y eso me lo resuelven hoy o me toca volver?",
                "¿Qué necesito llevar o tener a la mano?"],
    "socioemocional": ["¿De verdad me va a ayudar? Porque ya no sé a quién más acudir.", "¿Y qué va a pasar ahora conmigo?",
                       "¿Me puede explicar despacio, por favor?"],
    "estrategica": ["¿Y cuánto me va a tocar esperar?", "¿Y qué pasa con toda la gente que está aquí?",
                    "¿Quién decide eso? Necesito una respuesta ya."],
}
_DICE = {
    "sube": ["Bueno… gracias por escucharme. {p}", "Está bien, así sí le entiendo. {p}", "Ah, bueno, eso me tranquiliza un poco. {p}"],
    "igual": ["Sí, pero no me queda claro. {p}", "Mmm… ¿o sea que sí me pueden ayudar? {p}", "Ajá… pero sigo sin saber qué va a pasar. {p}"],
    "baja": ["¡Siempre me dicen lo mismo y nadie me resuelve! {p}", "¿Cómo así? Yo vine fue a que me ayudaran, no a que me regañaran.",
             "No, así no. Quiero hablar con alguien que sí me ayude."],
    "cierre": ["Listo, muchas gracias. Así sí da gusto que lo atiendan a uno.", "Bueno, ya entendí. Gracias por la paciencia."],
    # último turno: la persona cierra, sin dejar preguntas abiertas
    "fin_sube": ["Bueno, así sí. Muchas gracias por la paciencia.", "Listo, ya me quedo más tranquila. Gracias."],
    "fin_igual": ["Bueno… voy a ver si con eso me alcanza.", "Está bien. Ojalá esta vez sí me resuelvan."],
    "fin_baja": ["No, así no. Me voy a quejar.", "Qué falta de respeto. Quiero hablar con alguien que sí me ayude."],
}


def _leer_turno(caso: dict, texto: str, ya_cubiertas: set[int]) -> dict:
    """Señales simples de lo que dijo el servidor en un turno."""
    t = ia._norm(texto)
    errores = [e for e in caso["errores_a_evitar"] if len(ia._palabras(e) & ia._palabras(texto)) >= 3]
    nuevas = _pautas_cubiertas(caso, texto) - ya_cubiertas
    corto = len(re.findall(r"\w+", texto)) < 7
    return {"escucha": _tiene(t, _ESCUCHA), "claro": _tiene(t, _CLARO) or bool(nuevas),
            "malo": _tiene(t, _MALO) or bool(errores), "corto": corto, "nuevas": nuevas}


def _reaccion_local(caso: dict, turnos: list[dict], animo: int, semilla: int) -> dict:
    servidor = [x["texto"] for x in turnos if x["quien"] == "servidor"]
    previas: set[int] = set()
    for s in servidor[:-1]:
        previas |= _pautas_cubiertas(caso, s)
    s = _leer_turno(caso, servidor[-1], previas)
    # si ya se sintió escuchada en un turno anterior, un paso claro basta para que se calme
    escucho_antes = any(_tiene(ia._norm(x), _ESCUCHA) for x in servidor[:-1])
    if s["malo"]:
        delta, por_que = -1, "Sintió que la regañas o que no le das salida."
    elif s["corto"]:
        delta, por_que = -1, "Tu respuesta fue muy corta: siente que no la tomas en serio."
    elif s["escucha"] and s["claro"]:
        delta, por_que = 1, "Se sintió escuchada y entendió lo que sigue."
    elif s["claro"] and (escucho_antes or len(s["nuevas"]) >= 2):
        delta, por_que = 1, ("Ya se había sentido escuchada y ahora entendió lo que sigue." if escucho_antes else
                             "Le diste pasos concretos del protocolo y eso la tranquiliza.")
    elif s["escucha"]:
        delta, por_que = 0, "Se sintió escuchada, pero todavía no sabe qué va a pasar."
    elif s["claro"]:
        delta, por_que = 0, "Entendió algo, pero siente que no la escuchaste."
    else:
        delta, por_que = -1, "No se sintió escuchada y no le quedó claro qué hacer."
    nuevo = max(0, min(4, animo + delta))
    rnd = random.Random(semilla)
    preguntas = _PREGUNTAS.get(caso["habilidad"], _PREGUNTAS["tecnica"])
    p = preguntas[(len(servidor) - 1) % len(preguntas)]
    clave = "cierre" if nuevo == 4 and delta > 0 else ("sube" if delta > 0 else "baja" if delta < 0 else "igual")
    if len(servidor) >= TURNOS_MAX and clave != "cierre":
        clave = f"fin_{clave}"
    ya_dijo = {x["texto"] for x in turnos if x["quien"] == "ciudadano"}
    opciones = [o.format(p=p).strip() for o in _DICE[clave]]
    dice = rnd.choice([o for o in opciones if o not in ya_dijo] or opciones)   # que no repita la misma frase
    return {"dice": dice, "animo": nuevo, "por_que": por_que}


ESQUEMA_CIUDADANO = {
    "type": "object",
    "properties": {
        "dice": {"type": "string", "description": "Lo que responde la persona ciudadana: 1 a 3 frases, de usted, sin comillas"},
        "animo": {"type": "string", "enum": _ANIMO_CLAUDE},
        "por_que": {"type": "string", "description": "Una frase, en segunda persona, sobre qué de lo que dijo el servidor la hizo reaccionar así"},
    },
    "required": ["dice", "animo", "por_que"],
    "additionalProperties": False,
}


def _transcripcion(turnos: list[dict]) -> str:
    return "\n".join(f"{'SERVIDOR' if x['quien'] == 'servidor' else 'PERSONA CIUDADANA'}: {x['texto']}" for x in turnos)


def reaccion_ciudadano(caso: dict, paquete: dict | None, escenario: dict, turnos: list[dict], animo: int,
                       semilla: int) -> tuple[dict, str]:
    """Lo que responde la persona simulada al último turno del servidor. Devuelve (reacción, origen)."""
    prov = _claude()
    if prov:
        prompt = (
            "Ahora interpretas a la PERSONA CIUDADANA de un ejercicio de práctica (es ficticia). Responde al último "
            "turno del servidor como lo haría esa persona, de forma realista y breve.\n"
            "- Te calmas poco a poco si el servidor te escucha (reconoce lo que sientes), usa lenguaje claro y te da "
            "un paso concreto del protocolo.\n"
            "- Insistes, dudas o te alteras más si te responde con evasivas, te regaña, usa jerga, te manda a otra "
            "parte sin orientarte o comete alguno de los errores a evitar.\n"
            "- No le enseñes al servidor qué hacer ni nombres el protocolo. No inventes normas, trámites, cifras ni "
            "nombres de funcionarios. No des datos personales.\n"
            "- Hablas en español de Colombia, de usted. En «animo» pon cómo quedas después de este turno; en "
            "«por_que», qué de lo que dijo el servidor te hizo reaccionar así (en segunda persona, dirigido al servidor).\n\n"
            f"CASO OFICIAL DEL MANUAL v3 ({caso['protocolo']}):\n{caso['caso_resumen']}\n\n"
            f"CONTEXTO PÚBLICO DE LA ENTIDAD:\n{ia._contexto_entidad(paquete)}\n\n"
            f"ESCENARIO QUE VIO EL SERVIDOR: {escenario.get('situacion', '')}\n\n"
            "LO QUE HACE BIEN EL SERVIDOR (no lo digas):\n" + "\n".join(f"- {c}" for c in caso["que_hace_bien_el_servidor"])
            + "\nERRORES A EVITAR (no los digas):\n" + "\n".join(f"- {e}" for e in caso["errores_a_evitar"])
            + f"\n\nTU ÁNIMO ANTES DE ESTE TURNO: {_ANIMO_CLAUDE[animo]}\n\nCONVERSACIÓN HASTA AHORA:\n{_transcripcion(turnos)}"
            + ("\n\nEs el ÚLTIMO turno: cierra la conversación según cómo quedaste, sin hacer preguntas nuevas."
               if sum(1 for x in turnos if x["quien"] == "servidor") >= TURNOS_MAX else "")
        )
        r = prov._json(prompt, ESQUEMA_CIUDADANO, 1500)
        if r and r.get("animo") in _ANIMO_CLAUDE and r.get("dice"):
            nuevo = _ANIMO_CLAUDE.index(r["animo"])
            nuevo = max(animo - 1, min(animo + 1, nuevo))   # cambia de a un paso: la barra se lee mejor
            return {"dice": r["dice"].strip().strip("«»\""), "animo": nuevo, "por_que": r["por_que"]}, "claude"
    return _reaccion_local(caso, turnos, animo, semilla), "ejemplo"


def evaluar_conversacion(caso: dict, escenario: dict, turnos: list[dict], animo_ini: int, animo_fin: int) -> tuple[dict, str]:
    """Califica TODA la conversación con la rúbrica del caso (mismo esquema que la práctica de un turno)."""
    servidor = "\n".join(x["texto"] for x in turnos if x["quien"] == "servidor")
    cierre = (f"La persona empezó {ANIMOS[animo_ini].lower()} y terminó {ANIMOS[animo_fin].lower()}.")
    prov = _claude()
    if prov:
        pautas = "\n".join(f"- {c}" for c in caso["que_hace_bien_el_servidor"])
        errores = "\n".join(f"- {e}" for e in caso["errores_a_evitar"])
        prompt = (
            "Califica la CONVERSACIÓN COMPLETA del servidor con la rúbrica oficial. Un criterio por cada pauta, en el "
            "mismo orden y con el mismo texto. «cumple» es verdadero si el servidor lo hace o lo dice con claridad en "
            "cualquiera de sus turnos, aunque use otras palabras. Califica solo lo que dice el SERVIDOR; lo que dice la "
            "persona ciudadana es contexto. En «errores_detectados» pon solo errores de la lista que el servidor comete. "
            "La retroalimentación es breve, cálida y concreta: qué hizo bien, qué le falta y cómo reaccionó la persona.\n\n"
            f"ESCENARIO: {escenario.get('situacion', '')} {escenario.get('lo_que_dice', '')}\n\n"
            f"PAUTAS DEL PROTOCOLO ({caso['protocolo']}):\n{pautas}\n\nERRORES A EVITAR:\n{errores}\n\n"
            f"CONVERSACIÓN:\n{_transcripcion(turnos)}\n\n{cierre}"
        )
        res = prov._json(prompt, ia.ESQUEMA_EVALUACION, 3000)
        if res and len(res.get("criterios", [])) == len(caso["que_hace_bien_el_servidor"]):
            return res, "claude"
    ev = ia.EjemploProveedor().evaluar(caso, escenario, servidor)
    consejo = ("Lograste calmarla: la escucha y el lenguaje claro funcionan." if animo_fin > animo_ini else
               "No se calmó: reconoce lo que siente antes de explicar y dale un paso concreto." if animo_fin < animo_ini else
               "Se quedó igual: combina escucha («entiendo…») con un paso concreto del protocolo.")
    ev["retro"] = f"{ev['retro']} {cierre} {consejo}"
    return ev, "ejemplo"


# =========================================================================== 2. asistente de plan de sesión
ESQUEMA_PLAN = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string"},
        "objetivo": {"type": "string", "description": "Una frase: qué va a poder hacer el equipo al terminar"},
        "duracion_min": {"type": "integer"},
        "modalidad": {"type": "string", "enum": ["presencial", "en_vivo", "curso"]},
        "lugar": {"type": "string", "description": "Dónde, según lo que contó el enlace; si no lo dijo, «[por definir]»"},
        "actividades": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "nombre": {"type": "string"},
                    "minutos": {"type": "integer"},
                    "caso_id": {"type": "string", "description": "Id de uno de los casos candidatos, o vacío si la actividad no usa caso"},
                    "como": {"type": "string", "description": "1 o 2 frases: cómo se hace, en segunda persona"},
                },
                "required": ["nombre", "minutos", "caso_id", "como"],
                "additionalProperties": False,
            },
        },
        "preparar": {"type": "array", "items": {"type": "string"}},
        "indicador_codigo": {"type": "string", "enum": ["CC-01", "CC-02", "CC-03", "CC-04", "CC-05", "CC-06"]},
        "por_que_indicador": {"type": "string"},
    },
    "required": ["titulo", "objetivo", "duracion_min", "modalidad", "lugar", "actividades", "preparar",
                 "indicador_codigo", "por_que_indicador"],
    "additionalProperties": False,
}

INDICADORES = {
    "CC-01": "Cambio en la satisfacción de los servidores",
    "CC-02": "Porcentaje de Cuidadores recurrentes",
    "CC-03": "Porcentaje que recuerda lo aprendido a los tres meses",
    "CC-04": "Porcentaje de uso activo",
    "CC-05": "Avance hacia la meta de la entidad (% del equipo de servicio certificado)",
    "CC-06": "Cobertura del PIC en servicio a la ciudadanía",
}
ASISTENCIA = ("Registra la sesión en Cuidadores como organizada por tu entidad (autogestión) y pide que cada persona "
              "confirme su asistencia en la app al cerrar. Reemplaza el Forms y cuenta para su certificación "
              "(3 sesiones al año).")

_CANAL = {"calle": ["territorio", "calle", "parque", "feria", "barrio", "gestor", "campo", "vereda", "itinerante", "plaza"],
          "telefonico": ["telefon", "linea", "llamada", "call", "contact center"],
          "virtual": ["virtual", "chat", "correo", "redes", "plataforma"]}
_HAB = {"socioemocional": ["alterad", "grit", "agresiv", "crisis", "llor", "molest", "emocion", "estres", "violencia", "duelo"],
        "estrategica": ["fila", "demanda", "emergencia", "decid", "prioriz", "organiz", "muchas personas", "congestion"],
        "tecnica": ["tramite", "explicar", "protocolo", "documento", "requisito", "orientar", "diferencial", "discapacidad", "mayores", "migrante"]}


def _duracion(t: str) -> int:
    m = re.search(r"(\d{1,3})\s*(min|minutos|')", t)
    if m:
        d = int(m.group(1))
    elif "hora y media" in t:
        d = 90
    elif "media hora" in t:
        d = 30
    elif re.search(r"\b(una|1)\s*hora", t):
        d = 60
    elif _tiene(t, ["poco tiempo", "rapid", "corto", "corta", "sin tiempo", "breve"]):
        d = 30
    else:
        d = 45
    return max(20, min(120, d))


def _leer_contexto(contexto: str, dominio: dict) -> dict:
    t = ia._norm(contexto)
    canal = next((k for k, ps in _CANAL.items() if _tiene(t, ps)), "presencial")
    hab = next((k for k, ps in _HAB.items() if _tiene(t, ps)), None)
    if hab:
        motivo = f"Elegí {LO[hab]} por lo que cuentas."
    else:
        con_dato = {h: v for h, v in dominio.items() if v is not None}
        hab = min(con_dato, key=con_dato.get) if con_dato else "socioemocional"
        motivo = (f"Elegí {LO[hab]}: es la habilidad más floja de tu entidad en las prácticas "
                  f"({round(con_dato[hab] * 100)} %)." if con_dato else f"Elegí {LO[hab]} para empezar.")
    modalidad = "en_vivo" if _tiene(t, ["virtual", "teams", "en linea", "remot", "en vivo"]) else "presencial"
    lugar = "[por definir]"
    for palabra, nombre in (("parque", "En el parque"), ("feria", "En la feria"), ("cade", "En el punto de atención"),
                            ("sala", "En una sala de la entidad"), ("oficina", "En la oficina"), ("teams", "En Teams")):
        if palabra in t:
            lugar = nombre
            break
    return {"canal": canal, "habilidad": hab, "motivo": motivo, "duracion": _duracion(t), "modalidad": modalidad, "lugar": lugar}


def _candidatos(contexto: str, habilidad: str, canal: str, paquete: dict | None, n: int = 6) -> list[dict]:
    pal = ia._palabras(contexto + " " + " ".join((paquete or {}).get("situaciones_frecuentes", [])))
    base = casos_para(habilidad, canal)
    resto = [c for c in casos() if c["habilidad"] == habilidad and c not in base]
    def score(c: dict) -> int:
        return len(pal & ia._palabras(c["caso_resumen"] + " " + c["canal_o_poblacion"] + " " + c["protocolo"]))
    return (sorted(base, key=score, reverse=True) + sorted(resto, key=score, reverse=True))[:n]


def _repartir(total: int, pesos: list[int]) -> list[int]:
    s = sum(pesos)
    mins = [max(5, round(total * p / s / 5) * 5) for p in pesos]
    mins[-1] += total - sum(mins)
    return mins


def _plan_local(lectura: dict, cands: list[dict], paquete: dict | None) -> dict:
    d, hab, canal = lectura["duracion"], lectura["habilidad"], lectura["canal"]
    c1 = cands[0]
    c2 = cands[1] if len(cands) > 1 else cands[0]
    en_calle = canal == "calle"
    acts = [
        {"nombre": "Arranque: ¿qué nos pasó esta semana?", "caso_id": "",
         "como": "Cada persona cuenta en una frase una situación difícil de la semana, sin datos de ciudadanos. "
                 "Las que sirvan se suben a «Me pasó esto»."},
        {"nombre": f"Caso en parejas: {c1['protocolo']}", "caso_id": c1["id"],
         "como": "Una persona hace de ciudadano con el caso oficial y la otra atiende; luego cambian. "
                 "Cierran revisando juntos los pasos de la guía visual."},
        {"nombre": f"Práctica en el celular: {c2['protocolo']}", "caso_id": c2["id"],
         "como": "Cada quien abre Cuidadores y practica conversando con la persona simulada (2 o 3 turnos). "
                 "La app califica con la rúbrica del Manual y suma a su racha."},
        {"nombre": "Cierre y compromiso", "caso_id": "",
         "como": "Repasen en voz alta los pasos clave, respondan la encuesta corta (1 a 5) y cada persona elige "
                 "una pauta para aplicar esta semana."},
    ]
    if d <= 30:   # poco tiempo: 3 actividades
        acts = [acts[0], acts[2] if en_calle else acts[1], acts[3]]
        pesos = [1, 4, 1]
    else:
        pesos = [1, 3, 3, 2]
    for a, m in zip(acts, _repartir(d, pesos)):
        a["minutos"] = m
    preparar = ["Que cada persona tenga la app abierta en el celular (no necesita computador)."]
    if en_calle:
        preparar.append("Un lugar con sombra y sin ruido; si no hay señal, lleven la guía del protocolo en papel.")
    else:
        preparar.append("Un espacio donde las parejas puedan hablar sin interrumpir la atención.")
    preparar.append("Programen la sesión antes o después del pico de atención: no se saca a nadie del servicio.")
    quien = (paquete or {}).get("sigla", "tu equipo")
    return {
        "titulo": f"{HABILIDADES[hab]} en {'territorio' if en_calle else 'la práctica'}: sesión de {quien}",
        "objetivo": f"Que el equipo practique {LO[hab]} con casos oficiales del Manual y salga con una pauta para aplicar ya.",
        "duracion_min": d, "modalidad": lectura["modalidad"], "lugar": lectura["lugar"], "actividades": acts,
        "preparar": preparar, "indicador_codigo": "CC-05",
        "por_que_indicador": "La asistencia registrada en la app suma a la certificación de cada persona y al avance de la meta "
                             "de la entidad; la práctica y la encuesta alimentan además CC-06 (PIC) y CC-01.",
    }


def plan_sesion(contexto: str, paquete: dict | None, dominio: dict) -> dict:
    lectura = _leer_contexto(contexto, dominio)
    cands = _candidatos(contexto, lectura["habilidad"], lectura["canal"], paquete)
    plan, origen = None, "ejemplo"
    prov = _claude()
    if prov:
        lista = "\n\n".join(
            f"[{c['id']}] {c['protocolo']} ({HABILIDADES[c['habilidad']]}; {c['canal_o_poblacion']})\n"
            f"Caso: {c['caso_resumen']}\nPasos: " + "; ".join(c["que_hace_bien_el_servidor"]) for c in cands)
        dom = ", ".join(f"{HABILIDADES[h]} {round(v * 100)} %" for h, v in dominio.items() if v is not None) or "sin datos"
        prompt = (
            "El enlace de una entidad del Distrito quiere diseñar una sesión corta de entrenamiento en servicio a la "
            "ciudadanía para su equipo. Propón un plan concreto: objetivo, 3 o 4 actividades con sus minutos (que sumen "
            "la duración), qué preparar (máximo 3 cosas) y el indicador que alimenta. Usa SOLO los casos candidatos del "
            "núcleo común (Manual v3) por su id; las actividades sin caso llevan caso_id vacío. Una de las actividades "
            "debe ser practicar en el celular con la app Cuidadores. Principio: no es más trabajo para la entidad, es "
            "reconfigurar el que ya hace; no saques a la gente del servicio. No inventes normas ni cifras.\n\n"
            f"LO QUE CUENTA EL ENLACE: {contexto}\n\n"
            f"CONTEXTO PÚBLICO DE LA ENTIDAD:\n{ia._contexto_entidad(paquete)}\n\n"
            f"DOMINIO DEL EQUIPO EN LAS PRÁCTICAS: {dom}. Sugerencia de duración: {lectura['duracion']} minutos.\n\n"
            f"CASOS CANDIDATOS:\n{lista}\n\nINDICADORES DISPONIBLES:\n"
            + "\n".join(f"{k}: {v}" for k, v in INDICADORES.items())
            + "\nLa asistencia registrada en la app cuenta para la certificación (CC-05) y el PIC (CC-06)."
        )
        r = prov._json(prompt, ESQUEMA_PLAN, 3000)
        ids = {c["id"] for c in cands}
        if (r and 2 <= len(r.get("actividades", [])) <= 5
                and all(a["caso_id"] in ids or a["caso_id"] == "" for a in r["actividades"])
                and any(a["caso_id"] for a in r["actividades"])):
            plan, origen = r, "claude"
            plan["duracion_min"] = sum(max(0, a["minutos"]) for a in plan["actividades"]) or lectura["duracion"]
    if plan is None:
        plan = _plan_local(lectura, cands, paquete)
    por_id = casos_por_id()
    for a in plan["actividades"]:
        c = por_id.get(a.get("caso_id") or "")
        a["protocolo"] = c["protocolo"] if c else None
        a["fuente"] = c["fuente"] if c else None
        a["pasos"] = c["que_hace_bien_el_servidor"][:3] if c else []
    codigo = plan.pop("indicador_codigo")
    plan["indicador"] = {"codigo": codigo, "nombre": INDICADORES[codigo], "por_que": plan.pop("por_que_indicador")}
    plan["asistencia"] = ASISTENCIA
    plan["habilidad"] = lectura["habilidad"]
    plan["habilidad_nombre"] = HABILIDADES[lectura["habilidad"]]
    plan["motivo"] = lectura["motivo"]
    plan["proveedor"] = origen
    return plan


# =========================================================================== 3. banco de retos en temas
ESQUEMA_TEMAS = {
    "type": "object",
    "properties": {
        "grupos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tema": {"type": "string", "description": "Nombre corto del tema, 3 a 7 palabras"},
                    "tipo": {"type": "string", "enum": ["tecnico", "humano"]},
                    "habilidad": {"type": "string", "enum": ["tecnica", "socioemocional", "estrategica"]},
                    "resumen": {"type": "string", "description": "1 o 2 frases sobre lo que tienen en común, sin datos personales"},
                    "accion": {"type": "string", "description": "Qué hacer: a quién va (dueño del trámite) o qué entrenar"},
                    "caso_id": {"type": "string", "description": "Id del protocolo del Manual con el que conviene entrenarlo, o vacío si ninguno encaja"},
                    "ids": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["tema", "tipo", "habilidad", "resumen", "accion", "caso_id", "ids"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["grupos"],
    "additionalProperties": False,
}

_TEMAS = [   # (tema, tipo, palabras, resumen, acción, caso del Manual con qué entrenarlo o None)
    ("Plataformas y pagos que se caen", "tecnico",
     ["plataforma", "pagina", "enlace", "link", "carga", "sistema", "app", "boton", "pago", "caido", "cae", "celular"],
     "Fallas de plataformas y enlaces que obligan a la persona a empezar de nuevo o a volver.",
     "Pasar al dueño del trámite en cada entidad con los casos concretos.", "C3-2.2"),
    ("Formularios y textos confusos", "tecnico",
     ["formulario", "texto", "documento", "requisito", "subir", "instructivo"],
     "Formularios e instrucciones que no dicen con claridad qué hay que hacer o qué documento llevar.",
     "Revisar el texto con lenguaje claro junto al dueño del trámite.", None),
    ("Personas alteradas o afectadas", "humano",
     ["alterad", "grit", "agresiv", "crisis", "llor", "afectad", "molest", "insult", "amenaz", "tercera vez", "furios", "angusti"],
     "Atención a personas muy alteradas, en crisis o golpeadas por una situación difícil.",
     "Reforzar escucha activa y contención en las próximas sesiones.", "C3-2.7"),
    ("Picos de gente y filas", "humano",
     ["fila", "llegaron", "muchas", "turno", "cupo", "demanda", "espera", "congestion"],
     "Momentos en que llega más gente de la que el punto puede atender y hay que organizar y decidir rápido.",
     "Entrenar la priorización y el manejo de filas.", None),
    ("Trámites que la gente no entiende", "humano",
     ["entend", "explic", "cree que", "creia", "no sabia", "confund", "pregunt"],
     "La persona no entiende el trámite o llega con una idea equivocada de lo que le va a pasar.",
     "Practicar la explicación del trámite con lenguaje claro.", None),
]


def _grupos_local(reps: list[dict]) -> list[dict]:
    grupos: dict[str, dict] = {}
    for r in reps:
        t = ia._norm(r["texto"])
        elegido = next((x for x in _TEMAS if x[1] == r["tipo"] and _tiene(t, x[2])), None) \
            or next((x for x in _TEMAS if _tiene(t, x[2])), None)
        if elegido:
            tema, tipo, _, resumen, accion, caso_id = elegido
        else:
            hab = r.get("habilidad") or "tecnica"
            tema, tipo, caso_id = f"Otros retos de {LO[hab]}", r["tipo"], None
            resumen, accion = "Reportes que no encajan en los demás temas.", "Leerlos uno a uno en el comité de servicio."
        g = grupos.setdefault(tema, {"tema": tema, "tipo": tipo, "resumen": resumen, "accion": accion, "caso_id": caso_id, "ids": []})
        g["ids"].append(r["id"])
    return list(grupos.values())


_cache_temas: dict[tuple, dict] = {}


def agrupar_retos(reps: list[dict]) -> dict:
    """`reps`: [{"id", "entidad_id", "tipo", "habilidad", "texto"}] (sin datos personales)."""
    if not reps:
        return {"grupos": [], "total": 0, "proveedor": "ejemplo"}
    clave = tuple(sorted((r["id"], r["texto"]) for r in reps))
    prov = _claude()
    if clave in _cache_temas and (_cache_temas[clave]["proveedor"] == "claude" or not prov):
        return _cache_temas[clave]
    grupos, origen = None, "ejemplo"
    if prov:
        lista = "\n".join(f"[{r['id']}] ({r['tipo']}, {r['entidad_id']}) {r['texto']}" for r in reps)
        prompt = (
            "Estos son reportes «me pasó esto» de servidores del Distrito. Agrúpalos en 2 a 6 temas útiles para la "
            "Secretaría General: separa lo técnico (fallas de plataformas, formularios o trámites, que van al dueño del "
            "trámite) de lo humano (situaciones de atención, que alimentan el entrenamiento). Cada id va en un solo "
            "grupo y todos los ids deben quedar en algún grupo. Resume sin datos personales y sin inventar cifras. En "
            "«caso_id» pon el protocolo del Manual con el que conviene entrenar ese tema, solo si encaja de verdad.\n\n"
            f"REPORTES:\n{lista}\n\nPROTOCOLOS DEL MANUAL v3:\n" + "\n".join(f"[{c['id']}] {c['protocolo']}" for c in casos())
        )
        r = prov._json(prompt, ESQUEMA_TEMAS, 3000)
        if r:
            todos = [i for g in r["grupos"] for i in g["ids"]]
            if sorted(todos) == sorted(x["id"] for x in reps):
                grupos, origen = r["grupos"], "claude"
    if grupos is None:
        grupos = _grupos_local(reps)
    por_id = {r["id"]: r for r in reps}
    out = []
    for g in grupos:
        items = [por_id[i] for i in g["ids"]]
        habs = Counter(x["habilidad"] for x in items if x.get("habilidad"))
        hab = g.get("habilidad") or (habs.most_common(1)[0][0] if habs else "tecnica")
        caso = casos_por_id().get(g.get("caso_id") or "")
        ents = Counter(x["entidad_id"] for x in items)
        out.append({"tema": g["tema"], "tipo": g["tipo"], "habilidad": hab, "habilidad_nombre": HABILIDADES[hab],
                    "resumen": g["resumen"], "accion": g["accion"], "cuantos": len(items),
                    "entidades": [{"id": e, "cuantos": n} for e, n in ents.most_common()],
                    "protocolo": {"caso_id": caso["id"], "nombre": caso["protocolo"]} if caso else None,
                    "ejemplos": [x["texto"] for x in items[:3]]})
    out.sort(key=lambda g: (-g["cuantos"], g["tipo"]))
    res = {"grupos": out, "total": len(reps), "proveedor": origen}
    _cache_temas[clave] = res
    return res
