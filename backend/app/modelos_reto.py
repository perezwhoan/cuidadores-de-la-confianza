"""Tablas del frente «reto»: agenda de sesiones con código de asistencia y reservas de cupo.

La asistencia sigue en la tabla `asistencia` de siempre (así cuenta para la certificación y para las
fichas CC-02 y CC-06). Aquí solo va lo que la vuelve un registro sin Forms: el código de la sesión,
cuándo se registró cada persona y las reservas de las presenciales.

También trae `sembrar_reto`, la semilla de la agenda de ejemplo, que `semillas.sembrar()` llama al final."""
from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .db import Base
from .modelos import Asistencia, Cuidador, EncuestaServidor, Sesion

BOGOTA = timezone(timedelta(hours=-5))   # Colombia no cambia de horario


def hoy_bogota() -> date:
    return datetime.now(BOGOTA).date()


def ahora_bogota() -> datetime:
    return datetime.now(BOGOTA).replace(tzinfo=None)


class SesionAgenda(Base):
    """Lo que la agenda necesita saber de una sesión: hora, lugar, cupo y el código de asistencia."""
    __tablename__ = "reto_sesion_agenda"
    sesion_id: Mapped[int] = mapped_column(ForeignKey("sesion.id"), primary_key=True)
    hora: Mapped[str] = mapped_column(String(20), default="")           # «9:00 a. m.»
    lugar: Mapped[str] = mapped_column(String(200), default="")         # sede, Teams o Aula del Saber
    entidad_id: Mapped[str | None] = mapped_column(String(90), nullable=True)   # None = abierta a todo el Distrito
    cupo: Mapped[int | None] = mapped_column(Integer, nullable=True)    # solo presenciales
    codigo: Mapped[str | None] = mapped_column(String(12), nullable=True, index=True)
    abierta: Mapped[bool] = mapped_column(Boolean, default=False)       # el código recibe registros
    abierta_por: Mapped[str | None] = mapped_column(String(64), nullable=True)
    abierta_en: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    es_ejemplo: Mapped[bool] = mapped_column(Boolean, default=True)


class RegistroAsistencia(Base):
    """Cómo y cuándo quedó cada asistencia (reemplaza la fila del Forms)."""
    __tablename__ = "reto_registro_asistencia"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    asistencia_id: Mapped[int] = mapped_column(ForeignKey("asistencia.id"))
    sesion_id: Mapped[int] = mapped_column(ForeignKey("sesion.id"))
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    metodo: Mapped[str] = mapped_column(String(10), default="codigo")   # codigo | qr
    registrada: Mapped[datetime] = mapped_column(DateTime)


class Reserva(Base):
    __tablename__ = "reto_reserva"
    __table_args__ = (UniqueConstraint("sesion_id", "cuidador_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sesion_id: Mapped[int] = mapped_column(ForeignKey("sesion.id"))
    cuidador_id: Mapped[str] = mapped_column(ForeignKey("cuidador.id"))
    creada: Mapped[datetime] = mapped_column(DateTime)
    activa: Mapped[bool] = mapped_column(Boolean, default=True)


# ------------------------------------------------------------------ semilla de la agenda (de ejemplo)
def _siguiente(dia: date, weekday: int, despues_de: int = 1) -> date:
    d = dia + timedelta(days=despues_de)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    return d


def sembrar_reto(db: Session) -> None:
    """Agenda alrededor de hoy (hora de Bogotá), para que el demo siempre tenga «próximas sesiones»."""
    if db.execute(select(SesionAgenda).limit(1)).first():
        return
    rnd = random.Random(7)
    hoy = hoy_bogota()
    miercoles1 = _siguiente(hoy, 2)
    miercoles2 = miercoles1 + timedelta(days=7)
    agenda = [
        # (título, modalidad, fecha, hora, lugar, habilidad, organiza, entidad_id, cupo, reservas de ejemplo)
        ("Movilidad · Llamadas difíciles: la persona que llama por tercera vez", "presencial", hoy, "2:00 p. m.",
         "Sede de Movilidad · sala de capacitación [lugar de ejemplo]", "socioemocional", "SDM", "SDM", 30, 9),
        ("Bomberos · Explicar la autorrevisión sin asustar al comerciante", "presencial", hoy, "10:00 a. m.",
         "Estación de Bomberos [lugar de ejemplo]", "tecnica", "UAECOBB", "UAECOBB", 30, 6),
        ("Miércoles de Servicio en vivo · Lenguaje claro por teléfono", "en_vivo", miercoles1, "9:00 a. m.",
         "En línea · Microsoft Teams [enlace de ejemplo]", "tecnica", "SG", None, None, 0),
        ("Sesión presencial con enlaces · Personas alteradas o en crisis", "presencial", miercoles1 + timedelta(days=1), "8:00 a. m.",
         "Secretaría General · sala de entrenamiento [lugar de ejemplo]", "socioemocional", "SG", None, 30, 12),
        ("Sesión presencial con enlaces · Imprevistos en la fila", "presencial", miercoles1 + timedelta(days=5), "2:00 p. m.",
         "Red CADE · SuperCADE [punto de ejemplo]", "estrategica", "SG", None, 30, 28),
        ("Miércoles de Servicio en vivo · Cierre del año: lo que aprendimos", "en_vivo", miercoles2, "9:00 a. m.",
         "En línea · Microsoft Teams [enlace de ejemplo]", "estrategica", "SG", None, None, 0),
        ("Curso virtual · Módulo de comunicación efectiva", "curso", hoy, "A tu ritmo",
         "Aula del Saber Distrital (Moodle del DASCD)", "socioemocional", "SG", None, None, 0),
    ]
    gente = [c for (c,) in db.execute(select(Cuidador).where(Cuidador.rol == "cuidador", Cuidador.id.notlike("demo-%")))]
    ahora = ahora_bogota()
    for titulo, modalidad, fecha, hora, lugar, hab, organiza, ent, cupo, n_res in agenda:
        s = Sesion(titulo=titulo, modalidad=modalidad, fecha=fecha, habilidad=hab, organiza=organiza)
        db.add(s)
        db.flush()
        db.add(SesionAgenda(sesion_id=s.id, hora=hora, lugar=lugar, entidad_id=ent, cupo=cupo))
        candidatos = [c for c in gente if ent is None or c.entidad_id == ent]
        for c in rnd.sample(candidatos, min(n_res, len(candidatos))):
            db.add(Reserva(sesion_id=s.id, cuidador_id=c.id, creada=ahora - timedelta(days=rnd.randint(1, 6)), activa=True))
    # Los dos perfiles del demo empiezan sin encuesta, para que se vea el «antes» al entrar y el «después» al certificarse.
    for (e,) in db.execute(select(EncuestaServidor).where(EncuestaServidor.cuidador_id.in_(["demo-movilidad", "demo-bomberos"]))):
        db.delete(e)
    db.commit()


def registrar(db: Session, sesion_id: int, cuidador_id: str, metodo: str = "codigo") -> Asistencia:
    a = Asistencia(cuidador_id=cuidador_id, sesion_id=sesion_id)
    db.add(a)
    db.flush()
    db.add(RegistroAsistencia(asistencia_id=a.id, sesion_id=sesion_id, cuidador_id=cuidador_id, metodo=metodo,
                              registrada=ahora_bogota()))
    return a


__all__ = ["SesionAgenda", "RegistroAsistencia", "Reserva", "sembrar_reto", "registrar", "hoy_bogota", "ahora_bogota",
           "BOGOTA"]
