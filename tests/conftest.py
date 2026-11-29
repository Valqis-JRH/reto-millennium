import os
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
os.environ["DATOS_DIR"] = str(RAIZ / "data_sintetica")   # las pruebas nunca usan datos reales


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("ESTADO_DIR", str(tmp_path))     # cada prueba con decisiones limpias
    from fastapi.testclient import TestClient
    from backend.main import app
    return TestClient(app)
