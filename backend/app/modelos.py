"""Tablas. Ley 1581: aquí no hay datos de ciudadanos; del servidor, lo mínimo.
En producción el `id` del cuidador es el identificador de Entra ID; la cédula no se guarda en claro."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Entidad(Base):
    __tablename__ = "entidad"
    id: Mapped[str] = mapped_column(String(90), primary_key=True)          # sigla o código
    nombre: Mapped[str] = mapped_column(String(200))
    listos_certificarse_tablero: Mapped[int] = mapped_column(Integer, default=0)  # dato real agregado del Power BI público (corte 11/26)
    equipo_servicio: Mapped[int | None] = mapped_column(Integer, nullable=True)   # lo tiene la Secretaría (base de ~2.000); en el demo solo para las 2 entidades, marcado ejemplo
    con_paquete: Mapped[bool] = mapped_column(Boolean, default=False)


class Cuidador(Base):
    __tablename__ = "cuidador"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(120))
    entidad_id: Mapped[str] = mapped_column(ForeignKey("entidad.id"))
    vinculo: Mapped[str] = mapped_column(String(20))        # planta | contrato
    canal: Mapped[str] = mapped_column(String(20))          # presencial | telefonico | virtual | calle
    rol: Mapped[str] = mapped_column(String(20), default="cuidador")   # cuidador | enlace | secretaria
    puntos: Mapped[int] = mapped_column(Integer, default=0)
    racha: Mapped[int] = mapped_column(Integer, default=0)
    ultimo_dia: Mapped[date | None] = mapped_column(Date, nullable=True)
    niveles: Mapped[dict] = mapped_column(JSON, default=dict)   # {"tecnica": 1, "socioemocional": 1, "estrategica": 1}
    consentimiento: Mapped[bool] = mapped_column(Boolean, default=False)
    es_ejemplo: Mapped[bool] = mapped_column(Boolean, default=True)


class Sesion(Base):
    __tablename__ = "sesion"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200))
    modalidad: Mapped[str] = mapped_column(String(20))      # presencial | en_vivo | curso
    fecha: Mapped[date] = mapped_column(Date)
    habilidad: Mapped[str] = mapped_column(String(20))
    organiza: Mapped[str] = mapped_column(String(90), default="SG")   # SG = Secretaría General; o sigla de la entidad (autogestión)


class Asistencia(Base):
    __tablename__ = "asistencia"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    sesion_id: Mapped[int] = mapped_column(ForeignKey("sesion.id"))


class Practica(Base):
    __tablename__ = "practica"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    entidad_id: Mapped[str] = mapped_column(String(90))
    caso_id: Mapped[str] = mapped_column(String(20))
    habilidad: Mapped[str] = mapped_column(String(20))
    escenario: Mapped[dict] = mapped_column(JSON)
    respuesta: Mapped[str | None] = mapped_column(Text, nullable=True)
    evaluacion: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    puntaje: Mapped[float | None] = mapped_column(Float, nullable=True)   # 0..1
    proveedor: Mapped[str] = mapped_column(String(20), default="ejemplo")
    creada: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Repaso(Base):
    __tablename__ = "repaso"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    caso_id: Mapped[str] = mapped_column(String(20))
    tipo: Mapped[str] = mapped_column(String(5))            # 14d | 90d
    programado: Mapped[date] = mapped_column(Date)
    respondido: Mapped[bool] = mapped_column(Boolean, default=False)
    acierto: Mapped[bool | None] = mapped_column(Boolean, nullable=True)


class Reporte(Base):
    """«Me pasó esto». Sin datos del ciudadano."""
    __tablename__ = "reporte"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    entidad_id: Mapped[str] = mapped_column(String(90))
    tipo: Mapped[str] = mapped_column(String(10))           # tecnico | humano
    habilidad: Mapped[str | None] = mapped_column(String(20), nullable=True)
    protocolo: Mapped[str | None] = mapped_column(String(200), nullable=True)
    texto: Mapped[str] = mapped_column(Text)
    creado: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Insignia(Base):
    __tablename__ = "insignia"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    codigo: Mapped[str] = mapped_column(String(40))
    nombre: Mapped[str] = mapped_column(String(80))
    obtenida: Mapped[date] = mapped_column(Date)


class EncuestaServidor(Base):
    """Satisfacción del propio servidor con el entrenamiento (indicador 1 del reto)."""
    __tablename__ = "encuesta_servidor"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    momento: Mapped[str] = mapped_column(String(10))        # antes | despues
    puntaje: Mapped[float] = mapped_column(Float)            # 1..5
    fecha: Mapped[date] = mapped_column(Date)


class Uso(Base):
    __tablename__ = "uso"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    fecha: Mapped[date] = mapped_column(Date)
    accion: Mapped[str] = mapped_column(String(30))
