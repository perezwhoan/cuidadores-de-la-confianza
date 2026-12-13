"""Frente «reto»: lo que pide el reto y faltaba.

1. «Tu posición» (paso 5 del ciclo: se compara dentro de su entidad y frente a otras), sin nombres.
2. Estado de la encuesta corta antes y después (indicador CC-01). La respuesta se guarda con `POST /yo/encuesta`.
3. Asistencia con código o QR (reemplaza el Forms) y reservas de cupo en las presenciales.

Ley 1581: la posición se calcula con agregados y solo se muestra si el grupo tiene al menos
`MIN_GRUPO` personas; nunca se devuelven nombres de compañeros. La Secretaría ve conteos por
entidad; los nombres de quienes asistieron solo los ve el enlace de su propia entidad."""
from __future__ import annotations

import math
import secrets
import statistics
from datetime import datetime, time, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import config, indicadores, practica
from .db import get_db
from .modelos import Asistencia, Cuidador, EncuestaServidor, Entidad, Practica, Sesion
from .modelos_reto import RegistroAsistencia, Reserva, SesionAgenda, ahora_bogota, hoy_bogota, registrar

router = APIRouter(prefix="/reto", tags=["reto: posición, encuesta y asistencia"])

MIN_GRUPO = 5                      # por debajo de esto no se compara (nadie queda identificable)
PRACTICAS_PARA_DESPUES = 3         # la encuesta «después» aparece al cumplir 3 prácticas o al certificarse
_ALFABETO = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"   # sin 0/O ni 1/I/L: se dicta y se escribe sin confusiones
NOMBRE_CORTO = {"SDM": "Movilidad", "UAECOBB": "Bomberos", "SG": "Secretaría General"}


# --------------------------------------------------------------------------- identidad (igual que en main.py)
def usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


def _corto(eid: str | None, db: Session | None = None) -> str:
    if not eid:
        return "Todo el Distrito"
    if eid in NOMBRE_CORTO:
        return NOMBRE_CORTO[eid]
    e = db.get(Entidad, eid) if db else None
    return e.nombre.split(" - ")[0] if e else eid


def _certificacion(db: Session, cid: str) -> dict:
    n = db.execute(select(func.count(func.distinct(Asistencia.sesion_id))).join(Sesion, Sesion.id == Asistencia.sesion_id)
                   .where(Asistencia.cuidador_id == cid, Sesion.fecha >= datetime(config.VIGENCIA, 1, 1).date(),
                          Sesion.fecha <= datetime(config.VIGENCIA, 12, 31).date())).scalar() or 0
    req = config.SESIONES_PARA_CERTIFICAR
    return {"sesiones_vigencia": n, "requeridas": req, "certificado": n >= req, "faltan": max(0, req - n)}


# =========================================================================== 1. Tu posición
def _lugar(mio: float, otros: list[float], unidad: str) -> dict:
    """Dónde queda `mio` frente a su equipo. El puesto solo se dice si está en la mitad de arriba."""
    todos = otros + [mio]
    n = len(todos)
    mejores = sum(1 for v in otros if v > mio)
    puesto = mejores + 1
    mitad = max(1, n // 2)                                  # «la mitad de arriba» sin redondear a favor
    arriba = puesto <= mitad
    out = {"de": n, "mitad_de_arriba": arriba, "top_pct": max(1, math.ceil(puesto / n * 100)) if arriba else None,
           "puesto": puesto if arriba else None, "mediana": round(statistics.median(todos), 2)}
    if not arriba:
        corte = sorted(otros, reverse=True)[mitad - 1]       # con este valor ya entra a la mitad de arriba
        falta = corte - mio
        out["falta"] = max(1, math.ceil(falta)) if unidad == "practicas" else max(1, math.ceil(falta * 100))
    return out


def _stats_personas(db: Session, ids: list[str], hoy) -> dict[str, dict]:
    desde30 = datetime.combine(hoy - timedelta(days=30), time.min)
    desde90 = datetime.combine(hoy - timedelta(days=90), time.min)
    base = Practica.cuidador_id.in_(ids or [""]), Practica.puntaje.is_not(None)
    n30 = dict(db.execute(select(Practica.cuidador_id, func.count(Practica.id)).where(*base, Practica.creada >= desde30)
                          .group_by(Practica.cuidador_id)).all())
    d90 = dict(db.execute(select(Practica.cuidador_id, func.avg(Practica.puntaje)).where(*base, Practica.creada >= desde90)
                          .group_by(Practica.cuidador_id)).all())
    racha = dict(db.execute(select(Cuidador.id, Cuidador.racha).where(Cuidador.id.in_(ids or [""]))).all())
    return {i: {"practicas": int(n30.get(i, 0)), "dominio": (float(d90[i]) if i in d90 else None), "racha": int(racha.get(i) or 0)}
            for i in ids}


def _agregado(stats: dict[str, dict], cert: set[str]) -> dict:
    n = len(stats)
    doms = [s["dominio"] for s in stats.values() if s["dominio"] is not None]
    return {"personas": n,
            "practicas_por_persona": round(sum(s["practicas"] for s in stats.values()) / n, 1) if n else None,
            "dominio": round(sum(doms) / len(doms), 2) if doms else None,
            "certificados_pct": round(100 * len(cert & set(stats)) / n, 1) if n else None}


def _mensajes(nombre_ent: str, yo_stats: dict, lug: dict, ent: dict, dis: dict) -> list[str]:
    """Motivadores y concretos; nunca humillantes. Siempre dicen qué hacer para avanzar."""
    out = []
    lp = lug.get("practicas")
    if lp:
        if yo_stats["practicas"] == 0:
            out.append("Tu primera práctica del mes ya te mueve en la tabla. Son cinco minutos.")
        elif lp["mitad_de_arriba"]:
            out.append(f"¡Vas adelante! Estás en el {lp['top_pct']} % que más practica en {nombre_ent}. Tu constancia contagia.")
        else:
            f = lp["falta"]
            out.append(f"Con {f} práctica{'s' if f > 1 else ''} más este mes entras a la mitad de arriba de tu equipo.")
    if ent.get("practicas_por_persona") is not None and dis.get("practicas_por_persona") is not None:
        diff = ent["practicas_por_persona"] - dis["practicas_por_persona"]
        if diff >= 0:
            out.append(f"{nombre_ent} practica por encima del promedio del Distrito. Lo que haces suma a tu entidad.")
        else:
            faltan = math.ceil(-diff * ent["personas"])
            out.append(f"{nombre_ent} está a {faltan} prácticas de alcanzar el promedio del Distrito: "
                       f"si cada quien hace una más esta semana, lo logran.")
    if yo_stats["racha"] >= 3:
        out.append(f"Llevas {yo_stats['racha']} días seguidos. ¡No sueltes la racha!")
    return out


@router.get("/posicion")
def posicion(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    hoy = hoy_bogota()
    ids_ent = [x for (x,) in db.execute(select(Cuidador.id).where(Cuidador.entidad_id == c.entidad_id, Cuidador.rol == "cuidador"))]
    if c.id not in ids_ent:
        ids_ent.append(c.id)
    st = _stats_personas(db, ids_ent, hoy)
    yo_s = st[c.id]
    otros = [v for k, v in st.items() if k != c.id]
    suficiente = len(ids_ent) >= MIN_GRUPO
    lug: dict = {}
    if suficiente:
        lug["practicas"] = _lugar(yo_s["practicas"], [o["practicas"] for o in otros], "practicas")
        lug["racha"] = _lugar(yo_s["racha"], [o["racha"] for o in otros], "dias")
        if yo_s["dominio"] is not None:
            con = [o["dominio"] for o in otros if o["dominio"] is not None]
            if len(con) + 1 >= MIN_GRUPO:
                lug["dominio"] = _lugar(yo_s["dominio"], con, "dominio")

    # entidades piloto frente a frente y promedio del Distrito (agregados)
    pilotos = [e for (e,) in db.execute(select(Entidad).where(Entidad.con_paquete.is_(True)))]
    if c.entidad_id not in {e.id for e in pilotos} and (e0 := db.get(Entidad, c.entidad_id)):
        pilotos.append(e0)
    filas, todos_stats = [], {}
    for e in pilotos:
        ids = [x for (x,) in db.execute(select(Cuidador.id).where(Cuidador.entidad_id == e.id, Cuidador.rol == "cuidador"))]
        if len(ids) < MIN_GRUPO:
            continue
        s_e = st if e.id == c.entidad_id else _stats_personas(db, ids, hoy)
        s_e = {k: v for k, v in s_e.items() if k in ids}
        todos_stats.update(s_e)
        cert = indicadores.certificados(db, ids, config.VIGENCIA)
        filas.append({"id": e.id, "nombre": _corto(e.id, db), "es_mia": e.id == c.entidad_id, **_agregado(s_e, cert)})
    cert_todos = indicadores.certificados(db, list(todos_stats), config.VIGENCIA)
    distrito = _agregado(todos_stats, cert_todos)
    mia = next((f for f in filas if f["es_mia"]), {})
    filas.sort(key=lambda f: -(f["practicas_por_persona"] or 0))
    for i, f in enumerate(filas):
        f["puesto_practica"] = i + 1

    # dato real del tablero público: listos para certificarse (corte 11/26)
    ents = [(e.id, e.listos_certificarse_tablero) for (e,) in db.execute(select(Entidad))]
    ents.sort(key=lambda x: -x[1])
    mi_listos = next((v for k, v in ents if k == c.entidad_id), None)
    puesto_tab = next((i + 1 for i, (k, _) in enumerate(ents) if k == c.entidad_id), None)

    nombre_ent = _corto(c.entidad_id, db)
    return {
        "entidad": {"id": c.entidad_id, "nombre": nombre_ent},
        "yo": {"practicas_mes": yo_s["practicas"], "dominio": None if yo_s["dominio"] is None else round(yo_s["dominio"], 2),
               "racha": yo_s["racha"]},
        "suficiente": suficiente, "min_grupo": MIN_GRUPO,
        "en_mi_entidad": lug,
        "mi_entidad": mia, "distrito": distrito, "entidades": filas,
        "tablero": {"listos": mi_listos, "puesto": puesto_tab, "de": len(ents),
                    "fuente": "Tablero público de Power BI de Cuidadores de la Confianza, corte 11/26 (dato real, sin personas)."},
        "mensajes": _mensajes(nombre_ent, yo_s, lug, mia, distrito) if suficiente else
                    ["Cuando tu equipo tenga más personas en la app, verás aquí cómo vas. Por ahora, compite contigo: mira tu racha."],
        "privacidad": "Sin nombres: solo ves tu lugar y promedios. Si un grupo tiene menos de "
                      f"{MIN_GRUPO} personas, no se compara.",
        "periodo": "Prácticas de los últimos 30 días · dominio de los últimos 90 días",
    }


# =========================================================================== 2. Encuesta antes y después
PREGUNTA = "¿Qué tanto te sirve el entrenamiento en servicio a la ciudadanía para tu trabajo de todos los días?"
OPCIONES = ["Nada", "Poco", "Algo", "Bastante", "Mucho"]


def estado_encuesta(db: Session, c: Cuidador) -> dict:
    filas = [e for (e,) in db.execute(select(EncuestaServidor).where(EncuestaServidor.cuidador_id == c.id)
                                      .order_by(EncuestaServidor.fecha))]
    antes = next((e for e in filas if e.momento == "antes"), None)
    despues = next((e for e in filas if e.momento == "despues" and (not antes or e.fecha >= antes.fecha)), None)
    cert = _certificacion(db, c.id)
    practicas_desde = 0
    if antes:
        practicas_desde = db.execute(select(func.count(Practica.id)).where(
            Practica.cuidador_id == c.id, Practica.puntaje.is_not(None),
            Practica.creada >= datetime.combine(antes.fecha, time.min))).scalar() or 0
    pedir = None
    motivo = None
    if c.rol == "cuidador":
        if not antes and not despues:
            pedir, motivo = "antes", "Una sola pregunta, un toque. Nos dice si el entrenamiento te sirve."
        elif antes and not despues and (practicas_desde >= PRACTICAS_PARA_DESPUES or cert["certificado"]):
            pedir = "despues"
            motivo = ("¡Te certificaste! Antes de seguir, la misma pregunta del comienzo." if cert["certificado"] else
                      f"Ya llevas {practicas_desde} prácticas. Antes de seguir, la misma pregunta del comienzo.")
    return {"pedir": pedir, "motivo": motivo, "pregunta": PREGUNTA, "opciones": OPCIONES,
            "antes": antes.puntaje if antes else None, "despues": despues.puntaje if despues else None,
            "practicas_desde_antes": practicas_desde, "certificado": cert["certificado"],
            "uso": "Alimenta el indicador CC-01 (cambio en la satisfacción de los servidores). Se reporta agregado."}


@router.get("/encuesta")
def encuesta(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    return estado_encuesta(db, c)


# =========================================================================== 3. Sesiones, reservas y asistencia
def _agenda(db: Session, sid: int) -> tuple[Sesion, SesionAgenda]:
    s, a = db.get(Sesion, sid), db.get(SesionAgenda, sid)
    if not s or not a:
        raise HTTPException(404, "Sesión no encontrada en la agenda")
    return s, a


def _reservados(db: Session, sid: int) -> int:
    return db.execute(select(func.count(Reserva.id)).where(Reserva.sesion_id == sid, Reserva.activa.is_(True))).scalar() or 0


def _registrados(db: Session, sid: int) -> int:
    return db.execute(select(func.count(func.distinct(Asistencia.cuidador_id))).where(Asistencia.sesion_id == sid)).scalar() or 0


def _fila(db: Session, s: Sesion, a: SesionAgenda, c: Cuidador | None = None) -> dict:
    hoy = hoy_bogota()
    res = _reservados(db, s.id)
    out = {"id": s.id, "titulo": s.titulo, "modalidad": s.modalidad, "fecha": s.fecha.isoformat(), "hora": a.hora, "lugar": a.lugar,
           "habilidad": s.habilidad, "organiza": s.organiza, "organiza_nombre": _corto(s.organiza, db), "para": _corto(a.entidad_id, db),
           "cupo": a.cupo, "reservados": res, "quedan": (max(0, a.cupo - res) if a.cupo else None),
           "es_hoy": s.fecha == hoy, "registro_abierto": bool(a.abierta and s.fecha == hoy), "es_ejemplo": a.es_ejemplo}
    if c is not None:
        out["mi_reserva"] = bool(db.execute(select(Reserva.id).where(Reserva.sesion_id == s.id, Reserva.cuidador_id == c.id,
                                                                     Reserva.activa.is_(True))).first())
        out["asisti"] = bool(db.execute(select(Asistencia.id).where(Asistencia.sesion_id == s.id, Asistencia.cuidador_id == c.id)).first())
    return out


@router.get("/sesiones")
def proximas(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    hoy = hoy_bogota()
    q = (select(Sesion, SesionAgenda).join(SesionAgenda, SesionAgenda.sesion_id == Sesion.id)
         .where(Sesion.fecha >= hoy).order_by(Sesion.fecha, Sesion.id))
    filas = [_fila(db, s, a, c) for s, a in db.execute(q) if a.entidad_id in (None, c.entidad_id)]
    return {"hoy": hoy.isoformat(), "sesiones": filas, "certificacion": _certificacion(db, c.id),
            "nota": "La asistencia se registra con el código o el QR que muestra quien dirige la sesión. Reemplaza el Forms."}


@router.post("/sesiones/{sid}/reserva")
def reservar(sid: int, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    s, a = _agenda(db, sid)
    if s.modalidad != "presencial" or not a.cupo:
        raise HTTPException(400, "Esta sesión no necesita reserva: entra por el enlace el día de la sesión.")
    if s.fecha < hoy_bogota():
        raise HTTPException(400, "Esta sesión ya pasó.")
    if a.entidad_id and a.entidad_id != c.entidad_id:
        raise HTTPException(403, "Esta sesión es solo para la gente de otra entidad.")
    r = db.execute(select(Reserva).where(Reserva.sesion_id == sid, Reserva.cuidador_id == c.id)).scalar_one_or_none()
    if r and r.activa:
        return {"ok": True, "sesion": _fila(db, s, a, c), "mensaje": "Ya tenías tu cupo."}
    if _reservados(db, sid) >= a.cupo:
        raise HTTPException(409, "Se llenó el cupo. Mira las otras fechas: hay más sesiones cada semana.")
    if r:
        r.activa, r.creada = True, ahora_bogota()
    else:
        db.add(Reserva(sesion_id=sid, cuidador_id=c.id, creada=ahora_bogota(), activa=True))
    practica.registrar_uso(db, c.id, "reserva", hoy_bogota())
    db.commit()
    return {"ok": True, "sesion": _fila(db, s, a, c), "mensaje": "¡Listo! Tu cupo quedó reservado. Ese día, el código de la sesión registra tu asistencia."}


@router.delete("/sesiones/{sid}/reserva")
def cancelar_reserva(sid: int, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    s, a = _agenda(db, sid)
    r = db.execute(select(Reserva).where(Reserva.sesion_id == sid, Reserva.cuidador_id == c.id, Reserva.activa.is_(True))).scalar_one_or_none()
    if not r:
        raise HTTPException(404, "No tenías reserva en esta sesión.")
    r.activa = False
    db.commit()
    return {"ok": True, "sesion": _fila(db, s, a, c), "mensaje": "Liberaste tu cupo para que lo use otra persona. Gracias por avisar."}


class Codigo(BaseModel):
    codigo: str = Field(min_length=4, max_length=20)
    metodo: str = Field(default="codigo", pattern="^(codigo|qr)$")


def _normalizar(codigo: str) -> str:
    return "".join(ch for ch in codigo.upper() if ch.isalnum())


@router.post("/asistencia")
def registrar_asistencia(body: Codigo, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    cod = _normalizar(body.codigo)
    a = db.execute(select(SesionAgenda).where(SesionAgenda.codigo == cod)).scalar_one_or_none()
    if not a:
        raise HTTPException(404, "No encontramos ese código. Revísalo con quien dirige la sesión: son 6 letras y números.")
    s = db.get(Sesion, a.sesion_id)
    if s.fecha != hoy_bogota() or not a.abierta:
        raise HTTPException(410, "El registro de esa sesión ya se cerró. Si asististe, pídele a tu enlace que lo revise.")
    if db.execute(select(Asistencia.id).where(Asistencia.sesion_id == s.id, Asistencia.cuidador_id == c.id)).first():
        raise HTTPException(409, "Tu asistencia a esta sesión ya estaba registrada. ¡Todo en orden!")
    antes = _certificacion(db, c.id)
    registrar(db, s.id, c.id, body.metodo)
    practica.registrar_uso(db, c.id, "asistencia", hoy_bogota())
    db.commit()
    cert = _certificacion(db, c.id)
    recien = cert["certificado"] and not antes["certificado"]
    if recien:
        msg = f"Completaste tus {cert['requeridas']} sesiones del año: ya eres Cuidador {config.VIGENCIA}."
    elif cert["certificado"]:
        msg = f"Asistencia registrada. Ya vas en {cert['sesiones_vigencia']} sesiones este año: sigues certificado."
    else:
        msg = f"Asistencia registrada. Vas {cert['sesiones_vigencia']} de {cert['requeridas']}: te falta{'n' if cert['faltan'] > 1 else ''} {cert['faltan']} para certificarte."
    return {"ok": True, "sesion": _fila(db, s, a, c), "certificacion": cert, "recien_certificado": recien, "mensaje": msg,
            "encuesta": estado_encuesta(db, c)}


# --------------------------------------------------------------------------- quien dirige la sesión (enlace o Secretaría)
def organizador(c: Cuidador = Depends(usuario)) -> Cuidador:
    if c.rol not in ("enlace", "secretaria"):
        raise HTTPException(403, "Esta vista es para el enlace de la entidad o la Secretaría.")
    return c


def _hora(t: datetime) -> str:
    return f"{t.hour % 12 or 12}:{t.minute:02d} {'a. m.' if t.hour < 12 else 'p. m.'}"


def _puede(c: Cuidador, s: Sesion, a: SesionAgenda) -> bool:
    return c.rol == "secretaria" or s.organiza == c.entidad_id or a.entidad_id == c.entidad_id


def _panel(db: Session, c: Cuidador, s: Sesion, a: SesionAgenda) -> dict:
    regs = db.execute(select(Asistencia.cuidador_id, Cuidador.nombre, Cuidador.entidad_id, RegistroAsistencia.registrada, RegistroAsistencia.metodo)
                      .join(Cuidador, Cuidador.id == Asistencia.cuidador_id)
                      .join(RegistroAsistencia, RegistroAsistencia.asistencia_id == Asistencia.id, isouter=True)
                      .where(Asistencia.sesion_id == s.id).order_by(RegistroAsistencia.registrada.desc())).all()
    reservaron = {x for (x,) in db.execute(select(Reserva.cuidador_id).where(Reserva.sesion_id == s.id, Reserva.activa.is_(True)))}
    por_ent: dict[str, int] = {}
    personas = []
    for cid, nombre, eid, cuando, metodo in regs:
        por_ent[_corto(eid, db)] = por_ent.get(_corto(eid, db), 0) + 1
        # nombres solo al enlace de la misma entidad (gestiona la certificación de su gente)
        if c.rol == "enlace" and eid == c.entidad_id:
            personas.append({"nombre": nombre, "hora": _hora(cuando) if cuando else "",
                             "metodo": metodo or "codigo", "reservo": cid in reservaron})
    asistieron = {cid for cid, *_ in regs}
    return {**_fila(db, s, a), "codigo": a.codigo if a.abierta else None, "abierta": a.abierta,
            "abierta_en": a.abierta_en.isoformat() if a.abierta_en else None,
            "registrados": len(regs), "por_entidad": por_ent, "personas": personas,
            "otras_entidades": sum(1 for _, _, eid, _, _ in regs if eid != c.entidad_id) if c.rol == "enlace" else None,
            "reservaron_sin_registro": len(reservaron - asistieron),
            "privacidad": ("Ves los nombres de tu entidad para gestionar su certificación." if c.rol == "enlace" else
                           "La Secretaría ve conteos por entidad; los nombres los ve el enlace de cada entidad.")}


@router.get("/gestion")
def gestion(c: Cuidador = Depends(organizador), db: Session = Depends(get_db)):
    """Las sesiones que esta persona puede dirigir: las de hoy primero (la «sesión del día»)."""
    hoy = hoy_bogota()
    q = (select(Sesion, SesionAgenda).join(SesionAgenda, SesionAgenda.sesion_id == Sesion.id)
         .where(Sesion.fecha >= hoy).order_by(Sesion.fecha, Sesion.id))
    mias = [(s, a) for s, a in db.execute(q) if _puede(c, s, a) and s.modalidad != "curso"]
    return {"hoy": [_panel(db, c, s, a) for s, a in mias if s.fecha == hoy],
            "proximas": [_fila(db, s, a) for s, a in mias if s.fecha > hoy][:6]}


class NuevaSesion(BaseModel):
    titulo: str = Field(min_length=5, max_length=160)
    modalidad: str = Field(default="presencial", pattern="^(presencial|en_vivo)$")
    habilidad: str = Field(default="socioemocional", pattern="^(tecnica|socioemocional|estrategica)$")
    hora: str = Field(default="", max_length=20)
    lugar: str = Field(default="", max_length=200)
    cupo: int | None = Field(default=None, ge=1, le=2000)


@router.post("/sesiones")
def crear_sesion(body: NuevaSesion, c: Cuidador = Depends(organizador), db: Session = Depends(get_db)):
    """Autogestión: la entidad arma su propia sesión de hoy («el lunes al parque con los gestores») y abre el registro."""
    hoy = hoy_bogota()
    organiza = "SG" if c.rol == "secretaria" else c.entidad_id
    s = Sesion(titulo=body.titulo.strip(), modalidad=body.modalidad, fecha=hoy, habilidad=body.habilidad, organiza=organiza)
    db.add(s)
    db.flush()
    a = SesionAgenda(sesion_id=s.id, hora=body.hora or _hora(ahora_bogota()), lugar=body.lugar,
                     entidad_id=None if c.rol == "secretaria" else c.entidad_id,
                     cupo=body.cupo if body.modalidad == "presencial" else None, es_ejemplo=False)
    db.add(a)
    _abrir(db, c, a)
    db.commit()
    return _panel(db, c, s, a)


def _nuevo_codigo(db: Session) -> str:
    while True:
        cod = "".join(secrets.choice(_ALFABETO) for _ in range(6))
        if not db.execute(select(SesionAgenda.sesion_id).where(SesionAgenda.codigo == cod)).first():
            return cod


def _abrir(db: Session, c: Cuidador, a: SesionAgenda) -> None:
    if not a.codigo:
        a.codigo = _nuevo_codigo(db)
    a.abierta, a.abierta_por, a.abierta_en = True, c.id, ahora_bogota()


@router.post("/sesiones/{sid}/abrir")
def abrir(sid: int, c: Cuidador = Depends(organizador), db: Session = Depends(get_db)):
    s, a = _agenda(db, sid)
    if not _puede(c, s, a):
        raise HTTPException(403, "Solo abres el registro de las sesiones de tu entidad.")
    if s.modalidad == "curso":
        raise HTTPException(400, "El curso se registra desde el Aula del Saber, no con código.")
    if s.fecha != hoy_bogota():
        raise HTTPException(400, "El registro se abre el mismo día de la sesión.")
    _abrir(db, c, a)
    db.commit()
    return _panel(db, c, s, a)


@router.post("/sesiones/{sid}/cerrar")
def cerrar(sid: int, c: Cuidador = Depends(organizador), db: Session = Depends(get_db)):
    s, a = _agenda(db, sid)
    if not _puede(c, s, a):
        raise HTTPException(403, "Solo cierras el registro de las sesiones de tu entidad.")
    a.abierta = False
    db.commit()
    return _panel(db, c, s, a)


@router.get("/sesiones/{sid}/panel")
def panel_sesion(sid: int, c: Cuidador = Depends(organizador), db: Session = Depends(get_db)):
    s, a = _agenda(db, sid)
    if not _puede(c, s, a):
        raise HTTPException(403, "Solo ves las sesiones de tu entidad.")
    return _panel(db, c, s, a)
