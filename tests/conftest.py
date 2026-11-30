import json
import os
import shutil
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
os.environ["DATOS_DIR"] = str(RAIZ / "data_sintetica")   # las pruebas nunca usan datos reales
os.environ["ASISTENTE_APAGADO"] = "1"                     # ni llaman a la API de Claude

# Usuarios ficticios solo para las pruebas (la aplicación real los lee del archivo .env)
# DP-010: usuarios ficticios para las pruebas de acceso
_DP_010 = json.loads((Path(__file__).parent / "datos" / "DP-010-acceso.json").read_text(encoding="utf-8"))
USUARIOS_PRUEBA = ";".join(f"{u['usuario']}:{u['clave']}:{u['rol']}:{u['nombre']}" for u in _DP_010["usuarios"])


@pytest.fixture
def servidor(tmp_path, monkeypatch):
    """Aplicación con estado y configuración limpios, y con los usuarios de prueba."""
    monkeypatch.setenv("ESTADO_DIR", str(tmp_path / "estado"))     # cada prueba con decisiones limpias
    shutil.copytree(RAIZ / "config", tmp_path / "config")             # y sin tocar la configuración real
    monkeypatch.setenv("CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("USUARIOS", USUARIOS_PRUEBA)
    monkeypatch.setenv("SESION_SECRETO", "secreto-solo-para-pruebas")
    from backend import auth
    auth.reiniciar_intentos()
    from backend.main import app
    return app


def _cliente(app, usuario=None, clave=None):
    from fastapi.testclient import TestClient
    c = TestClient(app)
    if usuario:
        r = c.post("/api/sesion", json={"usuario": usuario, "clave": clave})
        assert r.status_code == 200, r.text
    return c


@pytest.fixture
def cliente(servidor):
    """Sesión del jefe de cobranzas: puede hacer todo, como antes de existir los roles."""
    return _cliente(servidor, "jefa1", "clave-jefa")


@pytest.fixture
def cliente_asesor(servidor):
    return _cliente(servidor, "asesora1", "clave-asesora")


@pytest.fixture
def cliente_anonimo(servidor):
    return _cliente(servidor)
