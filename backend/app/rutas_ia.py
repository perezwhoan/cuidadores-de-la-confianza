"""Rutas del frente de IA: práctica conversacional, asistente de plan de sesión y banco de retos en temas."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import ia_asistentes as asis
from . import indicadores, practica
from .contenidos import HABILIDADES, casos_por_id, paquete
from .db import get_db
from .modelos import Cuidador, Entidad, Practica, Reporte
from .modelos_ia import Conversacion

router = APIRouter(tags=["IA"])


def _usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


def _estado(p: Practica, conv: Conversacion) -> dict:
    n = sum(1 for t in conv.turnos if t["quien"] == "servidor")
    caso = casos_por_id()[p.caso_id]
    return {"id": p.id, "escenario": p.escenario, "caso_id": p.caso_id, "habilidad": p.habilidad,
            "habilidad_nombre": HABILIDADES[p.habilidad], "protocolo": caso["protocolo"],
            "turnos": conv.turnos, "animo": conv.animo, "animo_nombre": asis.ANIMOS[conv.animo], "animos": asis.ANIMOS,
            "turno_servidor": n, "turnos_max": asis.TURNOS_MAX, "turnos_min": asis.TURNOS_MIN,
            "puede_responder": not conv.terminada and n < asis.TURNOS_MAX,
            "puede_terminar": not conv.terminada and n >= asis.TURNOS_MIN, "terminada": conv.terminada,
            "proveedor": conv.proveedor}


# --------------------------------------------------------------------------- 1. práctica conversacional
class PedirConversacion(BaseModel):
    habilidad: str | None = Field(default=None, description="tecnica | socioemocional | estrategica")
    caso_id: str | None = None


@router.post("/conversacion")
def nueva_conversacion(body: PedirConversacion | None = None, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    body = body or PedirConversacion()
    if body.habilidad and body.habilidad not in HABILIDADES:
        raise HTTPException(422, "Habilidad no válida")
    if body.caso_id and body.caso_id not in casos_por_id():
        raise HTTPException(404, "Caso no encontrado")
    p = practica.crear_practica(db, c, body.habilidad, body.caso_id)
    caso = casos_por_id()[p.caso_id]
    a = asis.animo_inicial(caso)
    conv = Conversacion(practica_id=p.id, cuidador_id=c.id, animo=a, animo_inicial=a, proveedor=p.proveedor,
                        turnos=[{"quien": "ciudadano", "texto": p.escenario.get("lo_que_dice", "").strip("«»\" "), "animo": a}])
    db.add(conv)
    db.commit()
    return _estado(p, conv)


def _cargar(pid: int, c: Cuidador, db: Session) -> tuple[Practica, Conversacion]:
    p = db.get(Practica, pid)
    conv = db.get(Conversacion, pid)
    if not p or not conv or p.cuidador_id != c.id:
        raise HTTPException(404, "Conversación no encontrada")
    return p, conv


@router.get("/conversacion/{pid}")
def ver_conversacion(pid: int, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    p, conv = _cargar(pid, c, db)
    return _estado(p, conv)


class Turno(BaseModel):
    texto: str = Field(min_length=2, max_length=1500)


@router.post("/conversacion/{pid}/turno")
def turno(pid: int, body: Turno, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    p, conv = _cargar(pid, c, db)
    n = sum(1 for t in conv.turnos if t["quien"] == "servidor")
    if conv.terminada or n >= asis.TURNOS_MAX:
        raise HTTPException(409, "Esta conversación ya llegó a su último turno")
    turnos = list(conv.turnos) + [{"quien": "servidor", "texto": body.texto.strip()}]
    caso = casos_por_id()[p.caso_id]
    r, origen = asis.reaccion_ciudadano(caso, paquete(c.entidad_id), p.escenario, turnos, conv.animo, semilla=p.id * 10 + n)
    turnos.append({"quien": "ciudadano", "texto": r["dice"], "animo": r["animo"], "por_que": r["por_que"]})
    conv.turnos, conv.animo = turnos, r["animo"]      # se reasigna la lista para que SQLAlchemy guarde el JSON
    if origen == "claude":
        conv.proveedor = "claude"
    db.commit()
    return _estado(p, conv)


@router.post("/conversacion/{pid}/terminar")
def terminar(pid: int, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    p, conv = _cargar(pid, c, db)
    if conv.terminada or p.puntaje is not None:
        raise HTTPException(409, "Esta conversación ya fue calificada")
    if sum(1 for t in conv.turnos if t["quien"] == "servidor") < asis.TURNOS_MIN:
        raise HTTPException(422, f"Responde al menos {asis.TURNOS_MIN} veces antes de terminar")
    caso = casos_por_id()[p.caso_id]
    ev, origen = asis.evaluar_conversacion(caso, p.escenario, conv.turnos, conv.animo_inicial, conv.animo)
    texto = "\n".join(f"{'Yo' if t['quien'] == 'servidor' else 'Ciudadano'}: {t['texto']}" for t in conv.turnos)
    conv.terminada = True
    res = practica.responder(db, c, p, texto, evaluacion=ev, origen=origen)
    return {**res, "modo": "conversacion", "animo_inicial": conv.animo_inicial, "animo_final": conv.animo,
            "animo_final_nombre": asis.ANIMOS[conv.animo], "turnos": conv.turnos}


# --------------------------------------------------------------------------- 2. asistente de plan de sesión (enlace)
class PedirPlan(BaseModel):
    contexto: str = Field(min_length=10, max_length=800)


@router.post("/entidades/{eid}/plan-sesion")
def plan_sesion(eid: str, body: PedirPlan, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    if c.rol not in ("enlace", "secretaria"):
        raise HTTPException(403, "Esta vista no es para tu rol.")
    if c.rol == "enlace" and c.entidad_id != eid:
        raise HTTPException(403, "Solo diseñas sesiones para tu entidad.")
    if not db.get(Entidad, eid):
        raise HTTPException(404, "Entidad no encontrada")
    dominio = indicadores.calcular(db, eid)["dominio_por_habilidad"]
    return asis.plan_sesion(body.contexto, paquete(eid), dominio)


# --------------------------------------------------------------------------- 3. banco de retos en temas
@router.get("/banco-de-retos/temas")
def banco_temas(entidad: str | None = None, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    if c.rol not in ("enlace", "secretaria"):
        raise HTTPException(403, "Esta vista no es para tu rol.")
    if c.rol == "enlace":
        entidad = c.entidad_id
    q = select(Reporte).order_by(Reporte.creado.desc())
    if entidad:
        q = q.where(Reporte.entidad_id == entidad)
    reps = [{"id": r.id, "entidad_id": r.entidad_id, "tipo": r.tipo, "habilidad": r.habilidad, "texto": r.texto}
            for (r,) in db.execute(q.limit(200))]
    return {"entidad": entidad or "Distrito",
            "aviso": "Agrupado a partir de los reportes «me pasó esto». Sin datos de ciudadanos ni de quién reportó.",
            **asis.agrupar_retos(reps)}
