"""Motor del buscador de manuales y protocolos (C3 de la ronda 2).

Busca en los 26 casos del Manual Distrital de Servicio a la Ciudadanía v3 (que son también las guías
visuales) y en los paquetes de entidad (trámites, situaciones frecuentes y misión). Todo local, sin red:
- tolera tildes, mayúsculas y plurales («Incendios» encuentra «incendio»);
- trae un diccionario corto de sinónimos del servicio (incendio → emergencia, bomberos; grosero → agresivo…);
- ordena por relevancia (el título pesa más, las palabras raras pesan más que las comunes);
- detecta el tema de la consulta, que es lo único que se agrega para el supervisor.

`limpiar_termino` quita lo que podría identificar a alguien (números largos, correos) antes de guardar."""
from __future__ import annotations

import math
import re
import unicodedata
from functools import lru_cache

from .contenidos import HABILIDADES, casos, paquetes

MAX_RESULTADOS = 8

_STOP = set("""a al algo ante aqui asi como con contra cual cuando de del desde donde e el ella ellos en entre era es esa ese
esta este esto estoy fue ha hace hacer hago hay la las le les lo los me mi mis mucho muy no nos o para pero por porque
que quien se segun ser si sin sobre su sus tambien te tengo tiene toda todo tu un una uno unos unas usted y ya yo""".split())

# Sinónimos del servicio. Las claves pueden ser frases. Se escriben sin tildes.
SINONIMOS: dict[str, list[str]] = {
    "incendio": ["emergencia", "bomberos", "fuego", "evacuacion"],
    "fuego": ["incendio", "emergencia", "bomberos"],
    "quemado": ["incendio", "emergencia"],
    "grosero": ["agresivo", "alterada", "desconfiada"],
    "groseria": ["agresivo", "alterada"],
    "agresivo": ["alterada", "frustrada", "violento"],
    "bravo": ["alterada", "agresivo"],
    "insulto": ["agresivo", "alterada"],
    "insultan": ["agresivo", "alterada"],
    "grita": ["alterada", "agresivo"],
    "gritando": ["alterada", "agresivo"],
    "adulto mayor": ["persona mayor", "mayores"],
    "anciano": ["persona mayor", "mayores"],
    "abuelo": ["persona mayor", "mayores"],
    "tercera edad": ["persona mayor", "mayores"],
    "sordo": ["discapacidad", "auditiva", "senas"],
    "ciego": ["discapacidad", "visual"],
    "silla de ruedas": ["discapacidad", "fisica"],
    "venezolano": ["migrante", "refugiada"],
    "extranjero": ["migrante", "refugiada"],
    "caida": ["falla", "plataforma", "sistemas"],
    "se cayo": ["falla", "plataforma", "sistemas"],
    "no carga": ["falla", "plataforma", "sistemas"],
    "plataforma": ["sistemas", "canales tecnologicos", "falla"],
    "multa": ["comparendo", "fotomulta"],
    "fotomulta": ["comparendo"],
    "grua": ["patios", "vehiculo"],
    "carro": ["vehiculo"],
    "norma": ["protocolo", "manual"],
    "llora": ["crisis emocional"],
    "llorando": ["crisis emocional"],
    "borracho": ["embriaguez", "alcohol"],
    "telefono": ["telefonica", "llamada", "linea"],
    "llamada": ["telefonica", "linea"],
    "lgbt": ["lgbti", "trans"],
    "indigena": ["etnica", "pueblos indigenas"],
    "afro": ["etnica", "afrocolombianas"],
    "embarazada": ["gestantes", "lactantes"],
    "bebe": ["primera infancia", "lactantes"],
    "estres": ["sobrecarga emocional"],
    "agotado": ["sobrecarga emocional"],
    "desmayo": ["aparicion subita", "emergencia medica"],
    "infarto": ["aparicion subita", "emergencia medica"],
    "policia": ["fuerza publica"],
    "militar": ["fuerza publica", "veterano"],
    "desplazado": ["victimas", "conflicto armado"],
    "perro": ["animales de compania", "asistencia"],
}

# Temas que se agregan para el supervisor: (tema, raíces que lo disparan, caso del Manual que se sugiere).
TEMAS: list[tuple[str, list[str], str | None]] = [
    ("Ciudadano agresivo o alterado", ["agresiv", "grosero", "groseri", "insult", "grit", "alterad", "violent", "amenaz",
                                       "rabia", "bravo", "brava", "ofens", "irrespet", "frustrad"], "C3-2.7"),
    ("Crisis emocional", ["crisis", "llora", "ansied", "suicid", "panico", "desesper"], "C3-2.5"),
    ("Emergencias e incendios", ["incendi", "fuego", "emergenc", "evacu", "apagon", "bomber", "quemad"], "C3-2.3"),
    ("Emergencia médica", ["desmay", "infart", "convuls", "ambulanci", "medic"], "C3-2.9"),
    ("Caída de plataformas o sistemas", ["plataform", "sistema", "caid", "cayo", "falla", "internet", "pagina", "carga"], "C3-2.2"),
    ("Personas mayores", ["mayor", "ancian", "abuel"], "C3-1.9"),
    ("Personas con discapacidad", ["discapac", "sord", "ciego", "ciega", "senas", "ruedas", "invident"], "C3-1.10"),
    ("Población migrante", ["migrant", "venezolan", "refugiad", "extranjer", "retornad"], "C3-1.8"),
    ("Violencia de género o contra niñas y niños", ["violenci", "maltrat", "abuso"], "C3-2.1"),
    ("Víctimas del conflicto", ["victim", "conflict", "desplaz"], "C3-1.12"),
    ("Persona en estado de embriaguez", ["borrach", "embriag", "alcohol", "ebri"], "C3-2.10"),
    ("Sobrecarga del servidor", ["estres", "agotad", "sobrecarg", "desbord", "cansad"], "C3-2.6"),
    ("Comparendos y fotomultas", ["comparend", "fotomult", "multa", "infracci"], None),
    ("Patios y vehículos inmovilizados", ["patio", "grua", "inmoviliz"], None),
    ("Concepto técnico de Bomberos", ["concepto", "autorrevis"], None),
]
SIN_TEMA = "Sin tema reconocido"


# --------------------------------------------------------------------------- texto
def sin_tildes(t: str) -> str:
    t = unicodedata.normalize("NFD", t)
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn").replace("ñ", "n")


def normalizar(t: str) -> str:
    t = sin_tildes((t or "").lower())
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def raiz(p: str) -> str:
    """Raíz muy simple del español: quita el plural y la vocal final («agresivas» → «agresiv»)."""
    if len(p) > 4 and p.endswith("es") and p[-3] not in "aeiou":
        p = p[:-2]
    elif len(p) > 4 and p.endswith("s"):
        p = p[:-1]
    if len(p) > 5 and p[-1] in "aeo":
        p = p[:-1]
    return p


def raices(t: str) -> list[str]:
    return [raiz(p) for p in normalizar(t).split() if p not in _STOP and len(p) > 2]


def _coincide(q: str, s: str) -> bool:
    return q == s or (len(q) >= 5 and s.startswith(q)) or (len(s) >= 5 and q.startswith(s))


def limpiar_termino(t: str) -> str:
    """Lo que se guarda: en minúsculas y con sus tildes, sin signos, sin números largos (cédulas, radicados,
    teléfonos) ni correos. Para agrupar se usa `normalizar` (sin tildes)."""
    t = re.sub(r"\S+@\S+", " zzcorreozz ", (t or "").lower())
    t = re.sub(r"\d[\d .-]{3,}\d", " zznumerozz ", t)
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip().replace("zzcorreozz", "[correo]").replace("zznumerozz", "[número]")
    return t[:120]


# --------------------------------------------------------------------------- el índice
def _doc(id_, tipo, titulo, trozos, fuente, vista, accion, practica=None, entidad=None, habilidad=None, caso_id=None):
    t_raices = set(raices(titulo))
    b_raices = set(r for x in trozos for r in raices(x))
    return {"id": id_, "tipo": tipo, "titulo": titulo, "trozos": trozos, "fuente": fuente, "vista": vista, "accion": accion,
            "practica": practica, "entidad_id": entidad, "habilidad": habilidad, "caso_id": caso_id,
            "_t": t_raices, "_b": b_raices, "_norm": normalizar(titulo + " " + " ".join(trozos))}


@lru_cache
def indice() -> list[dict]:
    docs = []
    for c in casos():
        trozos = [c["canal_o_poblacion"], c["caso_resumen"], *c["que_hace_bien_el_servidor"],
                  *[f"Evitar: {e}" for e in c["errores_a_evitar"]], c.get("capitulo", "")]
        docs.append(_doc(f"caso:{c['id']}", "protocolo", c["protocolo"], trozos,
                         f"Manual Distrital de Servicio a la Ciudadanía v3 · {c['fuente']}",
                         f"#/guias/{c['id']}", "Ver la guía", f"#/practica/{c['habilidad']}",
                         habilidad=c["habilidad"], caso_id=c["id"]))
    for p in paquetes().values():
        sigla = p.get("sigla") or p["id"]
        fuente = f"Paquete de {sigla} (de ejemplo, con información pública; lo valida el enlace)"
        for i, t in enumerate(p.get("tramites_frecuentes", [])):
            docs.append(_doc(f"paq:{p['id']}:t{i}", "entidad", f"{sigla} · trámite frecuente", [t], fuente,
                             "#/embajadores", "Ver en Embajadores", entidad=p["id"]))
        for i, s in enumerate(p.get("situaciones_frecuentes", [])):
            docs.append(_doc(f"paq:{p['id']}:s{i}", "entidad", f"{sigla} · situación frecuente", [s, p.get("tono", "")], fuente,
                             "#/ayuda", "Pedir ayuda en caliente", entidad=p["id"]))
        docs.append(_doc(f"paq:{p['id']}:m", "entidad", f"Qué hace {sigla}", [p.get("mision", ""), p.get("microcharla", "")],
                         fuente, "#/embajadores", "Ver en Embajadores", entidad=p["id"]))
    return docs


@lru_cache
def _idf() -> dict[str, float]:
    docs = indice()
    df: dict[str, int] = {}
    for d in docs:
        for r in d["_t"] | d["_b"]:
            df[r] = df.get(r, 0) + 1
    n = len(docs)
    return {r: math.log((n + 1) / (k + 0.5)) + 1 for r, k in df.items()}


def _idf_de(q: str) -> float:
    idf = _idf()
    if q in idf:
        return idf[q]
    vals = [v for r, v in idf.items() if _coincide(q, r)]
    return max(vals) if vals else 0.0


def terminos(consulta: str) -> list[tuple[str, float]]:
    """Raíces de la consulta (peso 1) más las de sus sinónimos (peso 0,5), sin repetir."""
    norm = normalizar(consulta)
    pesos: dict[str, float] = {}
    propias = raices(consulta)
    for r in propias:
        pesos[r] = 1.0
    for clave, extras in SINONIMOS.items():
        if " " in clave:
            hay = re.search(rf"\b{re.escape(clave)}\w*", norm) is not None
        else:
            rc = raiz(clave)
            hay = any(_coincide(rc, r) for r in propias)
        if hay:
            for e in extras:
                for r in raices(e):
                    pesos.setdefault(r, 0.5)
    return list(pesos.items())


def _en(q: str, conjunto: set[str]) -> bool:
    return any(_coincide(q, s) for s in conjunto)


def _fragmento(d: dict, qs: list[str]) -> str:
    mejor, puntos = d["trozos"][0] if d["trozos"] else "", -1
    for t in d["trozos"]:
        rs = set(raices(t))
        p = sum(1 for q in qs if _en(q, rs))
        if p > puntos:
            mejor, puntos = t, p
    return mejor if len(mejor) <= 240 else mejor[:237].rsplit(" ", 1)[0] + "…"


def tema_de(consulta: str) -> tuple[str, str | None]:
    rs = raices(consulta)
    mejor, caso, n_mejor = SIN_TEMA, None, 0
    for tema, claves, caso_id in TEMAS:
        n = sum(1 for r in rs if any(r.startswith(k) or (len(r) >= 5 and k.startswith(r)) for k in claves))
        if n > n_mejor:
            mejor, caso, n_mejor = tema, caso_id, n
    return mejor, caso


def buscar(consulta: str, entidad_id: str | None = None) -> dict:
    """Resultados ordenados por relevancia y el tema detectado. No guarda nada (eso lo hace la ruta)."""
    ts = terminos(consulta)
    norm = normalizar(consulta)
    salida = []
    if ts:
        for d in indice():
            s = 0.0
            for q, w in ts:
                idf = _idf_de(q)
                if _en(q, d["_t"]):
                    s += 3 * w * idf
                if _en(q, d["_b"]):
                    s += 1 * w * idf
            if s <= 0:
                continue
            if len(norm) > 6 and norm in d["_norm"]:
                s += 4
            if entidad_id and d["entidad_id"] == entidad_id:
                s *= 1.25
            salida.append((s, d))
    salida.sort(key=lambda x: -x[0])
    # Sin coincidencia de una palabra propia de la consulta (solo sinónimos débiles) no cuenta como hallazgo fuerte.
    propias = [q for q, w in ts if w == 1.0]
    if salida:
        tope = salida[0][0]
        salida = [(s, d) for s, d in salida if s >= tope * 0.3][:MAX_RESULTADOS]
    resultados = [{"id": d["id"], "tipo": d["tipo"], "titulo": d["titulo"], "fragmento": _fragmento(d, [q for q, _ in ts]),
                   "fuente": d["fuente"], "vista": d["vista"], "accion": d["accion"], "practica": d["practica"],
                   "habilidad": d["habilidad"], "habilidad_nombre": HABILIDADES.get(d["habilidad"] or ""),
                   "entidad_id": d["entidad_id"], "caso_id": d["caso_id"], "relevancia": round(s, 2)}
                  for s, d in salida]
    tema, caso_tema = tema_de(consulta)
    if tema == SIN_TEMA and resultados and resultados[0]["caso_id"]:
        tema = re.sub(r"^\d+(\.\d+)*\s*", "", resultados[0]["titulo"])     # «2.7 Personas alteradas» → «Personas alteradas»
        caso_tema = resultados[0]["caso_id"]
    return {"consulta": consulta, "normalizada": norm, "terminos": [q for q, _ in ts], "propias": propias,
            "tema": tema, "caso_sugerido": caso_tema or next((r["caso_id"] for r in resultados if r["caso_id"]), None),
            "resultados": resultados}
