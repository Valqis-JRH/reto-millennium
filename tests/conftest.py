import os
import shutil
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
os.environ["DATOS_DIR"] = str(RAIZ / "data_sintetica")   # las pruebas nunca usan datos reales
os.environ["ASISTENTE_APAGADO"] = "1"                     # ni llaman a la API de Claude


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("ESTADO_DIR", str(tmp_path / "estado"))     # cada prueba con decisiones limpias
    shutil.copytree(RAIZ / "config", tmp_path / "config")             # y sin tocar la configuración real
    monkeypatch.setenv("CONFIG_DIR", str(tmp_path / "config"))
    from fastapi.testclient import TestClient
    from backend.main import app
    return TestClient(app)
