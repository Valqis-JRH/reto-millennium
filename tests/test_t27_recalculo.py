"""T-27 · RF-08, RN-07 · Recalcular el modelo real desde la pantalla de Reglas (REQ-011, HU-003, CA-08) (CP-46).
Usa un proceso simulado en lugar del notebook: no lee data/ ni ejecuta el modelo real."""
import sys
import time
from pathlib import Path

import pytest

from backend import recalculo
from backend import reglas as R


def _simulado(tmp_path, cuerpo: str):
    guion = tmp_path / "recalculo_simulado.py"
    guion.write_text(cuerpo, encoding="utf-8")
    return [sys.executable, str(guion)]


BIEN = 'import time\nprint("PASO 1", flush=True)\ntime.sleep(0.4)\nprint("PASO 2", flush=True)\ntime.sleep(0.2)\nprint("LISTO", flush=True)\n'
FALLA = 'print("PASO 1", flush=True)\nprint("ERROR El modelo falló al ejecutarse (KeyError: columna)", flush=True)\nraise SystemExit(1)\n'


@pytest.fixture
def modelo_real(servidor, monkeypatch, tmp_path):
    """Hace creer al servidor que usa el modelo real (salidas/) y deja el recálculo sin estado previo."""
    monkeypatch.setattr(R, "carpeta_datos", lambda: tmp_path / "salidas")
    recalculo.reiniciar()
    yield
    for _ in range(50):   # no dejar un recálculo corriendo para la siguiente prueba
        if recalculo.estado()["estado"] != "en_curso":
            break
        time.sleep(0.1)
    recalculo.reiniciar()


def _esperar(cliente, segundos=10):
    pasos = set()
    for _ in range(segundos * 10):
        e = cliente.get("/api/recalcular/estado").json()
        pasos.add(e["paso"])
        if e["estado"] != "en_curso":
            return e, pasos
        time.sleep(0.1)
    raise AssertionError("el recálculo no terminó")


def test_dado_el_modelo_real_cuando_el_jefe_recalcula_entonces_avanza_por_los_2_pasos_y_termina(cliente, modelo_real, monkeypatch, tmp_path):
    # CP-46
    monkeypatch.setattr(recalculo, "COMANDO", _simulado(tmp_path, BIEN))
    r = cliente.post("/api/recalcular")
    assert r.status_code == 200 and r.json()["estado"] == "en_curso" and r.json()["paso"] == 1
    final, pasos = _esperar(cliente)
    assert final["estado"] == "listo" and "probabilidades nuevas" in final["mensaje"]
    assert final["gestor"] == "Jefa de Cobranzas" and final["fin"]


def test_dado_un_recalculo_en_curso_cuando_se_pide_otro_entonces_responde_409(cliente, modelo_real, monkeypatch, tmp_path):
    # CP-46
    monkeypatch.setattr(recalculo, "COMANDO", _simulado(tmp_path, BIEN))
    assert cliente.post("/api/recalcular").status_code == 200
    assert cliente.post("/api/recalcular").status_code == 409
    _esperar(cliente)


def test_dado_que_el_modelo_falla_cuando_recalculo_entonces_el_estado_dice_el_motivo(cliente, modelo_real, monkeypatch, tmp_path):
    # CP-46
    monkeypatch.setattr(recalculo, "COMANDO", _simulado(tmp_path, FALLA))
    cliente.post("/api/recalcular")
    final, _ = _esperar(cliente)
    assert final["estado"] == "error" and "KeyError" in final["mensaje"]


def test_dado_un_recalculo_cuando_termina_entonces_queda_el_registro_en_estado(cliente, modelo_real, monkeypatch, tmp_path):
    # CP-46
    import os
    monkeypatch.setattr(recalculo, "COMANDO", _simulado(tmp_path, BIEN))
    cliente.post("/api/recalcular")
    _esperar(cliente)
    registro = Path(os.environ["ESTADO_DIR"]) / "recalculo.log"
    assert "PASO 2" in registro.read_text(encoding="utf-8")


def test_dado_un_asesor_cuando_pide_recalcular_entonces_recibe_403_pero_puede_ver_el_avance(cliente_asesor, modelo_real):
    # CP-46
    assert cliente_asesor.post("/api/recalcular").status_code == 403
    assert cliente_asesor.get("/api/recalcular/estado").json()["estado"] == "inactivo"


def test_dado_datos_de_demostracion_cuando_recalculo_entonces_regenera_al_instante(cliente):
    # CP-46 (sin cambios respecto de T-14)
    r = cliente.post("/api/recalcular").json()
    assert r["estado"] == "recalculado"
