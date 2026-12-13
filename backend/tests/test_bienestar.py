"""Respira (solo agregado, sin persona) y avatar con recompensas. Proveedor de ejemplo y base temporal."""
import os, tempfile, pathlib

if "DATABASE_URL" not in os.environ:
    os.environ["DATABASE_URL"] = f"sqlite:///{pathlib.Path(tempfile.mkdtemp(), 'test.db').as_posix()}"
os.environ["PROVEEDOR_IA"] = "ejemplo"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.modelos_bienestar import UsoRespira  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}
ANDRES = {"X-Demo-Usuario": "demo-bomberos"}
ENLACE_SDM = {"X-Demo-Usuario": "demo-enlace-sdm"}
ENLACE_BOM = {"X-Demo-Usuario": "demo-enlace-bomberos"}
SG = {"X-Demo-Usuario": "demo-secretaria"}


def test_respira_contenido_y_rutas():
    with TestClient(app) as cli:
        r = cli.get("/bienestar/respira", headers=LAURA).json()
        assert {e["codigo"] for e in r["ejercicios"]} == {"446", "caja"}
        assert [f["seg"] for f in r["ejercicios"][0]["fases"]] == [4, 4, 6]
        codigos = {t["codigo"] for t in r["tecnicas"]}
        assert {"dedos", "agua", "soltar"} <= codigos          # lo que nombró la Secretaría
        rutas = {x["codigo"]: x for x in r["rutas"]}
        assert rutas["106"]["telefono"] == "106" and rutas["106"]["verificado"]
        assert rutas["arl"]["detalle"].startswith("[") and not rutas["arl"]["verificado"]   # lo que falta, entre corchetes
        assert "reemplaza a un profesional" in r["aviso"] and "106" in r["aviso"]


def test_respira_solo_guarda_agregados_sin_persona():
    # la tabla no tiene ninguna columna que apunte a la persona ni al momento exacto
    columnas = set(UsoRespira.__table__.columns.keys())
    assert not {"cuidador_id", "fecha", "creado", "hora", "texto"} & columnas
    with TestClient(app) as cli:
        antes = cli.get("/bienestar/respira/agregado", headers=ENLACE_SDM).json()
        assert antes["entidad"] == "SDM" and antes["minimo_grupo"] == 5
        r = cli.post("/bienestar/respira/uso", headers=LAURA, json={"recurso": "respiracion", "origen": "ayuda"})
        assert r.status_code == 200 and "demo-movilidad" not in r.text
        despues = cli.get("/bienestar/respira/agregado", headers=ENLACE_SDM).json()
        assert despues["total"] == antes["total"] + 1
        assert despues["por_recurso"]["respiracion"] == antes["por_recurso"]["respiracion"] + 1
        assert "demo-movilidad" not in str(despues) and "Laura" not in str(despues)
        assert cli.post("/bienestar/respira/uso", headers=LAURA, json={"recurso": "otra"}).status_code == 422


def test_respira_agregado_por_rol_y_umbral():
    with TestClient(app) as cli:
        assert cli.get("/bienestar/respira/agregado", headers=LAURA).status_code == 403
        assert cli.get("/bienestar/respira/agregado?entidad=UAECOBB", headers=ENLACE_SDM).status_code == 403
        bom = cli.get("/bienestar/respira/agregado", headers=ENLACE_BOM).json()
        meses = {m["periodo"]: m["veces"] for m in bom["por_mes"]}
        assert meses["2026-09"] is None                         # 4 usos de ejemplo en sep: «menos de 5»
        assert meses["2026-11"] == 12
        d = cli.get("/bienestar/respira/agregado", headers=SG).json()
        assert d["entidad"] == "Distrito" and {e["id"] for e in d["por_entidad"]} >= {"SDM", "UAECOBB"}


def test_avatar_guarda_y_respeta_desbloqueos():
    with TestClient(app) as cli:
        a = cli.get("/yo/avatar", headers=LAURA).json()
        cat = {x["codigo"]: x for x in a["catalogo"]}
        assert cat["gorra"]["desbloqueado"] and cat["chaqueta"]["desbloqueado"]   # Laura ya hizo su primera práctica
        assert not cat["capa"]["desbloqueado"] and cat["capa"]["detalle_progreso"]
        assert a["color"] in a["colores"]
        # lo bloqueado no se puede poner
        assert cli.put("/yo/avatar", headers=LAURA, json={"color": "verde", "accesorios": ["capa"]}).status_code == 422
        # color fuera de la paleta
        assert cli.put("/yo/avatar", headers=LAURA, json={"color": "#000", "accesorios": []}).status_code == 422
        ok = cli.put("/yo/avatar", headers=LAURA, json={"color": "lila", "accesorios": ["chaqueta", "gorra"]})
        assert ok.status_code == 200 and ok.json()["accesorios"] == ["chaqueta", "gorra"]
        assert cli.get("/yo/avatar", headers=LAURA).json()["color"] == "lila"
        # el avatar es de cada quien
        assert cli.get("/yo/avatar", headers=ANDRES).json()["color"] == "verde"


def test_avatar_una_sola_cosa_en_la_cabeza():
    from datetime import date
    from app.db import SesionLocal
    from app.modelos import Insignia
    with TestClient(app) as cli:
        with SesionLocal() as db:
            db.add(Insignia(cuidador_id="demo-movilidad", codigo="escucha_activa", nombre="Escucha activa", obtenida=date.today()))
            db.commit()
        cat = {x["codigo"]: x["desbloqueado"] for x in cli.get("/yo/avatar", headers=LAURA).json()["catalogo"]}
        assert cat["audifonos"]
        r = cli.put("/yo/avatar", headers=LAURA, json={"color": "verde", "accesorios": ["gorra", "audifonos"]})
        assert r.status_code == 422
        assert cli.put("/yo/avatar", headers=LAURA, json={"color": "verde", "accesorios": ["audifonos"]}).status_code == 200


def test_avatar_se_desbloquea_al_ganar_insignia():
    with TestClient(app) as cli:
        antes = {x["codigo"]: x["desbloqueado"] for x in cli.get("/yo/avatar", headers=ANDRES).json()["catalogo"]}
        cli.get("/logros", headers=ANDRES)                      # insignia «Embajador del Distrito»
        despues = {x["codigo"]: x["desbloqueado"] for x in cli.get("/yo/avatar", headers=ANDRES).json()["catalogo"]}
        assert not antes["megafono"] and despues["megafono"]
        r = cli.put("/yo/avatar", headers=ANDRES, json={"color": "cielo", "accesorios": ["megafono", "gorra"]})
        assert r.status_code == 200 and "megafono" in r.json()["accesorios"]
