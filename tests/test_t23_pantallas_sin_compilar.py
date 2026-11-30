"""T-23 · RF-13 · Aviso si faltan las pantallas compiladas y nada fuera de frontend/dist (REQ-007, HU-007, CA-27)."""
from fastapi.responses import FileResponse

from backend import main


def test_dado_que_falta_frontend_dist_cuando_abro_la_app_entonces_veo_como_compilar_las_pantallas(cliente_anonimo, monkeypatch, tmp_path):
    # CP-33
    monkeypatch.setattr(main, "FRONTEND_DIST", tmp_path / "no_existe")
    r = cliente_anonimo.get("/")
    assert r.status_code == 503
    assert "text/html" in r.headers["content-type"]
    assert "npm run build" in r.text and "frontend/dist" in r.text


def test_dado_que_falta_frontend_dist_cuando_pido_la_api_entonces_sigue_funcionando(cliente, monkeypatch, tmp_path):
    # CP-33
    monkeypatch.setattr(main, "FRONTEND_DIST", tmp_path / "no_existe")
    assert cliente.get("/api/reglas").status_code == 200


def test_dado_frontend_dist_cuando_abro_una_ruta_de_la_app_entonces_recibo_la_pagina(cliente_anonimo):
    # CP-33
    r = cliente_anonimo.get("/contrato/CLI99001")
    assert r.status_code == 200 and "<div id=\"root\">" in r.text


def test_dado_una_ruta_fuera_de_frontend_dist_cuando_la_pido_entonces_no_se_entrega_ese_archivo():
    # CP-33
    r = main.app_web("../../README.md")
    assert isinstance(r, FileResponse)
    assert str(r.path).endswith("index.html")
