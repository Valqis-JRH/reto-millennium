"""T-21 · RF-12 · Transparencia del asistente (REQ-006, HU-006, CA-19, CA-20). Datos: DP-023, solo sintéticos."""
import json
from pathlib import Path

import pytest

from backend import agente
from tests.test_t10_agente import BUENO, ClienteFalso, _caso

DP = json.loads((Path(__file__).parent / "datos" / "DP-023-transparencia.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("m", DP["modos"], ids=lambda m: m["nombre"])
def test_dado_una_situacion_del_asistente_cuando_consulto_el_estado_entonces_dice_el_modo_efectivo(m, cliente, monkeypatch):
    # CP-24
    entorno = {"ASISTENTE_APAGADO": "1" if m["apagado"] else "", "ANTHROPIC_API_KEY": m["clave"]}
    monkeypatch.setattr(agente, "variable", lambda nombre, defecto="": entorno.get(nombre, defecto))   # ignora el .env real
    monkeypatch.setattr(agente, "_libreria_disponible", lambda: m["libreria"])
    r = cliente.get("/api/asistente/estado").json()
    assert (r["modo"], r["motivo_respaldo"]) == (m["esperado"]["modo"], m["esperado"]["motivo"])
    assert "sk-ant-falsa" not in json.dumps(r)   # nunca se muestra la clave


def _con_agente(monkeypatch):
    monkeypatch.setenv("ASISTENTE_APAGADO", "0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-falsa")


def _cambiar_reglas(cambios: dict, ruta_reglas):
    datos = json.loads(ruta_reglas.read_text(encoding="utf-8"))
    for k, v in cambios.items():
        if k == "contacto":
            datos["contacto"][v[0]] = v[1]
        else:
            datos[k] = v
    ruta_reglas.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def test_dado_un_mensaje_guardado_cuando_cambian_las_reglas_de_contacto_entonces_se_genera_de_nuevo(cliente, monkeypatch):
    # CP-25
    import os
    _con_agente(monkeypatch)
    d, accion = _caso()
    primero = ClienteFalso(BUENO)
    agente.asistir(d, accion, d["explicacion"]["texto"], cliente=primero)
    c = DP["cambio_de_contacto"]
    _cambiar_reglas({"contacto": (c["clave"], c["valor_nuevo"])}, Path(os.environ["CONFIG_DIR"]) / "reglas.json")
    segundo = ClienteFalso(BUENO)
    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=segundo)
    assert r["origen"] == "agente" and segundo.llamadas > 0


def test_dado_un_mensaje_guardado_cuando_cambia_solo_el_porcentaje_priorizado_entonces_se_reutiliza(cliente, monkeypatch):
    # CP-25
    import os
    _con_agente(monkeypatch)
    d, accion = _caso()
    agente.asistir(d, accion, d["explicacion"]["texto"], cliente=ClienteFalso(BUENO))
    p = DP["cambio_de_porcentaje"]
    _cambiar_reglas({p["clave"]: p["valor_nuevo"]}, Path(os.environ["CONFIG_DIR"]) / "reglas.json")
    segundo = ClienteFalso(BUENO)
    agente.asistir(d, accion, d["explicacion"]["texto"], cliente=segundo)
    assert segundo.llamadas == 0


def test_dado_que_la_api_falla_cuando_se_usa_el_respaldo_entonces_no_se_guarda_y_se_reintenta(cliente, monkeypatch):
    # CP-25
    _con_agente(monkeypatch)
    d, accion = _caso()

    class Roto:
        messages = None

        def __init__(self):
            self.messages = self

        def create(self, **kw):
            raise TimeoutError("sin respuesta")

    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=Roto())
    assert r["origen"] == "respaldo"
    siguiente = ClienteFalso(BUENO)
    assert agente.asistir(d, accion, d["explicacion"]["texto"], cliente=siguiente)["origen"] == "agente"
