"""Pruebas del frente de IA, sin llamadas reales a la API: respaldo local de punta a punta y, con un Claude
simulado, que la salida estructurada se valida y que se cae al respaldo cuando viene mal."""
import os
import pathlib
import tempfile

os.environ.setdefault("DATABASE_URL", f"sqlite:///{pathlib.Path(tempfile.mkdtemp(), 'test_ia.db').as_posix()}")
os.environ["PROVEEDOR_IA"] = "ejemplo"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import ia, ia_asistentes as asis  # noqa: E402
from app.contenidos import casos, casos_por_id  # noqa: E402
from app.main import app  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}
ANDRES = {"X-Demo-Usuario": "demo-bomberos"}
ENLACE = {"X-Demo-Usuario": "demo-enlace-sdm"}
SG = {"X-Demo-Usuario": "demo-secretaria"}

BUENO = ("Buenos días, entiendo lo que me cuenta y lamento la situación. Vamos a revisarlo juntos: primero le explico "
         "el paso siguiente con calma y le doy el turno prioritario.")
MALO = "No es mi problema, cálmese y vuelva mañana."


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def claude_falso(monkeypatch):
    """Un ClaudeProveedor sin red: `_json` devuelve lo que la prueba le ponga en `respuestas`."""
    falso = object.__new__(ia.ClaudeProveedor)
    falso.sin_credenciales = False
    falso.ultimo_origen = "ejemplo"
    falso.respaldo = ia.EjemploProveedor()
    falso.respuestas = []
    falso.llamadas = []

    def _json(prompt, esquema, max_tokens=4000):
        falso.llamadas.append((prompt, esquema))
        r = falso.respuestas.pop(0) if falso.respuestas else None
        falso.ultimo_origen = "claude" if r else "ejemplo"
        return r
    falso._json = _json
    monkeypatch.setattr(ia, "_proveedor", falso)
    yield falso


# --------------------------------------------------------------------------- práctica conversacional
def test_conversacion_de_punta_a_punta_con_respaldo_local(cli):
    antes = cli.get("/yo", headers=LAURA).json()
    p = cli.post("/conversacion", json={"habilidad": "socioemocional"}, headers=LAURA).json()
    assert p["turnos"][0]["quien"] == "ciudadano" and p["turnos"][0]["texto"]
    assert p["animo"] == 1 and p["puede_responder"] and not p["puede_terminar"]
    assert cli.post(f"/conversacion/{p['id']}/terminar", headers=LAURA).status_code == 422   # muy pronto

    t1 = cli.post(f"/conversacion/{p['id']}/turno", json={"texto": BUENO}, headers=LAURA).json()
    assert t1["turnos"][-1]["quien"] == "ciudadano" and t1["turnos"][-1]["por_que"]
    assert t1["animo"] == 2                                   # escucha + claridad: se calma un paso
    t2 = cli.post(f"/conversacion/{p['id']}/turno", json={"texto": BUENO}, headers=LAURA).json()
    assert t2["animo"] == 3 and t2["puede_terminar"] and t2["puede_responder"]
    t3 = cli.post(f"/conversacion/{p['id']}/turno", json={"texto": BUENO}, headers=LAURA).json()
    assert t3["turno_servidor"] == 3 and not t3["puede_responder"]
    assert cli.post(f"/conversacion/{p['id']}/turno", json={"texto": BUENO}, headers=LAURA).status_code == 409

    r = cli.post(f"/conversacion/{p['id']}/terminar", headers=LAURA).json()
    assert r["modo"] == "conversacion" and 0 <= r["puntaje"] <= 1
    assert len(r["evaluacion"]["criterios"]) == len(casos_por_id()[p["caso_id"]]["que_hace_bien_el_servidor"])
    assert r["animo_final"] == 4 and "terminó tranquila" in r["evaluacion"]["retro"]
    assert r["puntos_ganados"] == 10 + round(r["puntaje"] * 40)          # misma escala de puntos
    despues = cli.get("/yo", headers=LAURA).json()
    assert despues["puntos"] == antes["puntos"] + r["puntos_ganados"]
    assert cli.post(f"/conversacion/{p['id']}/terminar", headers=LAURA).status_code == 409
    # la práctica queda en la trayectoria como cualquier otra
    assert any(x["id"] == p["id"] for x in cli.get("/yo/trayectoria", headers=LAURA).json()["practicas"])
    # y nadie más la ve
    assert cli.get(f"/conversacion/{p['id']}", headers=ANDRES).status_code == 404


def test_la_persona_se_altera_si_no_hay_escucha(cli):
    p = cli.post("/conversacion", json={"habilidad": "tecnica"}, headers=ANDRES).json()
    assert p["animo"] == 2
    t = cli.post(f"/conversacion/{p['id']}/turno", json={"texto": MALO}, headers=ANDRES).json()
    assert t["animo"] == 1 and "regañas" in t["turnos"][-1]["por_que"]


def test_el_modo_de_un_turno_sigue_igual(cli):
    p = cli.post("/practica", json={}, headers=LAURA).json()
    r = cli.post(f"/practica/{p['id']}/respuesta", headers=LAURA, json={"texto": BUENO}).json()
    assert "modo" not in r and 0 <= r["puntaje"] <= 1


def test_ciudadano_con_claude_simulado(claude_falso):
    caso = next(c for c in casos() if c["habilidad"] == "socioemocional")
    turnos = [{"quien": "ciudadano", "texto": "¡Ayúdeme!"}, {"quien": "servidor", "texto": BUENO}]
    claude_falso.respuestas = [{"dice": "«Bueno, gracias.»", "animo": "tranquila", "por_que": "Me escuchaste."}]
    r, origen = asis.reaccion_ciudadano(caso, None, {"situacion": "x"}, turnos, 1, semilla=1)
    assert origen == "claude" and r["dice"] == "Bueno, gracias."
    assert r["animo"] == 2                      # de a un paso, aunque Claude diga «tranquila»
    assert claude_falso.llamadas[0][1] is asis.ESQUEMA_CIUDADANO
    # si Claude falla, responde el respaldo local
    r, origen = asis.reaccion_ciudadano(caso, None, {"situacion": "x"}, turnos, 1, semilla=1)
    assert origen == "ejemplo" and r["dice"]


def test_evaluacion_con_claude_simulado_se_valida(claude_falso):
    caso = casos()[0]
    n = len(caso["que_hace_bien_el_servidor"])
    turnos = [{"quien": "ciudadano", "texto": "Hola"}, {"quien": "servidor", "texto": BUENO}]
    bien = {"criterios": [{"criterio": c, "cumple": True, "comentario": "ok"} for c in caso["que_hace_bien_el_servidor"]],
            "errores_detectados": [], "retro": "Muy bien."}
    mal = {**bien, "criterios": bien["criterios"][:1]}        # le falta un criterio: no se acepta
    claude_falso.respuestas = [bien, mal]
    ev, origen = asis.evaluar_conversacion(caso, {}, turnos, 2, 3)
    assert origen == "claude" and len(ev["criterios"]) == n
    ev, origen = asis.evaluar_conversacion(caso, {}, turnos, 2, 3)
    assert origen == "ejemplo" and len(ev["criterios"]) == n


# --------------------------------------------------------------------------- asistente de plan de sesión
def test_plan_de_sesion_local_para_gestores_en_el_parque(cli):
    r = cli.post("/entidades/SDM/plan-sesion", headers=ENLACE,
                 json={"contexto": "Gestores en territorio, poco tiempo, el lunes en el parque"}).json()
    assert r["proveedor"] == "ejemplo" and r["duracion_min"] == 30 and r["lugar"] == "En el parque"
    assert 3 <= len(r["actividades"]) <= 4 and sum(a["minutos"] for a in r["actividades"]) == 30
    con_caso = [a for a in r["actividades"] if a["caso_id"]]
    assert con_caso and all(a["caso_id"] in casos_por_id() and a["protocolo"] for a in con_caso)
    assert r["indicador"]["codigo"] == "CC-05" and "Forms" in r["asistencia"]
    largo = cli.post("/entidades/SDM/plan-sesion", headers=ENLACE,
                     json={"contexto": "Equipo de la línea telefónica, una hora en la sala, personas muy alteradas"}).json()
    assert largo["duracion_min"] == 60 and len(largo["actividades"]) == 4 and largo["habilidad"] == "socioemocional"


def test_plan_de_sesion_respeta_roles(cli):
    assert cli.post("/entidades/SDM/plan-sesion", headers=LAURA, json={"contexto": "gestores en el parque"}).status_code == 403
    assert cli.post("/entidades/UAECOBB/plan-sesion", headers=ENLACE, json={"contexto": "gestores en el parque"}).status_code == 403


def test_plan_con_claude_simulado_valida_los_casos(claude_falso):
    cands = asis._candidatos("gestores en el parque", "socioemocional", "calle", None)
    bueno = {"titulo": "T", "objetivo": "O", "duracion_min": 99, "modalidad": "presencial", "lugar": "Parque",
             "actividades": [{"nombre": "A", "minutos": 10, "caso_id": "", "como": "x"},
                             {"nombre": "B", "minutos": 20, "caso_id": cands[0]["id"], "como": "y"}],
             "preparar": ["p"], "indicador_codigo": "CC-06", "por_que_indicador": "porque"}
    inventado = {**bueno, "actividades": [{"nombre": "B", "minutos": 20, "caso_id": "NO-EXISTE", "como": "y"},
                                          {"nombre": "C", "minutos": 5, "caso_id": "", "como": "z"}]}
    claude_falso.respuestas = [bueno, inventado]
    r = asis.plan_sesion("gestores en el parque, gente alterada", None, {"tecnica": .8, "socioemocional": .5, "estrategica": .7})
    assert r["proveedor"] == "claude" and r["duracion_min"] == 30 and r["indicador"]["codigo"] == "CC-06"
    assert r["actividades"][1]["protocolo"] == cands[0]["protocolo"]
    r = asis.plan_sesion("gestores en el parque, gente alterada", None, {"tecnica": .8, "socioemocional": .5, "estrategica": .7})
    assert r["proveedor"] == "ejemplo"


# --------------------------------------------------------------------------- banco de retos en temas
def test_banco_de_retos_en_temas_local(cli):
    r = cli.get("/banco-de-retos/temas", headers=SG).json()
    assert r["proveedor"] == "ejemplo" and r["total"] >= 16
    assert sum(g["cuantos"] for g in r["grupos"]) == r["total"]
    temas = {g["tema"] for g in r["grupos"]}
    assert "Plataformas y pagos que se caen" in temas and "Personas alteradas o afectadas" in temas
    por_tema = {g["tema"]: g for g in r["grupos"]}
    assert por_tema["Personas alteradas o afectadas"]["protocolo"]["caso_id"] == "C3-2.7"
    assert por_tema["Plataformas y pagos que se caen"]["protocolo"]["caso_id"] == "C3-2.2"
    # el enlace solo ve su entidad; el cuidador no ve el banco
    e = cli.get("/banco-de-retos/temas?entidad=UAECOBB", headers=ENLACE).json()
    assert e["entidad"] == "SDM" and all(x["id"] == "SDM" for g in e["grupos"] for x in g["entidades"])
    assert cli.get("/banco-de-retos/temas", headers=LAURA).status_code == 403


def test_temas_con_claude_simulado_exige_todos_los_ids(claude_falso):
    reps = [{"id": 1, "entidad_id": "SDM", "tipo": "tecnico", "habilidad": "tecnica", "texto": "La plataforma se cae"},
            {"id": 2, "entidad_id": "SDM", "tipo": "humano", "habilidad": "socioemocional", "texto": "Un señor gritaba"}]
    incompleto = {"grupos": [{"tema": "Todo", "tipo": "humano", "habilidad": "tecnica", "resumen": "r", "accion": "a", "caso_id": "", "ids": [1]}]}
    claude_falso.respuestas = [incompleto]
    assert asis.agrupar_retos(reps)["proveedor"] == "ejemplo"
    reps2 = reps + [{"id": 3, "entidad_id": "UAECOBB", "tipo": "humano", "habilidad": "estrategica", "texto": "Mucha fila"}]
    completo = {"grupos": [{"tema": "Fallas", "tipo": "tecnico", "habilidad": "tecnica", "resumen": "r", "accion": "a", "caso_id": "", "ids": [1]},
                           {"tema": "Atención", "tipo": "humano", "habilidad": "socioemocional", "resumen": "r", "accion": "a", "caso_id": "C3-2.7", "ids": [2, 3]}]}
    claude_falso.respuestas = [completo]
    r = asis.agrupar_retos(reps2)
    assert r["proveedor"] == "claude" and [g["cuantos"] for g in r["grupos"]] == [2, 1]
    assert r["grupos"][0]["protocolo"]["caso_id"] == "C3-2.7" and r["grupos"][1]["protocolo"] is None
