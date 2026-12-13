"""Los cuatro indicadores del reto y los que la entidad YA reporta, como fichas exportables.

Principio: la entidad no crea indicadores nuevos. Cada ficha dice qué trabajo manual reemplaza
(«reemplaza») y a qué política del MIPG y a qué reporte alimenta. Ver
activos/normativa/MAPA_MIPG-a-Cuidadores.md."""
from __future__ import annotations

from collections import Counter
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import config
from .contenidos import HABILIDADES
from .modelos import Asistencia, Cuidador, Entidad, EncuestaServidor, Practica, Repaso, Reporte, Sesion, Uso


def _cuidadores(db: Session, entidad_id: str | None) -> list[str]:
    q = select(Cuidador.id).where(Cuidador.rol == "cuidador")
    if entidad_id:
        q = q.where(Cuidador.entidad_id == entidad_id)
    return [x for (x,) in db.execute(q)]


def certificados(db: Session, ids: list[str], anio: int) -> set[str]:
    """Personas con al menos 3 sesiones distintas en la vigencia."""
    if not ids:
        return set()
    q = (select(Asistencia.cuidador_id, func.count(func.distinct(Asistencia.sesion_id)))
         .join(Sesion, Sesion.id == Asistencia.sesion_id)
         .where(Asistencia.cuidador_id.in_(ids), Sesion.fecha >= date(anio, 1, 1), Sesion.fecha <= date(anio, 12, 31))
         .group_by(Asistencia.cuidador_id))
    return {cid for cid, n in db.execute(q) if n >= config.SESIONES_PARA_CERTIFICAR}


def _pct(num: float, den: float) -> float | None:
    return round(100 * num / den, 1) if den else None


def calcular(db: Session, entidad_id: str | None, hoy: date | None = None) -> dict:
    hoy = hoy or date.today()
    anio = config.VIGENCIA
    ids = _cuidadores(db, entidad_id)
    n = len(ids)
    cert = certificados(db, ids, anio)
    cert_prev = certificados(db, ids, anio - 1)

    # 1. Cambio en la satisfacción de los servidores (encuesta dentro de la app, antes y después)
    def prom(momento: str) -> float | None:
        q = select(func.avg(EncuestaServidor.puntaje)).where(EncuestaServidor.momento == momento)
        if ids:
            q = q.where(EncuestaServidor.cuidador_id.in_(ids))
        v = db.execute(q).scalar()
        return round(float(v), 2) if v is not None else None
    antes, despues = prom("antes"), prom("despues")
    cambio_sat = round((despues - antes) / antes * 100, 1) if antes and despues else None

    # 2. Cuidadores recurrentes
    recurrentes = cert & cert_prev
    # 3. Recordación a tres meses (repaso a los 90 días)
    q90 = select(Repaso.acierto).where(Repaso.tipo == "90d", Repaso.respondido.is_(True))
    if ids:
        q90 = q90.where(Repaso.cuidador_id.in_(ids))
    r90 = [a for (a,) in db.execute(q90)]
    # 4. Uso activo (al menos un uso en los últimos 30 días)
    activos = {x for (x,) in db.execute(select(func.distinct(Uso.cuidador_id))
                                        .where(Uso.fecha >= hoy - timedelta(days=30), Uso.cuidador_id.in_(ids or [""])))}

    ent = db.get(Entidad, entidad_id) if entidad_id else None
    equipo = ent.equipo_servicio if ent else None
    activos_anio = {x for (x,) in db.execute(select(func.distinct(Asistencia.cuidador_id)).where(Asistencia.cuidador_id.in_(ids or [""])))}
    activos_anio |= {x for (x,) in db.execute(select(func.distinct(Practica.cuidador_id)).where(Practica.cuidador_id.in_(ids or [""])))}

    # dominio por habilidad (últimos 90 días) y temas débiles
    dom = {}
    for h in HABILIDADES:
        q = select(func.avg(Practica.puntaje)).where(Practica.habilidad == h, Practica.puntaje.is_not(None),
                                                     Practica.cuidador_id.in_(ids or [""]))
        v = db.execute(q).scalar()
        dom[h] = round(float(v), 2) if v is not None else None
    casos_debiles = Counter()
    for caso_id, punt in db.execute(select(Practica.caso_id, Practica.puntaje).where(Practica.cuidador_id.in_(ids or [""]),
                                                                                      Practica.puntaje < 0.6)):
        casos_debiles[caso_id] += 1

    meta_personas = round(equipo * config.META_PCT_ENTIDAD / 100) if equipo else None
    return {
        "entidad_id": entidad_id, "corte": hoy.isoformat(), "vigencia": anio, "cuidadores_con_acceso": n,
        "satisfaccion_servidores": {"antes": antes, "despues": despues, "cambio_pct": cambio_sat},
        "recurrentes": {"certificados_anio": len(cert), "con_certificacion_anterior": len(recurrentes),
                        "pct": _pct(len(recurrentes), len(cert))},
        "recordacion_3_meses": {"respondieron": len(r90), "recuerdan": sum(1 for a in r90 if a),
                                "pct": _pct(sum(1 for a in r90 if a), len(r90))},
        "uso_activo": {"activos_30_dias": len(activos), "con_acceso": n, "pct": _pct(len(activos), n)},
        "meta_entidad": {"equipo_servicio": equipo, "meta_pct": config.META_PCT_ENTIDAD, "meta_personas": meta_personas,
                         "certificados": len(cert), "avance_pct": _pct(len(cert), meta_personas) if meta_personas else None,
                         "cumple": (len(cert) >= meta_personas) if meta_personas else None,
                         "nota": None if equipo else "El tamaño del equipo de servicio lo tiene la Secretaría (base de ~2.000)."},
        "cobertura_pic": {"con_actividad": len(activos_anio), "equipo_servicio": equipo,
                          "pct": _pct(len(activos_anio), equipo) if equipo else None},
        "dominio_por_habilidad": dom,
        "casos_a_reforzar": [{"caso_id": k, "veces_bajo_60": v} for k, v in casos_debiles.most_common(5)],
    }


def fichas(db: Session, entidad_id: str | None, hoy: date | None = None) -> list[dict]:
    """Fichas técnicas listas para el Comité Institucional (trimestral), el PIC y el FURAG (anual)."""
    k = calcular(db, entidad_id, hoy)
    t = "trimestral (Comité Institucional de Gestión y Desempeño) y anual"
    return [
        {"codigo": "CC-01", "nombre": "Cambio en la satisfacción de los servidores",
         "formula": "(satisfacción después − satisfacción antes) / satisfacción antes × 100",
         "numerador": k["satisfaccion_servidores"]["despues"], "denominador": k["satisfaccion_servidores"]["antes"],
         "valor": k["satisfaccion_servidores"]["cambio_pct"], "unidad": "%", "periodicidad": t,
         "fuente": "Encuesta corta dentro de la app (antes y después)", "politica_mipg": "Talento humano (GETH)",
         "reemplaza": "La encuesta de satisfacción que hoy se manda aparte"},
        {"codigo": "CC-02", "nombre": "Porcentaje de Cuidadores recurrentes",
         "formula": "certificados del año con al menos una certificación anterior / certificados del año × 100",
         "numerador": k["recurrentes"]["con_certificacion_anterior"], "denominador": k["recurrentes"]["certificados_anio"],
         "valor": k["recurrentes"]["pct"], "unidad": "%", "periodicidad": "anual", "fuente": "Asistencia registrada en la app con el código o el QR de cada sesión",
         "politica_mipg": "Servicio a las Ciudadanías · CONPES D.C. 42 de 2026", "reemplaza": "El Forms de asistencia y el cruce manual en Excel"},
        {"codigo": "CC-03", "nombre": "Porcentaje que recuerda lo aprendido a los tres meses",
         "formula": "quienes aciertan el repaso de 90 días / quienes lo responden × 100",
         "numerador": k["recordacion_3_meses"]["recuerdan"], "denominador": k["recordacion_3_meses"]["respondieron"],
         "valor": k["recordacion_3_meses"]["pct"], "unidad": "%", "periodicidad": t, "fuente": "Repaso espaciado en la app",
         "politica_mipg": "Gestión del conocimiento y la innovación", "reemplaza": "Nada: hoy no se mide (solo la experiencia inmediata)"},
        {"codigo": "CC-04", "nombre": "Porcentaje de uso activo",
         "formula": "personas con al menos un uso en el mes / personas con acceso × 100",
         "numerador": k["uso_activo"]["activos_30_dias"], "denominador": k["uso_activo"]["con_acceso"],
         "valor": k["uso_activo"]["pct"], "unidad": "%", "periodicidad": "mensual", "fuente": "Actividad en la app",
         "politica_mipg": "Seguimiento y evaluación", "reemplaza": "No aplica todavía"},
        {"codigo": "CC-05", "nombre": "Avance hacia la meta de la entidad (% del equipo de servicio certificado)",
         "formula": "certificados de la vigencia / (equipo de servicio × meta %) × 100",
         "numerador": k["meta_entidad"]["certificados"], "denominador": k["meta_entidad"]["meta_personas"],
         "valor": k["meta_entidad"]["avance_pct"], "unidad": "%", "periodicidad": t, "fuente": "Asistencia + base de servidores de servicio",
         "politica_mipg": "Servicio a las Ciudadanías · CONPES D.C. 42 de 2026 (meta de entidades certificadas)",
         "reemplaza": "El conteo manual de certificados por entidad"},
        {"codigo": "CC-06", "nombre": "Cobertura del PIC en servicio a la ciudadanía",
         "formula": "servidores con al menos una actividad / equipo de servicio × 100",
         "numerador": k["cobertura_pic"]["con_actividad"], "denominador": k["cobertura_pic"]["equipo_servicio"],
         "valor": k["cobertura_pic"]["pct"], "unidad": "%", "periodicidad": "anual (PIC en línea, SIDEAP)",
         "fuente": "Asistencia y práctica en la app", "politica_mipg": "Talento humano (GETH) · PIC",
         "reemplaza": "El Forms de asistencia y la evidencia del PIC que hoy se arma a mano"},
    ]


def banco_de_retos(db: Session, entidad_id: str | None) -> dict:
    q = select(Reporte)
    if entidad_id:
        q = q.where(Reporte.entidad_id == entidad_id)
    reps = [r for (r,) in db.execute(q.order_by(Reporte.creado.desc()))]
    por_tipo = Counter(r.tipo for r in reps)
    por_hab = Counter(r.habilidad for r in reps if r.habilidad)
    return {"total": len(reps), "por_tipo": dict(por_tipo), "por_habilidad": dict(por_hab),
            "recientes": [{"id": r.id, "entidad_id": r.entidad_id, "tipo": r.tipo, "habilidad": r.habilidad,
                           "texto": r.texto, "fecha": r.creado.date().isoformat()} for r in reps[:12]]}
