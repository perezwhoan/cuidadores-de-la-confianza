"""Motor de práctica: recomendación, escenario con IA, calificación con la rúbrica del Manual,
puntos, racha, insignias, validador de nivel y repaso espaciado (14 y 90 días)."""
from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, ia
from .contenidos import HABILIDADES, NIVELES, casos_para, casos_por_id, paquete
from .modelos import Cuidador, Insignia, Practica, Repaso, Uso

INSIGNIAS = {
    "primera_practica": "Primera práctica",
    "escucha_activa": "Escucha activa",          # socioemocional ≥ 80 %
    "protocolo_al_dia": "Protocolo al día",      # técnica ≥ 80 %
    "decision_en_caliente": "Decisión en caliente",  # estratégica ≥ 80 %
    "constancia": "Constancia (5 días seguidos)",
    "reportero": "Me pasó esto: primer aporte",
    "embajador": "Embajador del Distrito",
}
_INSIGNIA_HABILIDAD = {"socioemocional": "escucha_activa", "tecnica": "protocolo_al_dia", "estrategica": "decision_en_caliente"}


def registrar_uso(db: Session, cuidador_id: str, accion: str, hoy: date | None = None) -> None:
    db.add(Uso(cuidador_id=cuidador_id, fecha=hoy or date.today(), accion=accion))


def dominio_por_habilidad(db: Session, cuidador_id: str, ultimas: int = 5) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for h in HABILIDADES:
        q = (select(Practica.puntaje).where(Practica.cuidador_id == cuidador_id, Practica.habilidad == h,
                                           Practica.puntaje.is_not(None))
             .order_by(Practica.creada.desc()).limit(ultimas))
        vals = [v for (v,) in db.execute(q)]
        out[h] = round(sum(vals) / len(vals), 2) if vals else None
    return out


LO = {"tecnica": "lo técnico", "socioemocional": "lo socioemocional", "estrategica": "lo estratégico"}


def recomendar(db: Session, c: Cuidador) -> dict:
    dom = dominio_por_habilidad(db, c.id)
    # primero lo que nunca ha practicado; luego lo más débil
    sin = [h for h, v in dom.items() if v is None]
    habilidad = sin[0] if sin else min(dom, key=lambda h: dom[h])
    nivel = (c.niveles or {}).get(habilidad, 1)
    if dom.get(habilidad) is None:
        motivo = f"Todavía no has practicado {LO[habilidad]}."
    else:
        fuertes = [LO[h] for h, v in dom.items() if v is not None and v >= config.UMBRAL_VALIDADOR]
        motivo = (f"Vas bien en {' y en '.join(fuertes)}, pero en {LO[habilidad]} vas en "
                  f"{int((dom[habilidad] or 0) * 100)} %: métale la pila." if fuertes else
                  f"Tu dominio en {LO[habilidad]} va en {int((dom[habilidad] or 0) * 100)} %.")
    return {"habilidad": habilidad, "habilidad_nombre": HABILIDADES[habilidad], "habilidad_lo": LO[habilidad], "nivel": nivel,
            "nivel_nombre": NIVELES[nivel], "motivo": motivo, "dominio": dom}


def _elegir_caso(db: Session, c: Cuidador, habilidad: str) -> dict:
    recientes = {cid for (cid,) in db.execute(select(Practica.caso_id).where(Practica.cuidador_id == c.id)
                                              .order_by(Practica.creada.desc()).limit(4))}
    opciones = [x for x in casos_para(habilidad, c.canal) if x["id"] not in recientes] or casos_para(habilidad, c.canal)
    return random.choice(opciones)


def crear_practica(db: Session, c: Cuidador, habilidad: str | None = None, caso_id: str | None = None) -> Practica:
    if caso_id:
        caso = casos_por_id()[caso_id]
    else:
        habilidad = habilidad or recomendar(db, c)["habilidad"]
        caso = _elegir_caso(db, c, habilidad)
    prov = ia.proveedor()
    escenario = prov.escenario(caso, paquete(c.entidad_id), c.canal)
    p = Practica(cuidador_id=c.id, entidad_id=c.entidad_id, caso_id=caso["id"], habilidad=caso["habilidad"],
                 escenario=escenario, proveedor=getattr(prov, "ultimo_origen", "ejemplo"))
    db.add(p)
    registrar_uso(db, c.id, "practica")
    db.commit()
    db.refresh(p)
    return p


def _dar_insignia(db: Session, c: Cuidador, codigo: str, hoy: date) -> dict | None:
    ya = db.execute(select(Insignia).where(Insignia.cuidador_id == c.id, Insignia.codigo == codigo)).first()
    if ya:
        return None
    db.add(Insignia(cuidador_id=c.id, codigo=codigo, nombre=INSIGNIAS[codigo], obtenida=hoy))
    return {"codigo": codigo, "nombre": INSIGNIAS[codigo]}


def responder(db: Session, c: Cuidador, p: Practica, texto: str, hoy: date | None = None,
              evaluacion: dict | None = None, origen: str | None = None) -> dict:
    """`evaluacion` (opcional): calificación ya hecha con la misma rúbrica, p. ej. de la práctica conversacional."""
    hoy = hoy or date.today()
    caso = casos_por_id()[p.caso_id]
    prov = ia.proveedor()
    ev = evaluacion or prov.evaluar(caso, p.escenario, texto)
    p.proveedor = origen or getattr(prov, "ultimo_origen", "ejemplo")
    total = max(1, len(ev["criterios"]))
    cumple = sum(1 for x in ev["criterios"] if x["cumple"])
    puntaje = max(0.0, round(cumple / total - 0.1 * len(ev.get("errores_detectados", [])), 2))
    p.respuesta, p.evaluacion, p.puntaje = texto, ev, puntaje

    # puntos y racha
    puntos = 10 + round(puntaje * 40)
    c.puntos = (c.puntos or 0) + puntos
    if c.ultimo_dia == hoy:
        pass
    elif c.ultimo_dia == hoy - timedelta(days=1):
        c.racha = (c.racha or 0) + 1
    else:
        c.racha = 1
    c.ultimo_dia = hoy

    # repaso espaciado: a los 14 días y a los 90 (indicador de recordación a 3 meses)
    db.add(Repaso(cuidador_id=c.id, caso_id=p.caso_id, tipo="14d", programado=hoy + timedelta(days=14)))
    db.add(Repaso(cuidador_id=c.id, caso_id=p.caso_id, tipo="90d", programado=hoy + timedelta(days=90)))
    db.flush()

    nuevas = []
    if (i := _dar_insignia(db, c, "primera_practica", hoy)):
        nuevas.append(i)
    if puntaje >= config.UMBRAL_VALIDADOR and (i := _dar_insignia(db, c, _INSIGNIA_HABILIDAD[p.habilidad], hoy)):
        nuevas.append(i)
    if (c.racha or 0) >= 5 and (i := _dar_insignia(db, c, "constancia", hoy)):
        nuevas.append(i)

    # validador: 3 prácticas seguidas de la habilidad con 80 % o más → sube de nivel (no repite lo que ya domina)
    sube = None
    ult = [v for (v,) in db.execute(select(Practica.puntaje).where(Practica.cuidador_id == c.id, Practica.habilidad == p.habilidad,
                                                                   Practica.puntaje.is_not(None))
                                    .order_by(Practica.creada.desc()).limit(3))]
    niveles = dict(c.niveles or {})
    nivel = niveles.get(p.habilidad, 1)
    if len(ult) == 3 and min(ult) >= config.UMBRAL_VALIDADOR and nivel < 3:
        niveles[p.habilidad] = nivel + 1
        c.niveles = niveles
        sube = {"habilidad": HABILIDADES[p.habilidad], "nivel": nivel + 1, "nivel_nombre": NIVELES[nivel + 1]}

    registrar_uso(db, c.id, "respuesta", hoy)
    db.commit()
    return {"practica_id": p.id, "evaluacion": ev, "puntaje": puntaje, "puntos_ganados": puntos,
            "puntos_totales": c.puntos, "racha": c.racha, "insignias_nuevas": nuevas, "nivel_sube": sube,
            "protocolo": caso["protocolo"], "fuente": caso["fuente"], "proveedor": p.proveedor}


# --------------------------------------------------------------------------- repaso
def pregunta_repaso(r: Repaso) -> dict:
    caso = casos_por_id()[r.caso_id]
    rnd = random.Random(r.id)
    correcta = rnd.choice(caso["que_hace_bien_el_servidor"])
    malas = rnd.sample(caso["errores_a_evitar"], k=min(2, len(caso["errores_a_evitar"])))
    opciones = [correcta] + malas
    rnd.shuffle(opciones)
    return {"id": r.id, "tipo": r.tipo, "protocolo": caso["protocolo"],
            "pregunta": f"Repaso ({'2 semanas' if r.tipo == '14d' else '3 meses'}): en el protocolo «{caso['protocolo']}», ¿qué es lo correcto?",
            "opciones": opciones, "_correcta": opciones.index(correcta)}


def responder_repaso(db: Session, c: Cuidador, r: Repaso, opcion: int, hoy: date | None = None) -> dict:
    q = pregunta_repaso(r)
    r.respondido = True
    r.acierto = opcion == q["_correcta"]
    puntos = 5 if r.acierto else 1
    c.puntos = (c.puntos or 0) + puntos
    registrar_uso(db, c.id, "repaso", hoy)
    db.commit()
    return {"acierto": r.acierto, "correcta": q["opciones"][q["_correcta"]], "puntos_ganados": puntos}
