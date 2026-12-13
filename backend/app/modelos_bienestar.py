"""Tablas de bienestar («Respira») y del avatar del cuidador.

Respira: Res. 2646 de 2008 (art. 11) y Res. 2764 de 2022 (art. 5) piden reserva de lo psicosocial.
Por eso aquí NO hay `cuidador_id`: solo se cuenta cuántas veces se usó, por entidad y por mes.
La entidad lo ve si el grupo llega a un mínimo de usos (ver `rutas_bienestar.MINIMO_GRUPO`)."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base


class UsoRespira(Base):
    """Contador agregado. Sin persona, sin hora, sin texto: entidad + mes + recurso + de dónde llegó."""
    __tablename__ = "uso_respira"
    __table_args__ = (UniqueConstraint("entidad_id", "periodo", "recurso", "origen", "es_ejemplo"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entidad_id: Mapped[str] = mapped_column(String(90))
    periodo: Mapped[str] = mapped_column(String(7))          # "2026-12": el mes, nunca el día
    recurso: Mapped[str] = mapped_column(String(20))         # respiracion | tecnica_rapida | rutas
    origen: Mapped[str] = mapped_column(String(10))          # inicio | ayuda | directo
    veces: Mapped[int] = mapped_column(Integer, default=0)
    es_ejemplo: Mapped[bool] = mapped_column(Boolean, default=False)


class Avatar(Base):
    """El personaje del cuidador. Es suyo y solo lo ve él (en su inicio y en su pasaporte)."""
    __tablename__ = "avatar"
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"), primary_key=True)
    color: Mapped[str] = mapped_column(String(20), default="amarillo")
    accesorios: Mapped[list] = mapped_column(JSON, default=list)
    actualizado: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


# Usos de ejemplo para que el panel del enlace muestre algo en el demo (DATOS DE EJEMPLO).
_USOS_EJEMPLO = {
    "SDM": {"2026-09": (14, 6, 2), "2026-10": (19, 9, 3), "2026-11": (23, 11, 4), "2026-12": (9, 5, 1)},
    "UAECOBB": {"2026-09": (3, 1, 0), "2026-10": (6, 2, 1), "2026-11": (8, 3, 1), "2026-12": (2, 1, 0)},
}


def sembrar_bienestar(db: Session) -> None:
    if db.execute(select(UsoRespira).limit(1)).first():
        return
    for eid, meses in _USOS_EJEMPLO.items():
        for periodo, (resp, tecnica, rutas) in meses.items():
            for recurso, n in (("respiracion", resp), ("tecnica_rapida", tecnica), ("rutas", rutas)):
                if n:
                    origen_ayuda = n // 3
                    db.add(UsoRespira(entidad_id=eid, periodo=periodo, recurso=recurso, origen="inicio", veces=n - origen_ayuda, es_ejemplo=True))
                    if origen_ayuda:
                        db.add(UsoRespira(entidad_id=eid, periodo=periodo, recurso=recurso, origen="ayuda", veces=origen_ayuda, es_ejemplo=True))
    # un avatar ya armado para el perfil de Bomberos (ejemplo), para que se vea la variedad
    if not db.get(Avatar, "demo-bomberos"):
        db.add(Avatar(cuidador_id="demo-bomberos", color="verde", accesorios=["gorra", "chaqueta"]))
    db.commit()
