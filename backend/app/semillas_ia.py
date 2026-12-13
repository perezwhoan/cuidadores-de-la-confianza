"""Semilla del frente de IA: más reportes «me pasó esto» DE EJEMPLO, para que el banco de retos agrupado en
temas tenga con qué trabajar en el demo. Son textos ficticios, sin datos de ciudadanos."""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import modelos_ia  # noqa: F401  (registra la tabla `conversacion` para create_all)
from .modelos import Cuidador, Reporte

_REPORTES_EJEMPLO = {
    "SDM": [
        ("tecnico", "tecnica", "El enlace para descargar el recibo del acuerdo de pago no abre desde el celular."),
        ("humano", "socioemocional", "Una señora lloraba porque le iban a cobrar una multa que no podía pagar y no la dejaba hablar."),
        ("humano", "estrategica", "Un lunes en la mañana llegó mucha gente por los patios y la fila salía hasta la calle."),
        ("humano", "tecnica", "Un señor creía que la fotomulta era un error y no entendía cómo se impugna."),
        ("tecnico", "tecnica", "El formulario de impugnación pide un documento que no explica dónde se consigue."),
    ],
    "UAECOBB": [
        ("humano", "socioemocional", "Un comerciante llegó gritando porque le dijeron que le iban a cerrar el local."),
        ("tecnico", "estrategica", "La plataforma para agendar la inspección se cae y la persona tiene que volver al día siguiente."),
        ("humano", "estrategica", "En la feria llegaron muchas más personas de las esperadas y solo había dos personas atendiendo."),
        ("humano", "tecnica", "Una persona mayor no entendía qué papeles le pedían para el concepto técnico."),
    ],
}


def sembrar_reportes(db: Session, hoy) -> None:
    rnd = random.Random(7)
    for eid, items in _REPORTES_EJEMPLO.items():
        gente = [x for (x,) in db.execute(select(Cuidador.id).where(Cuidador.entidad_id == eid, Cuidador.rol == "cuidador"))]
        if not gente:
            continue
        for tipo, hab, texto in items:
            db.add(Reporte(cuidador_id=rnd.choice(gente), entidad_id=eid, tipo=tipo, habilidad=hab, texto=texto,
                           creado=datetime.combine(hoy - timedelta(days=rnd.randint(1, 45)), datetime.min.time())))
    db.commit()
