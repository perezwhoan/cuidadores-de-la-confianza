"""Frente «reto»: tu posición, encuesta antes y después, asistencia con código y reservas. Base temporal, sin red."""
import os, tempfile, pathlib

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{pathlib.Path(_tmp, 'test_reto.db').as_posix()}")
os.environ["PROVEEDOR_IA"] = "ejemplo"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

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


def test_posicion_sin_nombres_y_con_mensaje():
    cli = _cli()
    p = cli.get("/reto/posicion", headers=LAURA).json()
    assert p["entidad"]["id"] == "SDM" and p["suficiente"]
    lp = p["en_mi_entidad"]["practicas"]
    assert lp["de"] >= 5
    # el puesto solo se dice en la mitad de arriba; si no, se dice cuánto falta
    assert (lp["puesto"] is not None) == lp["mitad_de_arriba"]
    assert lp["mitad_de_arriba"] or lp["falta"] >= 1
    assert p["mensajes"] and all("último" not in m.lower() for m in p["mensajes"])
    assert {e["id"] for e in p["entidades"]} == {"SDM", "UAECOBB"}
    assert p["distrito"]["personas"] == sum(e["personas"] for e in p["entidades"])
    assert p["tablero"]["listos"] == 43 and p["tablero"]["de"] == 57
    texto = str(p)
    for nombre in ("Diana", "Carlos", "Paola", "Jorge"):       # ningún nombre de compañeros
        assert nombre not in texto


def test_encuesta_antes_y_despues_al_certificarse_con_codigo():
    cli = _cli()
    e = cli.get("/reto/encuesta", headers=LAURA).json()
    assert e["pedir"] == "antes" and len(e["opciones"]) == 5
    assert cli.post("/yo/encuesta", headers=LAURA, json={"momento": "antes", "puntaje": 3}).json()["ok"]
    assert cli.get("/reto/encuesta", headers=LAURA).json()["pedir"] is None

    # el enlace de Movilidad ve su sesión del día y abre el registro
    g = cli.get("/reto/gestion", headers=ENLACE).json()
    hoy = [s for s in g["hoy"] if s["organiza"] == "SDM"]
    assert hoy and hoy[0]["codigo"] is None
    sid = hoy[0]["id"]
    abierta = cli.post(f"/reto/sesiones/{sid}/abrir", headers=ENLACE).json()
    cod = abierta["codigo"]
    assert abierta["abierta"] and len(cod) == 6 and not set(cod) & set("01OIL")
    # otra entidad no puede abrir ni ver esa sesión
    assert cli.post(f"/reto/sesiones/{sid}/abrir", headers=ENLACE_B).status_code == 403
    assert cli.get("/reto/gestion", headers=LAURA).status_code == 403

    # Laura (2 sesiones) escribe el código con espacios y minúsculas: queda certificada
    assert cli.get("/yo", headers=LAURA).json()["certificacion"]["faltan"] == 1
    r = cli.post("/reto/asistencia", headers=LAURA, json={"codigo": f" {cod[:3].lower()} {cod[3:]} "}).json()
    assert r["recien_certificado"] and r["certificacion"]["certificado"]
    assert r["encuesta"]["pedir"] == "despues"
    assert cli.get("/yo", headers=LAURA).json()["certificacion"]["certificado"]
    assert cli.post("/reto/asistencia", headers=LAURA, json={"codigo": cod}).status_code == 409
    assert cli.post("/reto/asistencia", headers=LAURA, json={"codigo": "ZZZZZZ"}).status_code == 404

    # el enlace ve el nombre de su gente; la Secretaría solo conteos por entidad
    pe = cli.get(f"/reto/sesiones/{sid}/panel", headers=ENLACE).json()
    assert pe["registrados"] == 1 and pe["personas"][0]["nombre"] == "Laura Gómez"
    ps = cli.get(f"/reto/sesiones/{sid}/panel", headers=SG).json()
    assert ps["registrados"] == 1 and ps["personas"] == [] and ps["por_entidad"] == {"Movilidad": 1}

    assert cli.post("/yo/encuesta", headers=LAURA, json={"momento": "despues", "puntaje": 5}).json()["ok"]
    assert cli.get("/reto/encuesta", headers=LAURA).json()["pedir"] is None

    # al cerrar, el código ya no registra
    cli.post(f"/reto/sesiones/{sid}/cerrar", headers=ENLACE)
    assert cli.post("/reto/asistencia", headers=ANDRES, json={"codigo": cod}).status_code == 410

    # la ficha CC-02 dice que la asistencia sale del código y CC-06 que reemplaza el Forms
    fs = {f["codigo"]: f for f in cli.get("/indicadores", headers=ENLACE).json()["fichas"]}
    assert "código" in fs["CC-02"]["fuente"] and "Forms" in fs["CC-06"]["reemplaza"]


def test_encuesta_despues_al_cumplir_tres_practicas():
    cli = _cli()
    cli.post("/yo/encuesta", headers=ANDRES, json={"momento": "antes", "puntaje": 4})
    for _ in range(3):
        p = cli.post("/practica", json={}, headers=ANDRES).json()
        cli.post(f"/practica/{p['id']}/respuesta", headers=ANDRES,
                 json={"texto": "Saludo, escucho con calma, explico con lenguaje claro y confirmo que entendió."})
    e = cli.get("/reto/encuesta", headers=ANDRES).json()
    assert e["practicas_desde_antes"] >= 3 and e["pedir"] == "despues"


def test_reservas_con_cupo_y_sesion_propia_de_la_entidad():
    cli = _cli()
    ses = cli.get("/reto/sesiones", headers=LAURA).json()["sesiones"]
    assert any(s["modalidad"] == "en_vivo" for s in ses) and any(s["modalidad"] == "curso" for s in ses)
    assert all(s["para"] in ("Todo el Distrito", "Movilidad") for s in ses)       # no ve las de Bomberos
    pres = [s for s in ses if s["modalidad"] == "presencial" and s["cupo"] and not s["es_hoy"] and s["quedan"] >= 2]
    s = pres[0]
    r = cli.post(f"/reto/sesiones/{s['id']}/reserva", headers=LAURA).json()
    assert r["sesion"]["mi_reserva"] and r["sesion"]["quedan"] == s["quedan"] - 1
    assert cli.post(f"/reto/sesiones/{s['id']}/reserva", headers=LAURA).json()["mensaje"].startswith("Ya")
    c = cli.delete(f"/reto/sesiones/{s['id']}/reserva", headers=LAURA).json()
    assert not c["sesion"]["mi_reserva"] and c["sesion"]["quedan"] == s["quedan"]
    vivo = next(x for x in ses if x["modalidad"] == "en_vivo")
    assert cli.post(f"/reto/sesiones/{vivo['id']}/reserva", headers=LAURA).status_code == 400

    # cupo lleno
    casi = next(x for x in ses if x["modalidad"] == "presencial" and x["quedan"] is not None and x["quedan"] <= 2)
    for k in range(1, 25):
        if cli.post(f"/reto/sesiones/{casi['id']}/reserva", headers={"X-Demo-Usuario": f"sdm-{k:02d}"}).status_code == 409:
            break
    assert cli.post(f"/reto/sesiones/{casi['id']}/reserva", headers=LAURA).status_code == 409

    # autogestión: el enlace crea la sesión de hoy y queda abierta con código
    n = cli.post("/reto/sesiones", headers=ENLACE, json={"titulo": "Lunes al parque con los gestores", "cupo": 40}).json()
    assert n["abierta"] and n["codigo"] and n["organiza"] == "SDM"
    assert cli.post("/reto/asistencia", headers=LAURA, json={"codigo": n["codigo"], "metodo": "qr"}).json()["ok"]
