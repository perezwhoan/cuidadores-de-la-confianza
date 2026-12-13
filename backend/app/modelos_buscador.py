"""Registro de búsquedas (C3) y su semilla de ejemplo.

Ley 1581: **no se guarda quién buscó**. Cada fila trae solo el término limpio (sin números largos ni
correos), el tema detectado, la entidad, el rol, la fecha y si hubo resultado. Al supervisor le llega
agregado por entidad y por tema.

`sembrar_buscador` crea búsquedas DE EJEMPLO (marcadas `es_ejemplo`), con fechas relativas a hoy, para que
el demo muestre la alerta roja de Movilidad («ciudadano agresivo por teléfono»)."""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import Boolean, DateTime, Integer, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from . import buscador
from .db import Base
from .modelos_reto import ahora_bogota


class Busqueda(Base):
    __tablename__ = "busqueda"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    termino: Mapped[str] = mapped_column(String(120))                  # normalizado y limpio
    tema: Mapped[str] = mapped_column(String(120), index=True)
    caso_sugerido: Mapped[str | None] = mapped_column(String(20), nullable=True)
    entidad_id: Mapped[str] = mapped_column(String(90), index=True)
    rol: Mapped[str] = mapped_column(String(20))
    fecha: Mapped[datetime] = mapped_column(DateTime, index=True)       # hora de Bogotá
    encontro: Mapped[bool] = mapped_column(Boolean)
    resultados: Mapped[int] = mapped_column(Integer, default=0)
    es_ejemplo: Mapped[bool] = mapped_column(Boolean, default=False)


def registrar_busqueda(db: Session, consulta: str, entidad_id: str, rol: str, r: dict | None = None,
                       fecha: datetime | None = None, es_ejemplo: bool = False) -> Busqueda:
    r = r or buscador.buscar(consulta, entidad_id)
    b = Busqueda(termino=buscador.limpiar_termino(consulta), tema=r["tema"], caso_sugerido=r["caso_sugerido"],
                 entidad_id=entidad_id, rol=rol, fecha=fecha or ahora_bogota(), encontro=bool(r["resultados"]),
                 resultados=len(r["resultados"]), es_ejemplo=es_ejemplo)
    db.add(b)
    return b


# (entidad, término, cuántas veces, hace cuántos días: desde, hasta) · TODO DE EJEMPLO
_SEMILLA = [
    ("SDM", "ciudadano agresivo por teléfono", 4, 0, 6),
    ("SDM", "persona grosera en la línea", 2, 1, 5),
    ("SDM", "me insultan por teléfono", 2, 0, 4),
    ("SDM", "usuario alterado por comparendo", 1, 2, 2),
    ("SDM", "fotomulta", 2, 1, 6),
    ("SDM", "vehículo en patios", 2, 3, 12),
    ("SDM", "la plataforma de pagos no carga", 3, 2, 20),
    ("SDM", "adulto mayor", 1, 4, 4),
    ("SDM", "pico y placa", 3, 1, 9),            # sin resultado: contenido por crear
    ("SDM", "ciudadano agresivo", 3, 14, 25),     # fuera de la ventana de 7 días
    ("UAECOBB", "norma de incendios", 3, 0, 5),
    ("UAECOBB", "concepto técnico", 2, 1, 6),
    ("UAECOBB", "familia afectada por incendio", 1, 2, 2),
    ("UAECOBB", "persona sorda", 1, 3, 3),
    ("UAECOBB", "hidrantes", 2, 2, 8),            # sin resultado
    ("SG", "población migrante", 2, 1, 6),
    ("SG", "persona en crisis", 1, 2, 2),
]


def sembrar_buscador(db: Session) -> None:
    Busqueda.__table__.create(bind=db.get_bind(), checkfirst=True)
    if db.execute(select(Busqueda.id).limit(1)).first():
        return
    ahora = ahora_bogota().replace(minute=0, second=0, microsecond=0)
    for eid, termino, veces, d0, d1 in _SEMILLA:
        r = buscador.buscar(termino, eid)
        for i in range(veces):
            dias = d0 + (d1 - d0) * i / max(1, veces - 1)
            f = ahora - timedelta(days=dias, hours=(i * 3) % 7)
            rol = "enlace" if (eid == "SG" or i % 5 == 4) else "cuidador"
            registrar_busqueda(db, termino, eid, "secretaria" if eid == "SG" else rol, r, fecha=f, es_ejemplo=True)
    db.commit()


__all__ = ["Busqueda", "registrar_busqueda", "sembrar_buscador"]
