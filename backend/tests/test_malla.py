"""Malla: el mapa de troncales con el estado de cada estación para la persona. Base temporal, sin red."""
import json, os, tempfile, pathlib

_tmp = tempfile.mkdtemp()
os.environ.setdefault("DATABASE_URL", f"sqlite:///{pathlib.Path(_tmp, 'test_malla.db').as_posix()}")
os.environ["PROVEEDOR_IA"] = "ejemplo"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.config import DATA  # noqa: E402
from app.contenidos import casos_por_id  # noqa: E402

LAURA = {"X-Demo-Usuario": "demo-movilidad"}


def _cli():
    cli = TestClient(app)
    cli.__enter__()
    assert cli.post("/demo/reiniciar").json()["ok"]
    return cli


def test_datos_de_la_malla_cubren_el_manual():
    m = json.loads((DATA / "malla.json").read_text(encoding="utf-8"))
    ests = [e for t in m["troncales"] for e in t["estaciones"]]
    assert 35 <= len(ests) <= 45
    assert len({e["id"] for e in ests}) == len(ests)                       # ids únicos
    assert all(t["estaciones"][-1]["tipo"] == "portal" for t in m["troncales"])
    usados = {p for e in ests for p in e["protocolos"]}
    assert usados == set(casos_por_id())                                   # los 26 protocolos del Manual
    for e in ests:
        assert e["material"] and all(x["sugerido"] for x in e["material"])  # material marcado como sugerido
        assert "estacion" not in e and e["tema"]                             # el nombre visible es el tema
        assert 1 <= len(e["corto"].split()) <= 4 and len(e["corto"]) <= 23   # cabe en el mapa sin montarse


# Nombres de troncales, estaciones y portales del sistema de transporte que ya no deben aparecer (decisión de Juan).
NOMBRES_VIEJOS = [
    "TransMilenio", "Calle 26", "Caracas", "Américas", "Suba", "Calle 80", "Avenida Jiménez", "Jiménez", "El Dorado",
    "Usme", "Portal de", "Centro Memoria", "Plaza de la Democracia", "Ciudad Universitaria", "Corferias", "Hortúa",
    "Nariño", "Restrepo", "Olaya", "Quiroga", "Santa Lucía", "San Facón", "Ricaurte", "Zona Industrial", "Puente Aranda",
    "Carrera 32", "Pradera", "Distrito Grafiti", "Marsella", "Mundo Aventura", "Mandalay", "Banderas", "Transversal 86",
    "Biblioteca Tintal", "Patio Bonito", "Calle 100", "Puentelargo", "Humedal Córdoba", "Niza", "Calle 127", "Gratamira",
    "21 Ángeles", "La Campiña", "Escuela Militar", "Carrera 53", "Minuto de Dios", "Carrera 77", "Quirigua", "Helmut",
]


def test_sin_nombres_del_sistema_de_transporte():
    raiz = DATA.parent.parent
    archivos = [DATA / "malla.json", raiz / "backend/app/rutas_malla.py", raiz / "frontend/src/vistas/Malla.tsx",
                raiz / "frontend/src/api_malla.ts", raiz / "frontend/src/estilos_malla.css"]
    for f in archivos:
        if f.exists():   # en el contenedor del backend no viene el frontend
            texto = f.read_text(encoding="utf-8")
            assert not [n for n in NOMBRES_VIEJOS if n in texto], f.name


def test_mi_malla_estados_y_proxima_parada():
    cli = _cli()
    m = cli.get("/yo/malla", headers=LAURA).json()
    ests = [e for t in m["troncales"] for e in t["estaciones"]]
    assert {e["estado"] for e in ests} <= {"hecha", "en_curso", "por_hacer"}
    assert m["resumen"]["total"] == len(ests)
    assert m["resumen"]["hechas"] == sum(t["avance"]["hechas"] for t in m["troncales"])
    px = m["proxima"]
    assert px and px["motivo"] and px["tema"] and px["corto"] and "estacion" not in px
    assert next(e for e in ests if e["id"] == px["estacion_id"])["estado"] != "hecha"

    # practicar un protocolo que no ha hecho cambia su estación
    libre = next(e for e in ests if e["protocolos"] and e["estado"] == "por_hacer")
    p = cli.post("/practica", json={"caso_id": libre["protocolos"][0]}, headers=LAURA).json()
    r = cli.post(f"/practica/{p['id']}/respuesta", headers=LAURA, json={
        "texto": "Saludo con amabilidad, escucho con atención, explico con lenguaje claro, verifico que entendió y "
                 "le doy prioridad según el protocolo del Manual; si hace falta, escalo y hago seguimiento."}).json()
    m2 = cli.get("/yo/malla", headers=LAURA).json()
    e2 = next(e for t in m2["troncales"] for e in t["estaciones"] if e["id"] == libre["id"])
    assert e2["estado"] == ("hecha" if r["puntaje"] >= 0.6 else "en_curso")


def test_malla_pide_perfil():
    cli = _cli()
    assert cli.get("/yo/malla", headers={"X-Demo-Usuario": "nadie"}).status_code == 401
