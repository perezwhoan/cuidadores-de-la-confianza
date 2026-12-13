"""Pruebas de Amador, el embajador, sin llamadas reales a la API: motor local de punta a punta y, con un Claude
simulado, que la salida se valida (nunca un protocolo inventado) y que se cae al respaldo cuando viene mal."""
import os
import pathlib
import tempfile

os.environ.setdefault("DATABASE_URL", f"sqlite:///{pathlib.Path(tempfile.mkdtemp(), 'test_amador.db').as_posix()}")
os.environ["PROVEEDOR_IA"] = "ejemplo"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import ia, rutas_amador as am  # noqa: E402
from app.main import app  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}
ANDRES = {"X-Demo-Usuario": "demo-bomberos"}
ENLACE = {"X-Demo-Usuario": "demo-enlace-sdm"}


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def claude_falso(monkeypatch):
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


def _yo(texto):
    return {"quien": "yo", "texto": texto}


# --------------------------------------------------------------------------- motor local
def test_inicio_trae_saludo_y_sugeridas(cli):
    r = cli.get("/amador", headers=LAURA).json()
    assert "Amador" in r["saludo"] and 3 <= len(r["sugeridas"]) <= 5
    assert r["proveedor"] == "ejemplo" and "no se guarda" in r["privacidad"].lower()


@pytest.mark.parametrize("texto,caso", [
    ("Un ciudadano me grita por teléfono", "C3-2.7"),
    ("Llegó una persona mayor sin documento", "C3-1.9"),
    ("Una señora se puso a llorar y no puedo calmarla", "C3-2.5"),
    ("Estoy muy estresado y no aguanto más", "C3-2.6"),
    ("Llegó una víctima del conflicto armado a pedir orientación", "C3-1.12"),
    ("Se cayó el sistema y hay fila", "C3-2.2"),
])
def test_elige_el_protocolo_que_aplica(texto, caso):
    assert am.elegir_caso([_yo(texto)], None)["id"] == caso


def test_chat_sin_clave_responde_con_la_tarjeta_del_protocolo(cli):
    r = cli.post("/amador/chat", json={"mensajes": [_yo("Un ciudadano me grita por teléfono")]}, headers=LAURA).json()
    assert r["proveedor"] == "ejemplo" and "sin IA" in r["quien_respondio"]
    assert r["protocolo"]["caso_id"] == "C3-2.7" and r["protocolo"]["nombre"].startswith("Protocolo 2.7 · ")
    assert r["protocolo"]["guia"] == "#/guias/C3-2.7"
    assert 1 <= len(r["pasos"]) <= 3 and r["que_decir"] and r["remitir"] and r["respuesta"]
    assert r["riesgo"] == "ninguno" and not r["ofrecer_respira"] and not r["emergencia_123"]


def test_victima_cita_su_protocolo_y_no_es_emergencia(cli):
    r = cli.post("/amador/chat", json={"mensajes": [_yo("Llegó una víctima del conflicto armado")]}, headers=ANDRES).json()
    assert r["protocolo"]["nombre"].startswith("Protocolo 1.12 · Víctimas")
    assert r["riesgo"] == "ninguno"            # «armado» no es un arma


def test_varios_turnos_sigue_con_el_mismo_protocolo(cli):
    m = [_yo("Un ciudadano me grita por teléfono")]
    r1 = cli.post("/amador/chat", json={"mensajes": m}, headers=LAURA).json()
    m += [{"quien": "amador", "texto": r1["respuesta"]}, _yo("¿Y si sigue igual después de eso?")]
    r2 = cli.post("/amador/chat", json={"mensajes": m, "caso_anterior": r1["protocolo"]["caso_id"]}, headers=LAURA).json()
    assert r2["protocolo"]["caso_id"] == "C3-2.7" and r2["respuesta"].startswith("Seguimos")


def test_estres_del_servidor_ofrece_respira(cli):
    r = cli.post("/amador/chat", json={"mensajes": [_yo("Estoy muy estresado y no aguanto más")]}, headers=LAURA).json()
    assert r["riesgo"] == "servidor" and r["ofrecer_respira"] and not r["emergencia_123"]
    assert r["protocolo"]["caso_id"] == "C3-2.6"


def test_emergencia_pide_la_linea_123(cli):
    r = cli.post("/amador/chat", json={"mensajes": [_yo("Un señor se desmayó en la fila y no respira")]}, headers=ANDRES).json()
    assert r["riesgo"] == "emergencia" and r["emergencia_123"] and "123" in r["remitir"]
    assert r["protocolo"]["caso_id"] == "C3-2.9"


def test_el_ultimo_mensaje_tiene_que_ser_del_servidor(cli):
    r = cli.post("/amador/chat", json={"mensajes": [{"quien": "amador", "texto": "Hola"}]}, headers=LAURA)
    assert r.status_code == 422


def test_no_guarda_texto_ni_persona_y_el_supervisor_ve_agregado(cli):
    secreto = "Un ciudadano me grita por teléfono, se llama Pepito Pérez Inventado"
    cli.post("/amador/chat", json={"mensajes": [_yo(secreto)]}, headers=LAURA)
    columnas = {c.name for c in am.TemaAmador.__table__.columns}
    assert "cuidador_id" not in columnas and not any("texto" in c for c in columnas)
    assert cli.get("/amador/temas", headers=LAURA).status_code == 403      # el cuidador no ve el agregado
    t = cli.get("/amador/temas", headers=ENLACE).json()
    assert "Pepito" not in str(t)
    fila = next(x for x in t["temas"] if x["caso_id"] == "C3-2.7")
    assert fila["veces"] is None                                           # menos de 5: oculto


# --------------------------------------------------------------------------- con Claude simulado
def test_con_claude_valida_el_protocolo_y_no_baja_el_riesgo(claude_falso):
    claude_falso.respuestas = [{
        "caso_id": "C3-2.5", "respuesta": "Tranquilo, vamos paso a paso.", "pasos": ["Escucha", "Valida", "Acompaña", "Sobra"],
        "que_decir": "«Aquí estoy.»", "evitar": ["Minimizar"], "remitir": "Tu líder de punto", "riesgo": "ninguno"}]
    r = am.responder([_yo("Una señora llora y dice que se quiere hacer daño, se quiere matar")], None)
    assert r["proveedor"] == "claude" and r["protocolo"]["caso_id"] == "C3-2.5"
    assert len(r["pasos"]) == 3
    assert r["riesgo"] == "emergencia" and "123" in r["remitir"]          # la regla local manda
    assert claude_falso.llamadas[0][1] is am.ESQUEMA_AMADOR
    assert "[C3-2.5]" in claude_falso.llamadas[0][0]


def test_con_claude_un_protocolo_inventado_se_cambia_por_el_elegido(claude_falso):
    claude_falso.respuestas = [{
        "caso_id": "X-99", "respuesta": "Ok.", "pasos": ["Haz algo"], "que_decir": "«Hola.»", "evitar": [],
        "remitir": "Líder", "riesgo": "servidor"}]
    r = am.responder([_yo("Un ciudadano me grita por teléfono")], None)
    assert r["proveedor"] == "claude" and r["protocolo"]["caso_id"] == "C3-2.7"
    assert r["riesgo"] == "servidor" and r["ofrecer_respira"]             # Claude sí puede subir el riesgo


def test_con_claude_que_falla_cae_al_motor_local(claude_falso, cli):
    claude_falso.respuestas = [None]
    r = cli.post("/amador/chat", json={"mensajes": [_yo("Llegó una persona mayor sin documento")]}, headers=LAURA).json()
    assert r["proveedor"] == "ejemplo" and r["protocolo"]["caso_id"] == "C3-1.9" and r["pasos"]
