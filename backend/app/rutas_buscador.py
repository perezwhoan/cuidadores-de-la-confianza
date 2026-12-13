"""Buscador de manuales y protocolos, con registro de consultas y alerta roja para el supervisor (C3 y C4).

- `GET /buscar?q=`: busca en el Manual v3 (casos y guías) y en los paquetes de entidad, y registra la consulta.
- `GET /panel/alertas-busqueda`: lo más buscado, las alertas rojas y las búsquedas sin resultado.
  El enlace ve solo su entidad; la Secretaría, todas. El cuidador no ve este panel (403).

Ley 1581: el registro no guarda quién buscó; al supervisor solo le llegan conteos por entidad y por tema.
Un término solo se muestra si se repitió al menos `MIN_REPETICIONES_TERMINO` veces."""
from __future__ import annotations

import os
from collections import Counter, defaultdict
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import buscador
from .contenidos import casos_por_id, paquete
from .db import get_db
from .modelos import Cuidador, Entidad
from .modelos_buscador import Busqueda, registrar_busqueda
from .modelos_reto import ahora_bogota

router = APIRouter(tags=["buscador: manuales, protocolos y alertas"])

# Alerta roja: un tema que una entidad busca UMBRAL_ALERTA veces o más en VENTANA_DIAS días.
UMBRAL_ALERTA = int(os.getenv("BUSCADOR_UMBRAL_ALERTA", "5"))
VENTANA_DIAS = int(os.getenv("BUSCADOR_VENTANA_DIAS", "7"))
VENTANA_LARGA_DIAS = 30            # para «lo más buscado» y «sin resultado»
MIN_REPETICIONES_TERMINO = 2       # un término suelto (que pudo escribir una sola persona) no se muestra


def usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


def _corto(db: Session, eid: str) -> str:
    p = paquete(eid)
    if p and p.get("sigla"):
        return p["sigla"]
    if eid == "SG":
        return "Secretaría General"
    e = db.get(Entidad, eid)
    return e.nombre.split(" - ")[0] if e else eid


def _sugerencia(caso_id: str | None) -> dict | None:
    c = casos_por_id().get(caso_id or "")
    if not c:
        return None
    return {"caso_id": c["id"], "protocolo": c["protocolo"], "habilidad": c["habilidad"],
            "guia": f"#/guias/{c['id']}", "practica": f"#/practica/{c['habilidad']}"}


@router.get("/buscar")
def buscar(q: str = Query(min_length=2, max_length=200), registrar: bool = True,
           c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    r = buscador.buscar(q, c.entidad_id)
    if registrar:
        registrar_busqueda(db, q, c.entidad_id, c.rol, r)
        db.commit()
    return {"consulta": q, "tema": r["tema"], "terminos": r["terminos"], "total": len(r["resultados"]),
            "resultados": r["resultados"], "sugerencia": _sugerencia(r["caso_sugerido"]),
            "privacidad": "Tu búsqueda se cuenta por entidad y por tema, sin tu nombre."}


@router.get("/panel/alertas-busqueda")
def alertas(entidad: str | None = None, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    if c.rol not in ("enlace", "secretaria"):
        raise HTTPException(403, "Esta vista no es para tu rol.")
    if c.rol == "enlace":
        if entidad and entidad != c.entidad_id:
            raise HTTPException(403, "Solo ves las búsquedas de tu entidad.")
        entidad = c.entidad_id
    ahora = ahora_bogota()
    corte, corte_largo = ahora - timedelta(days=VENTANA_DIAS), ahora - timedelta(days=VENTANA_LARGA_DIAS)
    q = select(Busqueda.termino, Busqueda.tema, Busqueda.entidad_id, Busqueda.fecha, Busqueda.encontro,
               Busqueda.caso_sugerido, Busqueda.es_ejemplo).where(Busqueda.fecha >= corte_largo)
    if entidad:
        q = q.where(Busqueda.entidad_id == entidad)
    filas = db.execute(q).all()

    por_ent_tema: Counter = Counter()
    tema_7, tema_30, tema_ents = Counter(), Counter(), defaultdict(set)
    terminos_tema: dict[str, Counter] = defaultdict(Counter)
    casos_tema: dict[str, Counter] = defaultdict(Counter)
    sin_res: dict[str, Counter] = defaultdict(Counter)
    hay_ejemplo = False
    como_se_ve: dict[str, str] = {}             # clave sin tildes → como se escribió (con tildes)
    for f in filas:
        hay_ejemplo |= bool(f.es_ejemplo)
        clave = buscador.normalizar(f.termino)
        como_se_ve.setdefault(clave, f.termino)
        if not f.encontro:
            sin_res[clave][f.entidad_id] += 1
            continue
        if f.tema == buscador.SIN_TEMA:
            continue
        tema_30[f.tema] += 1
        tema_ents[f.tema].add(f.entidad_id)
        terminos_tema[f.tema][clave] += 1
        if f.caso_sugerido:
            casos_tema[f.tema][f.caso_sugerido] += 1
        if f.fecha >= corte:
            tema_7[f.tema] += 1
            por_ent_tema[(f.entidad_id, f.tema)] += 1

    caso_de_tema = {t: k for t, _, k in buscador.TEMAS}

    def sug(tema: str) -> dict | None:
        return _sugerencia(caso_de_tema.get(tema) or (casos_tema[tema].most_common(1)[0][0] if casos_tema[tema] else None))

    lista_alertas = []
    for (eid, tema), n in por_ent_tema.most_common():
        if n < UMBRAL_ALERTA:
            continue
        nombre = _corto(db, eid)
        lista_alertas.append({
            "entidad_id": eid, "entidad": nombre, "tema": tema, "veces": n, "dias": VENTANA_DIAS,
            "frase": f"{nombre} buscó {n} veces «{tema}» en {VENTANA_DIAS} días: conviene una práctica o una sesión sobre esto.",
            "sugerencia": sug(tema)})

    mas = sorted(tema_30, key=lambda t: (-tema_7[t], -tema_30[t]))[:6]
    mas_buscado = [{"tema": t, "veces_7d": tema_7[t], "veces_30d": tema_30[t], "entidades": len(tema_ents[t]),
                    "terminos": [como_se_ve[x] for x, k in terminos_tema[t].most_common(3) if k >= MIN_REPETICIONES_TERMINO],
                    "alerta": any(a["tema"] == t for a in lista_alertas), "sugerencia": sug(t)} for t in mas]
    sin_resultado = sorted(({"termino": como_se_ve[t], "veces": sum(cs.values()),
                             "entidades": [_corto(db, e) for e, _ in cs.most_common()]}
                            for t, cs in sin_res.items() if sum(cs.values()) >= MIN_REPETICIONES_TERMINO),
                           key=lambda x: -x["veces"])[:6]
    return {"alcance": _corto(db, entidad) if entidad else "Todo el Distrito", "entidad_id": entidad,
            "ventana_dias": VENTANA_DIAS, "umbral": UMBRAL_ALERTA, "total_7d": sum(1 for f in filas if f.fecha >= corte),
            "alertas": lista_alertas, "mas_buscado": mas_buscado, "sin_resultado": sin_resultado,
            "hay_datos_de_ejemplo": hay_ejemplo,
            "privacidad": "Agregado por entidad y por tema. El registro no guarda quién buscó (Ley 1581 de 2012)."}
