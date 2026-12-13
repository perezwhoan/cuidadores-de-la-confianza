"""Bienestar del servidor («Respira») y avatar con recompensas.

Respira es primer auxilio emocional de autocuidado: no diagnostica, no evalúa y no reemplaza a un
profesional. Es voluntario y anónimo frente a la entidad: solo se cuenta el uso agregado por entidad y
mes, para el plan de SST (Res. 2646 de 2008, art. 13 num. 4: actividades formativas continuas)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import get_db
from .modelos import Cuidador, Entidad, Insignia
from .modelos_bienestar import Avatar, UsoRespira

router = APIRouter(tags=["bienestar"])

MINIMO_GRUPO = 5   # por debajo de 5 usos en un mes, la entidad ve «menos de 5» (evita adivinar quién fue)
RECURSOS = ("respiracion", "tecnica_rapida", "rutas")


def _usuario(x_demo_usuario: str = Header(default="demo-movilidad"), db: Session = Depends(get_db)) -> Cuidador:
    c = db.get(Cuidador, x_demo_usuario)
    if not c:
        raise HTTPException(401, "Perfil no reconocido. En producción se entra con la cuenta de Microsoft del trabajo.")
    return c


# --------------------------------------------------------------------------- Respira
_TECNICAS = [
    {"codigo": "dedos", "titulo": "Presiona las yemas de los dedos",
     "como": "Junta la yema de cada dedo con la del pulgar, uno por uno, y presiona tres segundos. Hazlo despacio con las dos manos. Nadie lo nota, aunque tengas a la persona al frente."},
    {"codigo": "agua", "titulo": "Agua fría en las manos",
     "como": "Si puedes salir un momento, pasa agua fría por las manos y las muñecas durante unos segundos. Sécate despacio y vuelve."},
    {"codigo": "soltar", "titulo": "Suelta el aire más largo de lo que lo tomas",
     "como": "Toma aire por la nariz contando hasta 4 y suéltalo por la boca contando hasta 6. Tres veces bastan para bajar el ritmo."},
    {"codigo": "pausa", "titulo": "Una pausa corta, con apoyo",
     "como": "Si la situación te sobrepasó, pide a un compañero o a tu líder que te cubra un minuto. Pedirlo también es parte del protocolo de servicio."},
]


@router.get("/bienestar/respira")
def respira(c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    ent = db.get(Entidad, c.entidad_id)
    nombre_ent = ent.nombre if ent else "tu entidad"
    return {
        "ejercicios": [
            {"codigo": "446", "nombre": "Calma 4-4-6", "detalle": "Tomas aire en 4, lo sostienes en 4 y lo sueltas en 6.",
             "fases": [{"fase": "inhala", "seg": 4}, {"fase": "sosten", "seg": 4}, {"fase": "exhala", "seg": 6}]},
            {"codigo": "caja", "nombre": "Respiración en caja", "detalle": "Cuatro tiempos iguales: tomas, sostienes, sueltas y sostienes.",
             "fases": [{"fase": "inhala", "seg": 4}, {"fase": "sosten", "seg": 4}, {"fase": "exhala", "seg": 4}, {"fase": "sosten", "seg": 4}]},
        ],
        "tecnicas": _TECNICAS,
        "rutas": [
            {"codigo": "106", "nombre": "Línea 106 · «El poder de ser escuchado»", "telefono": "106",
             "detalle": "Escucha y orientación psicológica de la Secretaría Distrital de Salud. Gratis, las 24 horas, todos los días, desde cualquier teléfono en Bogotá.",
             "fuente": "bogota.gov.co, nota del 30 sep 2026", "verificado": True},
            {"codigo": "arl", "nombre": "La línea de tu ARL", "telefono": None,
             "detalle": f"[Número de la línea de apoyo de la ARL de {nombre_ent}: lo registra el enlace]. Si eres contratista, también te cubre la ARL a la que estás afiliado.",
             "fuente": "Res. 2764 de 2022, art. 7", "verificado": False},
            {"codigo": "entidad", "nombre": "Bienestar y SST de tu entidad", "telefono": None,
             "detalle": f"[Contacto de Talento Humano o del SG-SST de {nombre_ent}: lo registra el enlace].",
             "fuente": "Decreto 1072 de 2015", "verificado": False},
            {"codigo": "123", "nombre": "Emergencias · 123", "telefono": "123",
             "detalle": "Si tú u otra persona están en peligro ahora mismo.",
             "fuente": "bogota.gov.co, nota del 30 sep 2026", "verificado": True},
        ],
        "aviso": "Esto es autocuidado, no una consulta. No diagnostica ni reemplaza a un profesional. Si piensas en hacerte daño, llama ya al 106 o al 123.",
        "privacidad": "Nadie ve que entraste. Tu entidad solo ve cuántas veces se usó Respira en el mes, sin nombres, y solo si son 5 o más.",
    }


class UsoIn(BaseModel):
    recurso: Literal["respiracion", "tecnica_rapida", "rutas"]
    origen: Literal["inicio", "ayuda", "directo"] = "directo"


@router.post("/bienestar/respira/uso")
def registrar_uso_respira(body: UsoIn, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    """Suma 1 al contador de la entidad en el mes. No guarda quién, ni la hora, ni el día."""
    periodo = date.today().strftime("%Y-%m")
    fila = db.execute(select(UsoRespira).where(UsoRespira.entidad_id == c.entidad_id, UsoRespira.periodo == periodo,
                                               UsoRespira.recurso == body.recurso, UsoRespira.origen == body.origen,
                                               UsoRespira.es_ejemplo.is_(False))).scalar_one_or_none()
    if fila is None:
        fila = UsoRespira(entidad_id=c.entidad_id, periodo=periodo, recurso=body.recurso, origen=body.origen, veces=0, es_ejemplo=False)
        db.add(fila)
    fila.veces = (fila.veces or 0) + 1
    db.commit()
    return {"ok": True, "mensaje": "Gracias por cuidarte. Esto no queda a tu nombre."}


def _protegido(n: int) -> int | None:
    return n if n >= MINIMO_GRUPO else None


@router.get("/bienestar/respira/agregado")
def respira_agregado(entidad: str | None = None, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    """Para el plan de SST de la entidad y para la Secretaría. Solo cifras agregadas."""
    if c.rol not in ("enlace", "secretaria"):
        raise HTTPException(403, "Esta vista no es para tu rol.")
    if c.rol == "enlace":
        if entidad and entidad != c.entidad_id:
            raise HTTPException(403, "Solo ves el uso agregado de tu entidad.")
        entidad = c.entidad_id
    q = select(UsoRespira.entidad_id, UsoRespira.periodo, UsoRespira.recurso, UsoRespira.origen, func.sum(UsoRespira.veces))
    if entidad:
        q = q.where(UsoRespira.entidad_id == entidad)
    filas = db.execute(q.group_by(UsoRespira.entidad_id, UsoRespira.periodo, UsoRespira.recurso, UsoRespira.origen)).all()

    por_mes: dict[str, int] = {}
    por_recurso = {r: 0 for r in RECURSOS}
    por_entidad: dict[str, int] = {}
    desde_ayuda = total = 0
    for eid, periodo, recurso, origen, n in filas:
        n = int(n or 0)
        total += n
        por_mes[periodo] = por_mes.get(periodo, 0) + n
        por_recurso[recurso] = por_recurso.get(recurso, 0) + n
        por_entidad[eid] = por_entidad.get(eid, 0) + n
        if origen == "ayuda":
            desde_ayuda += n
    meses = [{"periodo": p, "veces": _protegido(v)} for p, v in sorted(por_mes.items())][-6:]
    out = {
        "entidad": entidad or "Distrito", "minimo_grupo": MINIMO_GRUPO,
        "total": _protegido(total),
        "por_mes": meses,
        "por_recurso": {r: _protegido(v) for r, v in por_recurso.items()},
        "desde_ayuda_en_caliente": _protegido(desde_ayuda),
        "incluye_ejemplo": True,
        "nota": "Sin nombres: no se guarda quién usó Respira ni cuándo exactamente. Por debajo de 5 usos se muestra «menos de 5».",
        "para_sst": "Si el uso sube en un mes, es señal para revisar cargas y turnos con el SG-SST y la ARL, no para buscar personas.",
    }
    if not entidad:
        nombres = {e.id: e.nombre for (e,) in db.execute(select(Entidad).where(Entidad.id.in_(list(por_entidad))))}
        out["por_entidad"] = sorted(({"id": k, "nombre": nombres.get(k, k), "veces": _protegido(v)} for k, v in por_entidad.items()),
                                    key=lambda x: -(x["veces"] or 0))
    return out


# --------------------------------------------------------------------------- avatar
COLORES = {"amarillo": "#FAB62D", "verde": "#01B973", "cielo": "#5BB5E8", "lila": "#A98BE0", "coral": "#FF8A7A", "menta": "#7ED9C9"}
GRUPO_CABEZA = {"gorra", "audifonos"}   # van en la cabeza: uno a la vez
# (codigo, nombre, tipo de requisito, valor, cómo se gana)
ACCESORIOS = [
    ("gorra", "Gorra del equipo", "base", None, "La tienes desde el primer día."),
    ("gafas", "Gafas de lectura", "puntos", 150, "Junta 150 puntos practicando."),
    ("chaqueta", "Chaqueta de Cuidador", "insignia", "primera_practica", "Haz tu primera práctica."),
    ("audifonos", "Audífonos de escucha", "insignia", "escucha_activa", "Saca 80 % o más en una práctica socioemocional."),
    ("megafono", "Megáfono de embajador", "insignia", "embajador", "Visita «Embajadores» y conoce el Distrito."),
    ("medalla", "Medalla de constancia", "insignia", "constancia", "Practica 5 días seguidos."),
    ("capa", "Capa de 500 puntos", "puntos", 500, "Junta 500 puntos."),
]


def _catalogo(db: Session, c: Cuidador) -> list[dict]:
    ins = {i for (i,) in db.execute(select(Insignia.codigo).where(Insignia.cuidador_id == c.id))}
    puntos, racha = c.puntos or 0, c.racha or 0
    out = []
    for cod, nombre, tipo, valor, como in ACCESORIOS:
        if tipo == "base":
            ok, prog = True, 1.0
        elif tipo == "puntos":
            ok, prog = puntos >= valor, min(1.0, puntos / valor)
        else:
            ok = valor in ins
            prog = 1.0 if ok else (min(0.99, racha / 5) if valor == "constancia" else 0.0)
        out.append({"codigo": cod, "nombre": nombre, "desbloqueado": ok, "como": como, "progreso": round(prog, 2),
                    "detalle_progreso": f"{min(puntos, valor)} de {valor} puntos" if tipo == "puntos" and not ok
                    else (f"{racha} de 5 días" if valor == "constancia" and not ok else None)})
    return out


def _avatar_dict(db: Session, c: Cuidador) -> dict:
    a = db.get(Avatar, c.id)
    cat = _catalogo(db, c)
    libres = {x["codigo"] for x in cat if x["desbloqueado"]}
    puestos = [x for x in (a.accesorios if a else ["gorra"]) if x in libres]
    return {"color": a.color if a else "amarillo", "accesorios": puestos, "colores": COLORES, "catalogo": cat,
            "grupo_cabeza": sorted(GRUPO_CABEZA), "guardado": a is not None,
            "desbloqueados": len(libres), "total": len(cat)}


@router.get("/yo/avatar")
def ver_avatar(c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    return _avatar_dict(db, c)


class AvatarIn(BaseModel):
    color: str
    accesorios: list[str] = []


@router.put("/yo/avatar")
def guardar_avatar(body: AvatarIn, c: Cuidador = Depends(_usuario), db: Session = Depends(get_db)):
    if body.color not in COLORES:
        raise HTTPException(422, "Ese color no está en la paleta.")
    libres = {x["codigo"] for x in _catalogo(db, c) if x["desbloqueado"]}
    pedidos = list(dict.fromkeys(body.accesorios))
    bloqueados = [x for x in pedidos if x not in libres]
    if bloqueados:
        raise HTTPException(422, f"Todavía no has desbloqueado: {', '.join(bloqueados)}.")
    if len(GRUPO_CABEZA.intersection(pedidos)) > 1:
        raise HTTPException(422, "La gorra y los audífonos van en la cabeza: elige uno.")
    a = db.get(Avatar, c.id)
    if a is None:
        a = Avatar(cuidador_id=c.id)
        db.add(a)
    a.color, a.accesorios = body.color, pedidos
    a.actualizado = datetime.now()
    db.commit()
    return _avatar_dict(db, c)
