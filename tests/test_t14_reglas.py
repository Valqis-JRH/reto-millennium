"""T-14 · RF-08, RF-09 · Cambio de regla de negocio sin tocar el código (CP-03)."""
import json
import os
from pathlib import Path

import backend.reglas as R


def test_dado_que_cambio_el_porcentaje_cuando_guardo_entonces_la_lista_usa_el_nuevo_sin_recalcular(cliente):
    r = cliente.put("/api/reglas", json={"pct_priorizado": 0.3})
    assert r.status_code == 200 and r.json()["requiere_recalculo"] is False
    lista = cliente.get("/api/contratos").json()
    assert lista["pct_priorizado"] == 0.3 and lista["priorizados"] == 9


def test_dado_que_cambio_el_umbral_cuando_guardo_entonces_pide_recalcular_y_queda_registrado(cliente):
    r = cliente.put("/api/reglas", json={"umbral_dias_atraso": 10})
    assert r.json()["requiere_recalculo"] is True
    assert cliente.get("/api/reglas").json()["umbral_dias_atraso"] == 10
    historial = json.loads((Path(os.environ["ESTADO_DIR"]) / "historial_reglas.json").read_text(encoding="utf-8"))
    assert historial[-1]["antes"]["umbral_dias_atraso"] == 7 and historial[-1]["despues"]["umbral_dias_atraso"] == 10


def test_dado_valores_fuera_de_rango_cuando_guardo_entonces_se_rechazan(cliente):
    assert cliente.put("/api/reglas", json={"pct_priorizado": 0.9}).status_code == 422
    assert cliente.put("/api/reglas", json={"horizonte_dias": 10}).status_code == 422   # avanza de 7 en 7
    assert cliente.get("/api/reglas").json()["pct_priorizado"] == 0.2


def test_dado_la_regla_del_reto_cuando_restauro_entonces_vuelven_los_valores_originales(cliente):
    cliente.put("/api/reglas", json={"umbral_dias_atraso": 14, "pct_priorizado": 0.1})
    base = cliente.get("/api/reglas").json()["regla_del_reto"]
    cliente.put("/api/reglas", json=base)
    actual = cliente.get("/api/reglas").json()
    assert all(actual[k] == v for k, v in base.items())


def test_dado_datos_de_demostracion_cuando_recalculo_entonces_regenera_con_la_regla_vigente(cliente, monkeypatch):
    llamado = {}

    class Hecho:
        returncode = 0

    def falso_run(comando, **kw):
        llamado["comando"] = comando
        return Hecho()

    monkeypatch.setattr(R.subprocess, "run", falso_run)
    r = cliente.post("/api/recalcular").json()
    assert r["estado"] == "recalculado"
    assert llamado["comando"][-1].endswith("generar_datos_sinteticos.py")


def test_dado_una_accion_cuando_la_desactivo_entonces_deja_de_sugerirse(cliente):
    sug = cliente.get("/api/contratos/CLI99017").json()["acciones"]["sugerida"]
    r = cliente.put("/api/acciones", json=[{"id": sug, "activa": False}])
    assert r.status_code == 200
    detalle = cliente.get("/api/contratos/CLI99017").json()["acciones"]
    assert detalle["sugerida"] != sug
    assert sug not in {a["id"] for a in detalle["aplican"] + detalle["no_aplican"]}


def test_dado_que_desactivo_todas_cuando_guardo_entonces_se_rechaza(cliente):
    todas = [{"id": a["id"], "activa": False} for a in cliente.get("/api/acciones").json()]
    assert cliente.put("/api/acciones", json=todas).status_code == 422
