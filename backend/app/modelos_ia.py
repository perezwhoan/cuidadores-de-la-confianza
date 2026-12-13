"""Tablas del frente de IA. La conversación de práctica es con una persona ficticia: no hay datos de ciudadanos."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Conversacion(Base):
    """Práctica conversacional: 2 o 3 turnos con la persona simulada. Se califica al final sobre la misma
    `Practica` (misma rúbrica, puntos, racha, insignias y validador)."""
    __tablename__ = "conversacion"
    practica_id: Mapped[int] = mapped_column(ForeignKey("practica.id"), primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    turnos: Mapped[list] = mapped_column(JSON, default=list)   # [{"quien": "ciudadano"|"servidor", "texto", "animo"?, "por_que"?}]
    animo: Mapped[int] = mapped_column(Integer, default=2)      # 0 muy alterada … 4 tranquila
    animo_inicial: Mapped[int] = mapped_column(Integer, default=2)
    terminada: Mapped[bool] = mapped_column(Boolean, default=False)
    proveedor: Mapped[str] = mapped_column(String(20), default="ejemplo")
    creada: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
