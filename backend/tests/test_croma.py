"""Pruebas de la verificación de normas con Croma, sin red: el detector local, el respaldo sin token (tarjeta
«Verificar con Croma») y la llamada con token simulada (cliente falso que registra lo que se mandaría)."""
import json
import os
import pathlib
import tempfile
from types import SimpleNamespace

os.environ.setdefault("DATABASE_URL", f"sqlite:///{pathlib.Path(tempfile.mkdtemp(), 'test_croma.db').as_posix()}")
os.environ["PROVEEDOR_IA"] = "ejemplo"

import anthropic  # noqa: E402
import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import config, croma, ia, rutas_amador as am  # noqa: E402
from app.main import app  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}
ENLACE = {"X-Demo-Usuario": "demo-enlace-sdm"}
TOKEN_FALSO = "token-de-prueba-no-real"


def _yo(texto):
    return {"quien": "yo", "texto": texto}


@pytest.fixture(scope="module")
def cli():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sin_token(monkeypatch):
    monkeypatch.delenv("CROMA_API_KEY", raising=False)


# --------------------------------------------------------------------------- detector local
@pytest.mark.parametrize("texto,nombres", [
    ("El ciudadano dice que por la Ley 1755 le tengo que responder ya", ["Ley 1755 de 2015"]),
    ("Me cita la ley 1581 de 2012", ["Ley 1581 de 2012"]),
    ("Dice que el Decreto 1166 de 2016 lo obliga", ["Decreto 1166 de 2016"]),
    ("Según la sentencia T-760/08", ["Sentencia T-760 de 2008"]),
    ("Que la C-355 de 2006 lo dice", ["Sentencia C-355 de 2006"]),
    ("Invoca el artículo 23 de la Constitución", ["Constitución Política, artículo 23"]),
    ("Me amenaza con el Código de Policía", ["Código de Policía"]),
    ("Viene a radicar un derecho de petición", ["Derecho de petición"]),
])
def test_detector_reconoce_la_mencion(texto, nombres):
    assert [n["nombre"] for n in croma.detectar(texto)] == nombres


@pytest.mark.parametrize("texto", ["Un ciudadano me grita por teléfono", "Pagó 2015 pesos por 3 copias", "Llegó una persona mayor"])
def test_detector_no_ve_normas_donde_no_hay(texto):
    assert croma.detectar(texto) == []


def test_catalogo_solo_trae_el_titulo_oficial_y_avisa_si_el_anio_no_cuadra():
    n = croma.detectar("la Ley 1755")[0]
    assert n["titulo_oficial"].startswith("Por medio de la cual se regula el Derecho Fundamental de Petición")
    assert n["fuente_sugerida"] == "Función Pública"
    otra = croma.detectar("la Ley 1755 de 2020")[0]
    assert otra["titulo_oficial"] is None and "no coincide" in otra["nota"]
    assert croma.detectar("la sentencia T-025 de 2004")[0]["fuente_sugerida"] == "Corte Constitucional"
    assert croma.detectar("el Decreto 1166")[0]["titulo_oficial"] is None      # fuera del catálogo: nada inventado


# --------------------------------------------------------------------------- sin token (el demo de hoy)
def test_sin_token_muestra_la_tarjeta_y_el_protocolo(cli, sin_token):
    r = cli.post("/amador/chat", json={"mensajes": [_yo("El ciudadano dice que por la Ley 1755 le tengo que responder ya")]},
                 headers=LAURA).json()
    c = r["croma"]
    assert c["estado"] == "por_verificar" and c["quien"] == "Sin Croma: por verificar"
    assert [n["nombre"] for n in c["normas"]] == ["Ley 1755 de 2015"] and c["verificaciones"] == []
    assert "verificar la norma en la fuente oficial" in c["que_decir"] and not c["configurado"]
    assert r["protocolo"]["caso_id"] == "C3-2.7" and r["pasos"]           # el respaldo normal del Manual sigue
    assert "Ley 1755 de 2015" in r["respuesta"] and "verificarla" in r["respuesta"]


def test_sin_norma_no_hay_tarjeta(cli, sin_token):
    r = cli.post("/amador/chat", json={"mensajes": [_yo("Un ciudadano me grita por teléfono")]}, headers=LAURA).json()
    assert r["croma"] is None


def test_salud_dice_si_croma_esta_configurado_sin_mostrar_el_token(cli, monkeypatch):
    monkeypatch.delenv("CROMA_API_KEY", raising=False)
    assert cli.get("/salud").json()["croma"]["configurado"] is False
    monkeypatch.setenv("CROMA_API_KEY", TOKEN_FALSO)
    s = cli.get("/salud").json()
    assert s["croma"]["configurado"] is True and s["croma"]["activo"] is False      # sin clave de Claude no se usa
    assert TOKEN_FALSO not in json.dumps(s)


def test_el_supervisor_ve_la_norma_agregada_sin_texto(cli, sin_token):
    cli.post("/amador/chat", json={"mensajes": [_yo("Me dice que por la ley 1581 no le puedo pedir nada, Fulanito Inventado")]},
             headers=LAURA)
    t = cli.get("/amador/temas", headers=ENLACE).json()
    fila = next(x for x in t["temas"] if x["caso_id"] == "N:ley-1581-2012")
    assert fila["protocolo"] == "Norma mencionada · Ley 1581 de 2012" and fila["veces"] is None
    assert "Fulanito" not in str(t)


# --------------------------------------------------------------------------- con token: llamada simulada, sin red
class _Mensajes:
    def __init__(self, respuesta=None, error=None):
        self.respuesta, self.error, self.llamadas = respuesta, error, []

    def create(self, **kw):
        self.llamadas.append(kw)
        if self.error:
            raise self.error
        return self.respuesta


def _resp(datos, con_resultado=True):
    bloques = []
    if con_resultado:
        bloques += [SimpleNamespace(type="mcp_tool_use", name="[herramienta de croma]"),
                    SimpleNamespace(type="mcp_tool_result", is_error=False, content=[])]
    bloques.append(SimpleNamespace(type="text", text=json.dumps(datos)))
    return SimpleNamespace(stop_reason="end_turn", content=bloques)


@pytest.fixture
def claude_con_croma(monkeypatch):
    monkeypatch.setenv("CROMA_API_KEY", TOKEN_FALSO)
    falso = object.__new__(ia.ClaudeProveedor)
    falso._anthropic = anthropic
    falso.sin_credenciales = False
    falso.ultimo_origen = "ejemplo"
    falso.respaldo = ia.EjemploProveedor()
    falso.json_llamadas = []
    falso.json_respuestas = []

    def _json(prompt, esquema, max_tokens=4000):
        falso.json_llamadas.append(prompt)
        return falso.json_respuestas.pop(0) if falso.json_respuestas else None
    falso._json = _json
    mensajes = _Mensajes()
    falso.client = SimpleNamespace(beta=SimpleNamespace(messages=mensajes))
    falso.mensajes = mensajes
    monkeypatch.setattr(ia, "_proveedor", falso)
    yield falso


BASE = {"caso_id": "C3-2.7", "respuesta": "Escúchalo con calma.", "pasos": ["Escucha", "Explica el trámite"],
        "que_decir": "«Le entiendo.»", "evitar": ["Discutir"], "remitir": "Tu líder de punto", "riesgo": "ninguno"}


def test_con_token_la_llamada_lleva_el_servidor_mcp_de_croma(claude_con_croma):
    claude_con_croma.mensajes.respuesta = _resp({**BASE, "croma": {
        "verificaciones": [{"norma": "Ley 1755 de 2015", "encontrada": True, "que_dice": "[lo que trae la fuente]",
                            "fuente": "Función Pública", "enlace": "https://www.funcionpublica.gov.co/[ejemplo]"}],
        "que_decir": "«Ya la verifiqué en la fuente oficial.»"}})
    r = am.responder([_yo("El ciudadano dice que por la Ley 1755 le tengo que responder ya")], None)
    kw = claude_con_croma.mensajes.llamadas[0]
    assert kw["betas"] == ["mcp-client-2025-11-20"] and kw["model"] == config.CLAUDE_MODEL
    assert kw["mcp_servers"] == [{"type": "url", "url": config.CROMA_MCP_URL, "name": "croma", "authorization_token": TOKEN_FALSO}]
    assert kw["tools"] == [{"type": "mcp_toolset", "mcp_server_name": "croma"}]
    assert "croma" in kw["output_config"]["format"]["schema"]["properties"]
    assert "Ley 1755 de 2015" in kw["messages"][0]["content"] and "de memoria" in kw["messages"][0]["content"]
    assert claude_con_croma.json_llamadas == []                          # una sola llamada
    c = r["croma"]
    assert r["proveedor"] == "claude" and c["estado"] == "verificado" and c["quien"] == "Croma · Función Pública"
    assert c["verificaciones"][0]["enlace"].startswith("https://")
    assert TOKEN_FALSO not in json.dumps(r)


def test_con_token_sin_resultado_de_croma_no_se_marca_verificado(claude_con_croma):
    claude_con_croma.mensajes.respuesta = _resp({**BASE, "croma": {
        "verificaciones": [{"norma": "Ley 1755 de 2015", "encontrada": True, "que_dice": "Algo de memoria",
                            "fuente": "Función Pública", "enlace": ""}], "que_decir": "«…»"}}, con_resultado=False)
    r = am.responder([_yo("Por la Ley 1755 me tiene que responder ya")], None)
    assert r["croma"]["estado"] == "por_verificar" and r["croma"]["verificaciones"] == []


def test_con_token_la_norma_no_encontrada_queda_por_verificar(claude_con_croma):
    claude_con_croma.mensajes.respuesta = _resp({**BASE, "croma": {
        "verificaciones": [{"norma": "Decreto 9999 de 2031", "encontrada": False, "que_dice": "", "fuente": "", "enlace": ""}],
        "que_decir": "«…»"}})
    r = am.responder([_yo("Dice que el Decreto 9999 de 2031 lo obliga")], None)
    assert r["croma"]["estado"] == "por_verificar" and r["croma"]["quien"] == "Croma no la encontró: por verificar"


def test_si_croma_falla_el_chat_sigue_sin_croma(claude_con_croma):
    claude_con_croma.mensajes.error = anthropic.APIConnectionError(request=httpx.Request("POST", "https://x"))  # sin red
    claude_con_croma.json_respuestas = [dict(BASE)]
    r = am.responder([_yo("Por la Ley 1755 me tiene que responder ya")], None)
    assert len(claude_con_croma.mensajes.llamadas) == 1 and len(claude_con_croma.json_llamadas) == 1
    assert r["proveedor"] == "claude" and r["croma"]["estado"] == "por_verificar"
    assert r["croma"]["quien"] == "Croma no respondió: por verificar"


def test_si_todo_falla_responde_el_motor_local_con_la_tarjeta(claude_con_croma):
    claude_con_croma.mensajes.error = RuntimeError("caída simulada")
    r = am.responder([_yo("Por la Ley 1755 me tiene que responder ya")], None)
    assert r["proveedor"] == "ejemplo" and r["croma"]["estado"] == "por_verificar" and r["pasos"]
