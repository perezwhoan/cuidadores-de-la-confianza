"""Núcleo común (Manual v3: 26 casos con rúbrica) y paquetes de entidad. Se cargan una vez."""
from __future__ import annotations

import json
from functools import lru_cache

from .config import DATA

NIVELES = {1: "Reconocer", 2: "Vivir", 3: "Potenciar"}   # los tres ciclos del Plan Anual 2026
HABILIDADES = {"tecnica": "Técnica", "socioemocional": "Socioemocional", "estrategica": "Estratégica"}


@lru_cache
def casos() -> list[dict]:
    return json.loads((DATA / "casos_protocolos.json").read_text(encoding="utf-8"))


@lru_cache
def casos_por_id() -> dict[str, dict]:
    return {c["id"]: c for c in casos()}


@lru_cache
def paquetes() -> dict[str, dict]:
    out = {}
    for f in sorted((DATA / "paquetes").glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        out[p["id"]] = p
    return out


def paquete(entidad_id: str) -> dict | None:
    return paquetes().get(entidad_id)


# Qué casos le sirven más a cada canal (por palabras del caso). Si no hay, se usan todos.
_PISTAS_CANAL = {
    "telefonico": ["telefónica", "sistemas", "agresiva", "frustrada", "crisis", "mayores", "discapacidad"],
    "virtual": ["plataformas", "sistemas", "discapacidad", "frustrada", "migrantes"],
    "calle": ["itinerante", "Ferias", "habitantes de calle", "campesin", "emergencia", "crisis"],
    "presencial": [],
}


def casos_para(habilidad: str | None, canal: str) -> list[dict]:
    base = [c for c in casos() if not habilidad or c["habilidad"] == habilidad]
    pistas = _PISTAS_CANAL.get(canal, [])
    if pistas:
        afines = [c for c in base if any(p.lower() in (c["canal_o_poblacion"] + c["protocolo"]).lower() for p in pistas)]
        if afines:
            return afines
    return base or casos()
