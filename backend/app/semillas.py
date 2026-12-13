"""Datos para el demo.

REALES y agregados (sin personas): las 57 entidades con sus «listos para certificarse» del tablero
público de Power BI (corte 11/26) y los 26 casos del Manual v3.
DE EJEMPLO (marcados `es_ejemplo`): las personas, sus asistencias, prácticas, repasos, reportes y
encuestas. Son ficticias; la semilla es fija para que el demo sea igual cada vez."""
from __future__ import annotations

import csv
import random
import re
import unicodedata
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config
from .contenidos import casos
from .db import Base, engine
from .modelos import (Asistencia, Cuidador, EncuestaServidor, Entidad, Insignia, Practica, Repaso, Reporte,
                      Sesion, Uso)
from .practica import INSIGNIAS
from .modelos_reto import sembrar_reto   # frente «reto»: agenda, asistencia con código y reservas
from . import semillas_ia  # frente IA: tabla de conversación y reportes de ejemplo
from .modelos_bienestar import sembrar_bienestar  # noqa: E402  (crea las tablas de bienestar y su semilla)
from .modelos_buscador import sembrar_buscador  # noqa: E402  (registro de búsquedas de ejemplo, ronda 2)

HOY = date(2026, 12, 12)   # fecha del demo (el reloj del evento)
_ALIAS = {"Secretaría General Alcaldía Mayor de Bogotá": "SG"}
_EQUIPO_EJEMPLO = {"SDM": 120, "UAECOBB": 60}   # tamaño del equipo de servicio: DATO DE EJEMPLO
PERFILES_DEMO = {
    "demo-movilidad": dict(nombre="Laura Gómez", entidad_id="SDM", vinculo="contrato", canal="telefonico", rol="cuidador"),
    "demo-bomberos": dict(nombre="Andrés Rincón", entidad_id="UAECOBB", vinculo="planta", canal="presencial", rol="cuidador"),
    "demo-enlace-sdm": dict(nombre="Marcela Duarte", entidad_id="SDM", vinculo="planta", canal="presencial", rol="enlace"),
    "demo-enlace-bomberos": dict(nombre="Julián Pardo", entidad_id="UAECOBB", vinculo="planta", canal="presencial", rol="enlace"),
    "demo-secretaria": dict(nombre="Equipo de Entrenamiento", entidad_id="SG", vinculo="planta", canal="presencial", rol="secretaria"),
}
_NOMBRES = ["Diana", "Carlos", "Paola", "Jorge", "Natalia", "Felipe", "Sandra", "Óscar", "Lina", "Camilo", "Adriana",
            "Mauricio", "Viviana", "Hernán", "Catalina", "Iván", "Yuliana", "Sergio", "Mónica", "Esteban", "Luisa",
            "Ricardo", "Tatiana", "Wilson", "Ximena", "Fabián", "Johana", "Nelson"]
_APELLIDOS = ["Rojas", "Martínez", "Castro", "Moreno", "Vargas", "Suárez", "Ortiz", "Peña", "Cárdenas", "Medina",
              "Salazar", "Forero", "Gil", "Bernal", "Quintero", "Ávila"]
_REPORTES = {
    "SDM": [("tecnico", "estrategica", "La plataforma de pagos se cae a mitad del trámite y la persona tiene que volver a empezar."),
            ("humano", "socioemocional", "Un ciudadano llamó por tercera vez por el mismo comparendo y estaba muy alterado."),
            ("tecnico", "tecnica", "El texto del formulario de acuerdo de pago no explica qué documento subir."),
            ("humano", "estrategica", "Llegaron muchas más personas de lo normal por los patios y no sabíamos cómo organizar la fila.")],
    "UAECOBB": [("humano", "socioemocional", "Una familia llegó muy afectada después de un incendio pidiendo un documento para el seguro."),
                ("tecnico", "tecnica", "El enlace para pedir la visita del concepto técnico no carga en el celular."),
                ("humano", "tecnica", "Un comerciante no entendía qué es la autorrevisión y creía que le iban a cerrar el local.")],
}


def _slug(nombre: str) -> str:
    if nombre in _ALIAS:
        return _ALIAS[nombre]
    partes = nombre.split(" - ")
    if len(partes) > 1:
        return re.sub(r"[^A-Za-z0-9]", "", partes[1])[:40]
    t = unicodedata.normalize("NFD", nombre)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-").upper()[:80]


def crear_tablas() -> None:
    Base.metadata.create_all(engine)


def reiniciar() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def sembrar(db: Session) -> bool:
    if db.execute(select(Entidad).limit(1)).first():
        sembrar_buscador(db)   # una base que ya existía también recibe las búsquedas de ejemplo (solo si está vacía)
        return False
    rnd = random.Random(42)

    # 1. Entidades (dato real agregado del tablero público)
    with open(config.DATA / "entidades_listos_2026-11.csv", encoding="utf-8-sig") as f:
        vistos: set[str] = set()
        for fila in csv.DictReader(f):
            eid = _slug(fila["entidad"])
            while eid in vistos:
                eid += "-2"
            vistos.add(eid)
            db.add(Entidad(id=eid, nombre=fila["entidad"], listos_certificarse_tablero=int(fila["servidores_listos_para_certificarse_2026"]),
                           equipo_servicio=_EQUIPO_EJEMPLO.get(eid), con_paquete=eid in _EQUIPO_EJEMPLO))
    db.flush()

    # 2. Sesiones: 116 en 2026 (como el tablero) y 30 en 2025
    def sesiones(anio: int, total: int, inicio: date) -> list[Sesion]:
        out = []
        tipos = ["en_vivo"] * 6 + ["presencial"] * 3 + ["curso"]
        habs = ["tecnica", "socioemocional", "estrategica"]
        for i in range(total):
            d = inicio + timedelta(days=int(i * (260 / total)))
            modalidad = tipos[i % len(tipos)]
            organiza = "SG"
            if anio == 2026 and i in (40, 77):
                organiza = "SDM"          # autogestión: la entidad organiza su propia sesión
            if anio == 2026 and i in (55, 96):
                organiza = "UAECOBB"
            titulo = {"en_vivo": "Miércoles de Servicio", "presencial": "Sesión presencial con enlaces", "curso": "Módulo del curso (Aula del Saber)"}[modalidad]
            s = Sesion(titulo=f"{titulo} #{i + 1}", modalidad=modalidad, fecha=d, habilidad=habs[i % 3], organiza=organiza)
            db.add(s)
            out.append(s)
        return out
    s2026 = sesiones(2026, 116, date(2026, 3, 4))
    s2025 = sesiones(2025, 30, date(2025, 3, 5))
    db.flush()

    # 3. Personas: perfiles del demo + cuidadores de ejemplo en las dos entidades con paquete
    personas: list[Cuidador] = []
    for pid, d in PERFILES_DEMO.items():
        c = Cuidador(id=pid, niveles={"tecnica": 1, "socioemocional": 1, "estrategica": 1}, consentimiento=True, **d)
        db.add(c)
        if d["rol"] == "cuidador":
            personas.append(c)
    for eid, n, canales in (("SDM", 24, ["telefonico"] * 3 + ["presencial", "virtual"]), ("UAECOBB", 16, ["presencial", "presencial", "calle", "virtual"])):
        for k in range(n):
            c = Cuidador(id=f"{eid.lower()}-{k + 1:02d}", nombre=f"{rnd.choice(_NOMBRES)} {rnd.choice(_APELLIDOS)}", entidad_id=eid,
                         vinculo=rnd.choice(["contrato", "contrato", "planta"]), canal=rnd.choice(canales), rol="cuidador",
                         niveles={"tecnica": 1, "socioemocional": 1, "estrategica": 1}, consentimiento=True)
            db.add(c)
            personas.append(c)
    db.flush()

    # 4. Asistencias (≈ la mitad certificada en 2026; ≈ 30 % ya lo estaba en 2025)
    for c in personas:
        n26 = rnd.choice([0, 1, 2, 3, 3, 4, 4, 5, 6]) if c.id not in PERFILES_DEMO else 2
        for s in rnd.sample(s2026, n26):
            db.add(Asistencia(cuidador_id=c.id, sesion_id=s.id))
        if rnd.random() < 0.3:
            for s in rnd.sample(s2025, 3):
                db.add(Asistencia(cuidador_id=c.id, sesion_id=s.id))

    # 5. Prácticas de los últimos 60 días (Movilidad más floja en lo socioemocional; Bomberos en lo estratégico)
    debil = {"SDM": "socioemocional", "UAECOBB": "estrategica"}
    todos = casos()
    for c in personas:
        n = rnd.randint(0, 10) if c.id not in PERFILES_DEMO else 6
        for _ in range(n):
            caso = rnd.choice(todos)
            base = 0.55 if caso["habilidad"] == debil[c.entidad_id] else 0.8
            punt = max(0.0, min(1.0, round(rnd.gauss(base, 0.15), 2)))
            cuando = datetime.combine(HOY - timedelta(days=rnd.randint(1, 60)), datetime.min.time()) + timedelta(hours=rnd.randint(8, 16))
            db.add(Practica(cuidador_id=c.id, entidad_id=c.entidad_id, caso_id=caso["id"], habilidad=caso["habilidad"],
                            escenario={"titulo": caso["protocolo"], "situacion": caso["caso_resumen"], "es_ejemplo": True},
                            respuesta="(práctica de ejemplo)", evaluacion=None, puntaje=punt, proveedor="ejemplo", creada=cuando))
            c.puntos = (c.puntos or 0) + 10 + round(punt * 40)
        c.racha = rnd.randint(0, 6) if c.id not in PERFILES_DEMO else 4
        c.ultimo_dia = HOY - timedelta(days=1) if c.racha else None

    # 6. Repasos: 14 días y 90 días respondidos (recordación) + algunos pendientes para los perfiles del demo
    for c in personas:
        for _ in range(rnd.randint(0, 3)):
            caso = rnd.choice(todos)
            db.add(Repaso(cuidador_id=c.id, caso_id=caso["id"], tipo="14d", programado=HOY - timedelta(days=rnd.randint(1, 40)),
                          respondido=True, acierto=rnd.random() < 0.78))
        for _ in range(rnd.randint(0, 2)):
            caso = rnd.choice(todos)
            db.add(Repaso(cuidador_id=c.id, caso_id=caso["id"], tipo="90d", programado=HOY - timedelta(days=rnd.randint(1, 60)),
                          respondido=True, acierto=rnd.random() < 0.62))
    for pid in ("demo-movilidad", "demo-bomberos"):
        for tipo, caso in (("14d", rnd.choice(todos)), ("90d", rnd.choice(todos))):
            db.add(Repaso(cuidador_id=pid, caso_id=caso["id"], tipo=tipo, programado=HOY, respondido=False))

    # 7. Encuesta del servidor (antes, en marzo; después, en noviembre)
    for c in personas:
        if rnd.random() < 0.7:
            db.add(EncuestaServidor(cuidador_id=c.id, momento="antes", puntaje=round(min(5, max(1, rnd.gauss(3.5, 0.6))), 1), fecha=date(2026, 3, 10)))
        if rnd.random() < 0.6:
            db.add(EncuestaServidor(cuidador_id=c.id, momento="despues", puntaje=round(min(5, max(1, rnd.gauss(4.1, 0.5))), 1), fecha=date(2026, 11, 20)))

    # 8. Uso en los últimos 30 días (≈ 70 %)
    for c in personas:
        if rnd.random() < 0.7 or c.id in PERFILES_DEMO:
            for _ in range(rnd.randint(1, 8)):
                db.add(Uso(cuidador_id=c.id, fecha=HOY - timedelta(days=rnd.randint(0, 29)), accion="practica"))

    # 9. Reportes «me pasó esto» (sin datos de ciudadanos)
    for eid, items in _REPORTES.items():
        gente = [c for c in personas if c.entidad_id == eid]
        for tipo, hab, texto in items:
            autor = rnd.choice(gente)
            db.add(Reporte(cuidador_id=autor.id, entidad_id=eid, tipo=tipo, habilidad=hab, texto=texto,
                           creado=datetime.combine(HOY - timedelta(days=rnd.randint(1, 30)), datetime.min.time())))

    # 10. Insignias de ejemplo
    for c in personas:
        if (c.puntos or 0) > 0:
            db.add(Insignia(cuidador_id=c.id, codigo="primera_practica", nombre=INSIGNIAS["primera_practica"], obtenida=HOY - timedelta(days=30)))
    db.commit()

    # niveles iniciales según el dominio de ejemplo (sin pasar del nivel 2)
    from .practica import dominio_por_habilidad
    for c in personas:
        dom = dominio_por_habilidad(db, c.id)
        c.niveles = {h: (2 if (v or 0) >= 0.8 else 1) for h, v in dom.items()}
    db.commit()
    sembrar_reto(db)
    semillas_ia.sembrar_reportes(db, HOY)
    sembrar_bienestar(db)
    sembrar_buscador(db)
    return True
