"""Prueba de punta a punta con el proveedor de ejemplo (sin red) y una base temporal."""
import os, tempfile, pathlib

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{pathlib.Path(_tmp, 'test.db').as_posix()}"
os.environ["PROVEEDOR_IA"] = "ejemplo"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}
SG = {"X-Demo-Usuario": "demo-secretaria"}
ENLACE = {"X-Demo-Usuario": "demo-enlace-sdm"}


def test_dia_del_servidor_y_vista_de_la_secretaria():
    with TestClient(app) as cli:
        assert cli.get("/salud").json()["proveedor_ia"] == "ejemplo"
        yo = cli.get("/yo", headers=LAURA).json()
        assert yo["entidad"]["id"] == "SDM" and yo["certificacion"]["faltan"] == 1
        rec = cli.get("/yo/recomendaciones", headers=LAURA).json()
        assert rec["habilidad"] in ("tecnica", "socioemocional", "estrategica")
        p = cli.post("/practica", json={}, headers=LAURA).json()
        assert p["escenario"]["situacion"]
        r = cli.post(f"/practica/{p['id']}/respuesta", headers=LAURA,
                     json={"texto": "Saludo con amabilidad, escucho con atención, le explico con lenguaje claro y le doy turno prioritario."}).json()
        assert 0 <= r["puntaje"] <= 1 and r["puntos_ganados"] >= 10
        assert cli.post(f"/practica/{p['id']}/respuesta", headers=LAURA, json={"texto": "otra vez lo mismo, gracias"}).status_code == 409
        reps = cli.get("/repaso", headers=LAURA).json()
        assert reps and len(reps[0]["opciones"]) >= 2
        assert "acierto" in cli.post(f"/repaso/{reps[0]['id']}", headers=LAURA, json={"opcion": 0}).json()
        a = cli.post("/ayuda", headers=LAURA, json={"situacion": "Una persona me grita por teléfono porque lleva tres llamadas sin resolver"}).json()
        assert a["pasos"] and a["protocolo"]
        rep = cli.post("/reportes", headers=LAURA, json={"texto": "El botón de pago de la plataforma no carga en el celular"}).json()
        assert rep["tipo"] == "tecnico"
        assert cli.get("/guias").json()[0]["pasos"]
        assert cli.get("/logros", headers=LAURA).json()["entidades"]
        # privacidad por rol
        assert cli.get("/distrito/panel", headers=LAURA).status_code == 403
        assert cli.get("/entidades/UAECOBB/panel", headers=ENLACE).status_code == 403
        pe = cli.get("/entidades/SDM/panel", headers=ENLACE).json()
        assert pe["indicadores"]["meta_entidad"]["equipo_servicio"] == 120
        pd = cli.get("/distrito/panel", headers=SG).json()
        assert len(pd["entidades"]) == 57 and pd["total_listos_tablero_11_26"] == 1621
        codigos = [f["codigo"] for f in pd["fichas"]]
        assert codigos == ["CC-01", "CC-02", "CC-03", "CC-04", "CC-05", "CC-06"]
        csv = cli.get("/indicadores?entidad=SDM&formato=csv", headers=ENLACE).text
        assert csv.startswith("codigo;nombre")
