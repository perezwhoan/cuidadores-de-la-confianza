"""Malla: la malla curricular de Cuidadores de la Confianza, dibujada como un mapa de transporte.

Cada troncal es un enfoque, cada estación un tema y cada portal una sesión en vivo o presencial. El nombre
visible de cada estación es su tema (`tema`, completo, y `corto`, para el mapa). Los datos viven en
`data/malla.json` (se editan ahí, sin tocar código; el `id` no se cambia).

Cómo se calcula el estado de cada estación para la persona:
- **Con protocolo del Manual:** hecha si tiene una práctica de ese protocolo con 60 % o más; en curso si la practicó
  pero sin llegar al 60 %; por hacer si no la ha practicado.
- **De tema (sin protocolo):** se avanza por habilidad. Cada sesión a la que asistió y cada protocolo aprobado de esa
  habilidad suman un paso; cada estación de tema pide dos pasos, en el orden del mapa.
- **Portal:** hecho si asistió a una sesión de esa modalidad (en vivo o presencial) y de esa habilidad.
"""
from __future__ import annotations

import json
from functools import lru_cache

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import DATA
from .contenidos import HABILIDADES, casos_por_id
from .db import get_db
from .modelos import Asistencia, Cuidador, Practica, Sesion
from .practica import LO, dominio_por_habilidad

router = APIRouter(tags=["malla: el mapa de estudios"])

APRUEBA = 0.6          # con 60 % la estación de protocolo queda hecha
PASOS_POR_TEMA = 2     # pasos (sesiones o protocolos aprobados de la habilidad) por estación de tema


def usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


@lru_cache
def malla() -> dict:
    return json.loads((DATA / "malla.json").read_text(encoding="utf-8"))


def _enlace(e: dict) -> str | None:
    if e["protocolos"]:
        return f"#/guias/{e['protocolos'][0]}"
    if e["tipo"] != "portal" and e.get("habilidad"):
        return f"#/practica/{e['habilidad']}"
    return None


def calcular(db: Session, c: Cuidador) -> dict:
    # lo mejor que ha sacado en cada protocolo
    mejor: dict[str, float] = {}
    for caso_id, puntaje in db.execute(select(Practica.caso_id, Practica.puntaje)
                                       .where(Practica.cuidador_id == c.id, Practica.puntaje.is_not(None))):
        mejor[caso_id] = max(mejor.get(caso_id, 0.0), puntaje)
    ses = [(m, h) for m, h in db.execute(select(Sesion.modalidad, Sesion.habilidad)
                                         .join(Asistencia, Asistencia.sesion_id == Sesion.id)
                                         .where(Asistencia.cuidador_id == c.id))]
    pasos = {h: sum(1 for _, x in ses if x == h) for h in HABILIDADES}
    for cid, p in mejor.items():
        if p >= APRUEBA and cid in casos_por_id():
            pasos[casos_por_id()[cid]["habilidad"]] += 1
    temas_vistos = {h: 0 for h in HABILIDADES}

    m = malla()
    troncales, todas = [], []
    for t in m["troncales"]:
        ests = []
        for e in t["estaciones"]:
            e = dict(e)
            if e["tipo"] == "portal":
                ok = any(mod == e["modalidad"] and (e["habilidad"] is None or h == e["habilidad"]) for mod, h in ses)
                e["estado"] = "hecha" if ok else "por_hacer"
            elif e["protocolos"]:
                vals = [mejor[p] for p in e["protocolos"] if p in mejor]
                e["mejor_puntaje"] = max(vals) if vals else None
                e["estado"] = "por_hacer" if not vals else ("hecha" if max(vals) >= APRUEBA else "en_curso")
                e["protocolos_detalle"] = [{"id": p, "nombre": casos_por_id()[p]["protocolo"]} for p in e["protocolos"]]
            else:
                h = e["habilidad"]
                temas_vistos[h] += 1
                k = temas_vistos[h]
                e["estado"] = ("hecha" if pasos[h] >= PASOS_POR_TEMA * k
                               else "en_curso" if pasos[h] >= PASOS_POR_TEMA * k - 1 else "por_hacer")
            e["habilidad_nombre"] = HABILIDADES.get(e["habilidad"]) if e["habilidad"] else "Todas"
            e["enlace"] = _enlace(e)
            e["troncal_id"] = t["id"]
            ests.append(e)
            todas.append((t, e))
        hechas = sum(1 for e in ests if e["estado"] == "hecha")
        troncales.append({**{k: v for k, v in t.items() if k != "estaciones"}, "estaciones": ests,
                          "avance": {"hechas": hechas, "en_curso": sum(1 for e in ests if e["estado"] == "en_curso"),
                                     "total": len(ests), "pct": round(100 * hechas / len(ests))}})

    total = len(todas)
    hechas = sum(1 for _, e in todas if e["estado"] == "hecha")
    return {"nombre": m["nombre"], "version": m["version"], "nota": m["nota"], "aviso_material": m["aviso_material"],
            "ciclos": m["ciclos"], "fuentes": m["fuentes"], "troncales": troncales,
            "resumen": {"hechas": hechas, "en_curso": sum(1 for _, e in todas if e["estado"] == "en_curso"),
                        "total": total, "pct": round(100 * hechas / total)},
            "proxima": proxima_parada(todas, dominio_por_habilidad(db, c.id)),
            "como_se_calcula": ("Con protocolo: hecha con una práctica de 60 % o más. De tema: cada sesión y cada protocolo "
                                "aprobado de esa habilidad suman un paso; cada estación pide dos. Portal: hecho al asistir "
                                "a una sesión de esa modalidad y habilidad.")}


def proxima_parada(todas: list[tuple[dict, dict]], dominio: dict[str, float | None]) -> dict | None:
    def salida(t: dict, e: dict, motivo: str) -> dict:
        return {"estacion_id": e["id"], "tema": e["tema"], "corto": e["corto"], "troncal_id": t["id"],
                "troncal": t["troncal"], "color": t["color"], "motivo": motivo, "enlace": e["enlace"]}

    # 1. lo que ya empezó y le falta aprobar
    for t, e in todas:
        if e["estado"] == "en_curso" and e["protocolos"]:
            pct = round(100 * (e.get("mejor_puntaje") or 0))
            return salida(t, e, f"Ya la empezaste: llevas {pct} % y con 60 % queda hecha.")
    # 2. la siguiente estación con protocolo en la habilidad donde va más bajo
    orden = sorted(HABILIDADES, key=lambda h: (dominio.get(h) is not None, dominio.get(h) or 0))
    for h in orden:
        for t, e in todas:
            if e["estado"] == "por_hacer" and e["tipo"] == "estacion" and e["protocolos"] and e["habilidad"] == h:
                d = dominio.get(h)
                porque = (f"vas en {round(100 * d)} %, lo más bajo de tus tres habilidades" if d is not None
                          else "todavía no la has practicado")
                return salida(t, e, f"Es la siguiente en la troncal «{t['troncal']}» y refuerza {LO[h]}: {porque}.")
    # 3. lo que quede (temas y portales)
    for t, e in todas:
        if e["estado"] != "hecha":
            que = "Asiste a esta sesión" if e["tipo"] == "portal" else "Sigue con este tema"
            return salida(t, e, f"{que} para seguir sombreando tu malla.")
    return None


@router.get("/yo/malla")
def mi_malla(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    return calcular(db, c)
