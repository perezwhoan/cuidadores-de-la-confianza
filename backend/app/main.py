"""API de «Cuidadores de la Confianza» · prototipo del GovTech Hackathon 2026 (no es un sitio oficial).

Identidad: en producción, Microsoft Entra ID (OIDC) con la cuenta de trabajo; el rol y la entidad
salen del directorio. En el demo, el encabezado `X-Demo-Usuario` elige uno de los perfiles de ejemplo."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import date

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import config, ia, indicadores, practica, semillas
from .contenidos import HABILIDADES, NIVELES, casos, casos_por_id, paquete, paquetes
from .db import SesionLocal, get_db
from .modelos import (Asistencia, Cuidador, EncuestaServidor, Entidad, Insignia, Practica, Repaso, Reporte, Sesion)

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def _vida(_app):
    semillas.crear_tablas()
    with SesionLocal() as db:
        semillas.sembrar(db)
    yield


app = FastAPI(lifespan=_vida, title="Cuidadores de la Confianza · API (prototipo)", version="0.1.0",
              description="Prototipo del GovTech Hackathon 2026 · no es un sitio oficial. Datos de personas: de ejemplo.")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGENES, allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
                   allow_methods=["*"], allow_headers=["*"])
config.STATIC.mkdir(parents=True, exist_ok=True)
from .rutas_bienestar import router as _router_bienestar  # noqa: E402  (bienestar y avatar)
app.include_router(_router_bienestar)
app.mount("/static", StaticFiles(directory=config.STATIC), name="static")
from .rutas_reto import router as _router_reto; app.include_router(_router_reto)   # frente «reto»: posición, encuesta y asistencia
from .rutas_buscador import router as _router_buscador; app.include_router(_router_buscador)   # buscador y alertas (ronda 2)


# --------------------------------------------------------------------------- identidad
def usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


def solo(*roles: str):
    def _dep(c: Cuidador = Depends(usuario)) -> Cuidador:
        if c.rol not in roles:
            raise HTTPException(403, "Esta vista no es para tu rol.")
        return c
    return _dep


# --------------------------------------------------------------------------- utilidades
@app.get("/salud")
def salud():
    import os
    prov = ia.proveedor()
    con_clave = bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")) and not getattr(prov, "sin_credenciales", False)
    real = "claude" if prov.nombre == "claude" and con_clave else "ejemplo"
    from . import croma
    return {"ok": True, "proveedor_ia": real, "modelo": config.CLAUDE_MODEL if real == "claude" else None,
            # Croma: solo si hay token (nunca el valor) y si se usa de verdad (hace falta también la clave de Claude).
            "croma": {"configurado": croma.configurado(), "activo": real == "claude" and croma.configurado(),
                      "servidor": config.CROMA_MCP_URL},
            "aviso": "Prototipo · GovTech Hackathon 2026 · no es un sitio oficial"}


@app.get("/demo/perfiles")
def perfiles():
    return [{"id": k, **{x: v[x] for x in ("nombre", "entidad_id", "rol", "canal")}} for k, v in semillas.PERFILES_DEMO.items()]


@app.post("/demo/reiniciar")
def reiniciar():
    semillas.reiniciar()
    with SesionLocal() as db:
        semillas.sembrar(db)
    return {"ok": True}


# --------------------------------------------------------------------------- el cuidador
def _certificacion(db: Session, c: Cuidador) -> dict:
    n = db.execute(select(func.count(func.distinct(Asistencia.sesion_id))).join(Sesion, Sesion.id == Asistencia.sesion_id)
                   .where(Asistencia.cuidador_id == c.id, Sesion.fecha >= date(config.VIGENCIA, 1, 1))).scalar() or 0
    return {"sesiones_vigencia": n, "requeridas": config.SESIONES_PARA_CERTIFICAR,
            "certificado": n >= config.SESIONES_PARA_CERTIFICAR, "faltan": max(0, config.SESIONES_PARA_CERTIFICAR - n),
            "vence": f"{config.VIGENCIA}-12-31"}


@app.get("/yo")
def yo(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    ent = db.get(Entidad, c.entidad_id)
    ins = [{"codigo": i.codigo, "nombre": i.nombre, "fecha": i.obtenida.isoformat()}
           for (i,) in db.execute(select(Insignia).where(Insignia.cuidador_id == c.id))]
    pendientes = db.execute(select(func.count(Repaso.id)).where(Repaso.cuidador_id == c.id, Repaso.respondido.is_(False),
                                                                  Repaso.programado <= date.today())).scalar()
    return {"id": c.id, "nombre": c.nombre, "rol": c.rol, "canal": c.canal, "vinculo": c.vinculo,
            "entidad": {"id": ent.id, "nombre": ent.nombre} if ent else None,
            "puntos": c.puntos, "racha": c.racha,
            "niveles": {h: {"nivel": n, "nombre": NIVELES[n]} for h, n in (c.niveles or {}).items()},
            "insignias": ins, "repasos_pendientes": pendientes, "certificacion": _certificacion(db, c),
            "es_ejemplo": c.es_ejemplo}


@app.get("/yo/trayectoria")
def trayectoria(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    ses = [{"fecha": s.fecha.isoformat(), "titulo": s.titulo, "modalidad": s.modalidad, "habilidad": s.habilidad, "organiza": s.organiza}
           for (s,) in db.execute(select(Sesion).join(Asistencia, Asistencia.sesion_id == Sesion.id)
                                  .where(Asistencia.cuidador_id == c.id).order_by(Sesion.fecha.desc()))]
    pr = [{"id": p.id, "fecha": p.creada.date().isoformat(), "caso_id": p.caso_id, "habilidad": p.habilidad,
           "protocolo": casos_por_id()[p.caso_id]["protocolo"], "puntaje": p.puntaje}
          for (p,) in db.execute(select(Practica).where(Practica.cuidador_id == c.id, Practica.puntaje.is_not(None))
                                 .order_by(Practica.creada.desc()).limit(20))]
    return {"sesiones": ses, "practicas": pr, "certificacion": _certificacion(db, c),
            "dominio": practica.dominio_por_habilidad(db, c.id),
            "pasaporte": {"titular": c.nombre, "nota": "Tu trayectoria es tuya: te sigue si cambias de entidad."}}


@app.get("/yo/recomendaciones")
def recomendaciones(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    return practica.recomendar(db, c)


class PedirPractica(BaseModel):
    habilidad: str | None = Field(default=None, description="tecnica | socioemocional | estrategica")
    caso_id: str | None = None


@app.post("/practica")
def nueva_practica(body: PedirPractica | None = None, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    body = body or PedirPractica()
    if body.habilidad and body.habilidad not in HABILIDADES:
        raise HTTPException(422, "Habilidad no válida")
    if body.caso_id and body.caso_id not in casos_por_id():
        raise HTTPException(404, "Caso no encontrado")
    p = practica.crear_practica(db, c, body.habilidad, body.caso_id)
    caso = casos_por_id()[p.caso_id]
    return {"id": p.id, "escenario": p.escenario, "caso_id": p.caso_id, "habilidad": p.habilidad,
            "habilidad_nombre": HABILIDADES[p.habilidad], "protocolo": caso["protocolo"],
            "entidad": c.entidad_id, "proveedor": p.proveedor}


class Respuesta(BaseModel):
    texto: str = Field(min_length=10, max_length=3000)


@app.post("/practica/{pid}/respuesta")
def responder(pid: int, body: Respuesta, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    p = db.get(Practica, pid)
    if not p or p.cuidador_id != c.id:
        raise HTTPException(404, "Práctica no encontrada")
    if p.puntaje is not None:
        raise HTTPException(409, "Esta práctica ya fue respondida")
    return practica.responder(db, c, p, body.texto)


@app.get("/repaso")
def repaso(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    rs = [r for (r,) in db.execute(select(Repaso).where(Repaso.cuidador_id == c.id, Repaso.respondido.is_(False),
                                                        Repaso.programado <= date.today()).order_by(Repaso.programado))]
    out = []
    for r in rs:
        q = practica.pregunta_repaso(r)
        q.pop("_correcta")
        out.append(q)
    return out


class RespuestaRepaso(BaseModel):
    opcion: int = Field(ge=0, le=5)


@app.post("/repaso/{rid}")
def responder_repaso(rid: int, body: RespuestaRepaso, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    r = db.get(Repaso, rid)
    if not r or r.cuidador_id != c.id or r.respondido:
        raise HTTPException(404, "Repaso no disponible")
    return practica.responder_repaso(db, c, r, body.opcion)


@app.get("/guias")
def guias():
    out = []
    for x in casos():
        video = config.STATIC / "guias" / f"{x['id']}.mp4"
        out.append({"caso_id": x["id"], "protocolo": x["protocolo"], "poblacion": x["canal_o_poblacion"],
                    "habilidad": x["habilidad"], "pasos": x["que_hace_bien_el_servidor"], "no_hacer": x["errores_a_evitar"],
                    "fuente": x["fuente"], "video": f"/static/guias/{x['id']}.mp4" if video.exists() else None})
    return out


@app.get("/guias/{caso_id}")
def guia(caso_id: str):
    for g in guias():
        if g["caso_id"] == caso_id:
            return g
    raise HTTPException(404, "Guía no encontrada")


class PedirAyuda(BaseModel):
    situacion: str = Field(min_length=10, max_length=1000)


@app.post("/ayuda")
def ayuda(body: PedirAyuda, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    caso = ia.caso_mas_parecido(body.situacion, casos())
    tarjeta = ia.proveedor().ayuda(body.situacion, caso)
    practica.registrar_uso(db, c.id, "ayuda")
    db.commit()
    return {"protocolo": caso["protocolo"], "fuente": caso["fuente"], "caso_id": caso["id"], **tarjeta,
            "aviso": "Apoyo basado en el Manual v3. Si hay riesgo para la vida, escala de inmediato."}


class NuevoReporte(BaseModel):
    texto: str = Field(min_length=10, max_length=1500)


@app.post("/reportes")
def reportar(body: NuevoReporte, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    cl = ia.proveedor().clasificar_reporte(body.texto)
    r = Reporte(cuidador_id=c.id, entidad_id=c.entidad_id, tipo=cl["tipo"], habilidad=cl["habilidad"], texto=cl.get("resumen") or body.texto)
    db.add(r)
    nueva = practica._dar_insignia(db, c, "reportero", date.today())
    practica.registrar_uso(db, c.id, "reporte")
    db.commit()
    return {"id": r.id, "tipo": r.tipo, "habilidad": r.habilidad, "resumen": r.texto, "insignia_nueva": nueva,
            "gracias": "Gracias. Esto llega al banco de retos de tu entidad y de la Secretaría."}


class Encuesta(BaseModel):
    momento: str = Field(pattern="^(antes|despues)$")
    puntaje: float = Field(ge=1, le=5)


@app.post("/yo/encuesta")
def encuesta(body: Encuesta, c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    db.add(EncuestaServidor(cuidador_id=c.id, momento=body.momento, puntaje=body.puntaje, fecha=date.today()))
    db.commit()
    return {"ok": True}


@app.get("/logros")
def logros(c: Cuidador = Depends(usuario), db: Session = Depends(get_db)):
    """Embajadores: cada entidad comparte su misión y sus logros; quien lleva chaqueta orienta sobre todo el Distrito."""
    practica.registrar_uso(db, c.id, "embajador")
    nueva = practica._dar_insignia(db, c, "embajador", date.today())
    db.commit()
    return {"entidades": [{"id": p["id"], "nombre": p["nombre"], "mision": p["mision"], "microcharla": p["microcharla"],
                           "logros": p["logros_ejemplo"], "tramites": p["tramites_frecuentes"]} for p in paquetes().values()],
            "insignia_nueva": nueva}


# --------------------------------------------------------------------------- la entidad (enlace)
@app.get("/entidades/{eid}/panel")
def panel_entidad(eid: str, c: Cuidador = Depends(solo("enlace", "secretaria")), db: Session = Depends(get_db)):
    if c.rol == "enlace" and c.entidad_id != eid:
        raise HTTPException(403, "Solo ves el panel de tu entidad.")
    ent = db.get(Entidad, eid)
    if not ent:
        raise HTTPException(404, "Entidad no encontrada")
    k = indicadores.calcular(db, eid)
    # el enlace ve a su gente para gestionar la certificación (no puntajes de cada práctica)
    gente = []
    ids = [x for (x,) in db.execute(select(Cuidador.id).where(Cuidador.entidad_id == eid, Cuidador.rol == "cuidador"))]
    cert = indicadores.certificados(db, ids, config.VIGENCIA)
    for (p,) in db.execute(select(Cuidador).where(Cuidador.id.in_(ids)).order_by(Cuidador.nombre)):
        gente.append({"id": p.id, "nombre": p.nombre, "canal": p.canal, "vinculo": p.vinculo,
                      "certificado": p.id in cert, "racha": p.racha, "es_ejemplo": p.es_ejemplo})
    return {"entidad": {"id": ent.id, "nombre": ent.nombre, "listos_tablero_11_26": ent.listos_certificarse_tablero},
            "indicadores": k, "fichas": indicadores.fichas(db, eid), "gente": gente,
            "banco_de_retos": indicadores.banco_de_retos(db, eid), "paquete": paquete(eid)}


# --------------------------------------------------------------------------- la Secretaría General
@app.get("/distrito/panel")
def panel_distrito(c: Cuidador = Depends(solo("secretaria")), db: Session = Depends(get_db)):
    ents = []
    for (e,) in db.execute(select(Entidad).order_by(Entidad.listos_certificarse_tablero.desc())):
        fila = {"id": e.id, "nombre": e.nombre, "listos_tablero_11_26": e.listos_certificarse_tablero, "con_paquete": e.con_paquete}
        if e.con_paquete:
            k = indicadores.calcular(db, e.id)
            fila["indicadores"] = {"avance_meta_pct": k["meta_entidad"]["avance_pct"], "uso_activo_pct": k["uso_activo"]["pct"],
                                   "recordacion_pct": k["recordacion_3_meses"]["pct"], "dominio": k["dominio_por_habilidad"]}
        ents.append(fila)
    return {"aviso": "Agregados por entidad. El detalle por persona solo lo ve su enlace para la certificación.",
            "total_listos_tablero_11_26": 1621,
            "fuente_tablero": "Tablero público de Power BI de Cuidadores de la Confianza, corte 11/26 (personas únicas).",
            "indicadores_distrito": indicadores.calcular(db, None), "fichas": indicadores.fichas(db, None),
            "entidades": ents, "banco_de_retos": indicadores.banco_de_retos(db, None)}


@app.get("/indicadores")
def fichas(entidad: str | None = None, formato: str = "json", c: Cuidador = Depends(solo("enlace", "secretaria")),
           db: Session = Depends(get_db)):
    if c.rol == "enlace":
        entidad = c.entidad_id
    fs = indicadores.fichas(db, entidad)
    if formato == "csv":
        cols = ["codigo", "nombre", "formula", "numerador", "denominador", "valor", "unidad", "periodicidad", "fuente", "politica_mipg", "reemplaza"]
        lineas = [";".join(cols)] + [";".join("" if f[k] is None else str(f[k]).replace(";", ",") for k in cols) for f in fs]
        return PlainTextResponse("\n".join(lineas), media_type="text/csv; charset=utf-8")
    return {"entidad": entidad or "Distrito", "corte": date.today().isoformat(), "fichas": fs}


from .rutas_ia import router as router_ia  # noqa: E402  (frente IA)
app.include_router(router_ia)
from .rutas_malla import router as router_malla  # noqa: E402  (Malla: el mapa de estudios)
app.include_router(router_malla)
from .rutas_amador import router as router_amador  # noqa: E402  (Amador, el embajador: chat para situaciones difíciles)
app.include_router(router_amador)
