"""Buscador de manuales y protocolos, registro de consultas y alerta roja (C3 y C4). Base temporal, sin red."""
import os, tempfile, pathlib

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{pathlib.Path(_tmp, 'test_buscador.db').as_posix()}")
os.environ["PROVEEDOR_IA"] = "ejemplo"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402
from app.main import app  # noqa: E402
from app import buscador, rutas_buscador  # noqa: E402
from app.db import SesionLocal  # noqa: E402
from app.modelos_buscador import Busqueda  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}
ANDRES = {"X-Demo-Usuario": "demo-bomberos"}
ENLACE = {"X-Demo-Usuario": "demo-enlace-sdm"}
ENLACE_B = {"X-Demo-Usuario": "demo-enlace-bomberos"}
SG = {"X-Demo-Usuario": "demo-secretaria"}


def _cli():
    cli = TestClient(app)
    cli.__enter__()
    assert cli.post("/demo/reiniciar").json()["ok"]
    return cli


def test_busca_con_tildes_mayusculas_y_sinonimos():
    r = buscador.buscar("NORMA DE INCENDIOS")
    assert r["resultados"] and r["tema"] == "Emergencias e incendios"
    assert any(x["entidad_id"] == "UAECOBB" for x in r["resultados"])       # el paquete de Bomberos aparece
    assert buscador.buscar("persona grosera")["resultados"][0]["caso_id"] == "C3-2.7"   # grosero → agresiva, alterada
    assert buscador.buscar("adulto mayor")["resultados"][0]["caso_id"] == "C3-1.9"      # adulto mayor → persona mayor
    assert buscador.buscar("telefono")["resultados"] == buscador.buscar("Teléfono")["resultados"]
    assert buscador.buscar("pico y placa")["resultados"] == []


def test_resultado_lleva_a_una_vista():
    cli = _cli()
    r = cli.get("/buscar", params={"q": "ciudadano agresivo por teléfono"}, headers=LAURA).json()
    top = r["resultados"][0]
    assert top["vista"] == "#/guias/C3-2.7" and top["practica"] == "#/practica/socioemocional"
    assert top["fragmento"] and "Manual" in top["fuente"]
    assert r["sugerencia"]["caso_id"] == "C3-2.7"
    # el paquete de la propia entidad sube: Movilidad encuentra su situación de la plataforma de pagos
    p = cli.get("/buscar", params={"q": "plataforma de pagos"}, headers=LAURA).json()
    assert any(x["entidad_id"] == "SDM" for x in p["resultados"][:2])


def test_registro_sin_nombre_y_con_datos_limpios():
    cli = _cli()
    antes = _n()
    cli.get("/buscar", params={"q": "Ciudadano con cédula 1.023.456.789 muy agresivo"}, headers=LAURA)
    cli.get("/buscar", params={"q": "otra cosa", "registrar": "false"}, headers=LAURA)
    assert _n() == antes + 1
    with SesionLocal() as db:
        b = db.execute(select(Busqueda).order_by(Busqueda.id.desc())).scalars().first()
    assert b.entidad_id == "SDM" and b.rol == "cuidador" and b.encontro and b.tema == "Ciudadano agresivo o alterado"
    assert "1023" not in b.termino and "[número]" in b.termino and "cédula" in b.termino
    assert not hasattr(b, "cuidador_id")                                    # la tabla no tiene a la persona


def _n():
    with SesionLocal() as db:
        return len(db.execute(select(Busqueda.id)).all())


def test_alerta_roja_de_movilidad_para_su_enlace_y_la_secretaria():
    cli = _cli()
    a = cli.get("/panel/alertas-busqueda", headers=ENLACE).json()
    assert a["entidad_id"] == "SDM" and a["hay_datos_de_ejemplo"]
    al = a["alertas"][0]
    assert al["tema"] == "Ciudadano agresivo o alterado" and al["veces"] == 9 and al["dias"] == 7
    assert "Movilidad buscó 9 veces" in al["frase"] and al["sugerencia"]["guia"] == "#/guias/C3-2.7"
    assert {s["termino"] for s in a["sin_resultado"]} == {"pico y placa"}
    assert a["mas_buscado"][0]["alerta"]
    sg = cli.get("/panel/alertas-busqueda", headers=SG).json()
    assert sg["alcance"] == "Todo el Distrito" and [x["entidad_id"] for x in sg["alertas"]] == ["SDM"]
    assert {s["termino"] for s in sg["sin_resultado"]} == {"pico y placa", "hidrantes"}
    assert cli.get("/panel/alertas-busqueda", params={"entidad": "UAECOBB"}, headers=SG).json()["alertas"] == []


def test_agregado_sin_nombres():
    cli = _cli()
    texto = str(cli.get("/panel/alertas-busqueda", headers=SG).json())
    for nombre in ("Laura", "Gómez", "Marcela", "Andrés", "demo-movilidad", "cuidador_id"):
        assert nombre not in texto
    # un término que se buscó una sola vez no se muestra (pudo escribirlo una sola persona)
    cli.get("/buscar", params={"q": "mi vecino Pedro Pérez quiere una cita rara"}, headers=LAURA)
    assert "pedro" not in str(cli.get("/panel/alertas-busqueda", headers=ENLACE).json()).lower()


def test_permisos_por_rol():
    cli = _cli()
    assert cli.get("/panel/alertas-busqueda", headers=LAURA).status_code == 403
    assert cli.get("/panel/alertas-busqueda", params={"entidad": "UAECOBB"}, headers=ENLACE).status_code == 403
    b = cli.get("/panel/alertas-busqueda", headers=ENLACE_B).json()
    assert b["entidad_id"] == "UAECOBB" and b["alertas"] == []               # Bomberos no ve lo de Movilidad
    assert all(t["entidades"] == 1 for t in b["mas_buscado"])


def test_umbral_configurable_y_nueva_alerta():
    cli = _cli()
    for _ in range(2):                                                       # Bomberos: 3 + 2 = 5 en la ventana
        cli.get("/buscar", params={"q": "incendio en un local"}, headers=ANDRES)
    b = cli.get("/panel/alertas-busqueda", headers=ENLACE_B).json()
    inc = [x for x in b["alertas"] if x["tema"] == "Emergencias e incendios"]
    assert inc and inc[0]["veces"] >= 5
    viejo = rutas_buscador.UMBRAL_ALERTA
    try:
        rutas_buscador.UMBRAL_ALERTA = 50
        assert cli.get("/panel/alertas-busqueda", headers=SG).json()["alertas"] == []
    finally:
        rutas_buscador.UMBRAL_ALERTA = viejo
