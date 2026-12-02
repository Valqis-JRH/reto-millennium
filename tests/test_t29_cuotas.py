"""T-29 · RF-16, RN-11 · Predicción por cuota en la app (REQ-012, HU-010, CA-34 a CA-38).
Solo datos sintéticos: data_sintetica/razones_cuota_1nov.csv (src/generar_cuotas_sinteticas.py) y DP-048."""
import json
from datetime import date, datetime

import pandas as pd
import pytest

from backend import agente
from backend.config import leer_json
from backend.cuotas import SIN_SENALES_CUOTA, YA_PAGADA
from backend.sugerencias import plazo_contacto
from tests.conftest import RAIZ
from tests.test_t10_agente import ClienteFalso

DP = json.loads((RAIZ / "tests" / "datos" / "DP-048-cuotas.json").read_text(encoding="utf-8"))
CUOTAS = pd.read_csv(RAIZ / "data_sintetica" / "razones_cuota_1nov.csv")
CONTRATOS = pd.read_csv(RAIZ / "data_sintetica" / "contratos_1nov.csv")
PRIMERA = CUOTAS.sort_values("probabilidad", ascending=False).iloc[0]
PAGADA = CUOTAS[CUOTAS.razon_1 == "cuota_ya_pagada_al_corte"].iloc[0]
VALIDO = DP["textos"]["valido"]
FRASES = DP["textos"]["frases_modelo"]


def _lista(cliente, **params):
    return cliente.get("/api/cuotas", params=params).json()


# CP-48 · CA-34 ---------------------------------------------------------------------------------------------------
def test_dado_el_archivo_por_cuota_cuando_abro_la_vista_entonces_veo_todas_las_cuotas_de_mayor_a_menor_riesgo(cliente_asesor):
    # CP-48
    r = _lista(cliente_asesor)
    probs = [c["probabilidad"] for c in r["cuotas"]]
    assert r["disponible"] is True and r["total"] == len(CUOTAS) == len(r["cuotas"])
    assert probs == sorted(probs, reverse=True)
    assert r["contratos"] == CUOTAS.codigo_cliente.nunique()
    assert [c["puesto"] for c in r["cuotas"]] == list(range(1, len(CUOTAS) + 1))


def test_dado_el_20_por_ciento_cuando_corto_la_lista_entonces_usa_redondeo_como_el_notebook(cliente):
    # CP-48 (702 × 0,2 = 140 con los datos reales)
    r = _lista(cliente, pct=0.2)
    esperadas = round(len(CUOTAS) * 0.2)
    assert r["priorizadas"] == esperadas == sum(c["priorizado"] for c in r["cuotas"])
    assert all(c["priorizado"] for c in r["cuotas"][:esperadas]) and not any(c["priorizado"] for c in r["cuotas"][esperadas:])


def test_dado_una_cuota_cuando_la_listo_entonces_trae_fecha_motivo_accion_con_plazo_y_estado(cliente):
    # CP-48
    for c in _lista(cliente)["cuotas"]:
        assert c["fecha_esperada"] and c["n_cuota"] and c["motivo"]
        assert c["estado_accion"] in ("pendiente", "sin_accion")
        assert c["plazo"].startswith(("Antes del", "El mismo", "Desde el"))
        if c["nivel"] != "bajo" and not c["ya_pagada"]:
            fila = CUOTAS[(CUOTAS.codigo_cliente == c["codigo_cliente"]) & (CUOTAS.n_cuota == c["n_cuota"])].iloc[0]
            assert c["motivo"] == fila.explicacion_1 and c["fuente_motivo"] in ("Pagos", "Vehículo")
        elif not c["ya_pagada"]:
            assert c["motivo"] == SIN_SENALES_CUOTA and c["fuente_motivo"] is None


def test_dado_una_cuota_ya_pagada_cuando_la_listo_entonces_dice_que_ya_estaba_pagada(cliente):
    # CP-48
    c = next(c for c in _lista(cliente)["cuotas"] if c["codigo_cliente"] == PAGADA.codigo_cliente and c["n_cuota"] == PAGADA.n_cuota)
    assert c["ya_pagada"] and c["probabilidad"] == 0.001 and c["motivo"] == YA_PAGADA and c["nivel"] == "bajo"


def test_dado_la_regla_del_30_nov_cuando_abro_la_vista_entonces_indica_hasta_cuando_hay_datos_del_vehiculo(cliente):
    # CP-48
    r = _lista(cliente)
    assert r["ultimo_dia_gps"] == leer_json("reglas.json")["entregable_cuota"]["ultimo_dia_gps"] == "2026-11-08"
    assert r["en_gestion"] == len(CONTRATOS) - CUOTAS.codigo_cliente.nunique()


def test_dado_que_no_hay_archivo_por_cuota_cuando_abro_la_vista_entonces_avisa_y_no_marca_a_nadie(cliente, tmp_path, monkeypatch):
    # CP-48 y CP-49 (excepción)
    import shutil
    for f in ("contratos_1nov.csv", "historial_cuotas_1nov.csv", "uso_vehiculo_1nov.csv", "razones_1nov.csv"):
        shutil.copy(RAIZ / "data_sintetica" / f, tmp_path / f)
    monkeypatch.setenv("DATOS_DIR", str(tmp_path))
    r = _lista(cliente)
    assert r["disponible"] is False and r["cuotas"] == []
    assert not any(c["en_gestion"] for c in cliente.get("/api/contratos").json()["contratos"])


# CP-49 · CA-35 ---------------------------------------------------------------------------------------------------
def test_dado_contratos_en_mora_cuando_abro_contratos_por_atender_entonces_llevan_ya_en_gestion(cliente):
    # CP-49
    al_dia = set(CUOTAS.codigo_cliente)
    lista = cliente.get("/api/contratos").json()["contratos"]
    assert len(lista) == len(CONTRATOS)
    for c in lista:
        assert c["en_gestion"] is (c["codigo_cliente"] not in al_dia)
    assert any(c["en_gestion"] for c in lista) and not all(c["en_gestion"] for c in lista)


# CP-50 · CA-36 ---------------------------------------------------------------------------------------------------
def test_dado_una_cuota_priorizada_cuando_abro_su_detalle_entonces_veo_cabecera_linea_de_tiempo_y_motivos(cliente):
    # CP-50
    d = cliente.get(f"/api/cuotas/{PRIMERA.codigo_cliente}/{PRIMERA.n_cuota}").json()
    q = d["cuota"]
    assert q["n_cuota"] == PRIMERA.n_cuota and q["fecha_esperada"] == PRIMERA.fecha_esperada and q["puesto"] == 1
    assert q["dia_vencimiento"] == "miércoles 4 nov"
    del_contrato = CUOTAS[CUOTAS.codigo_cliente == PRIMERA.codigo_cliente]
    assert [p["n_cuota"] for p in d["linea_de_tiempo"]] == sorted(del_contrato.n_cuota)
    assert all(p["probabilidad"] is not None and p["fecha_esperada"] for p in d["linea_de_tiempo"])
    assert [p["actual"] for p in d["linea_de_tiempo"]].count(True) == 1
    esperadas = [t for t in (PRIMERA.explicacion_1, PRIMERA.explicacion_2) if isinstance(t, str) and t]
    assert d["explicacion"]["mostrar"] and [f["texto"] for f in d["explicacion"]["frases"]] == esperadas[:2]
    assert d["contrato"]["ya_en_atraso"] is False and d["acciones"]["sugerida"]


def test_dado_una_cuota_de_riesgo_bajo_cuando_abro_su_detalle_entonces_dice_sin_senales_fuertes(cliente):
    # CP-50
    baja = next(c for c in reversed(_lista(cliente)["cuotas"]) if c["nivel"] == "bajo" and not c["ya_pagada"])
    d = cliente.get(f"/api/cuotas/{baja['codigo_cliente']}/{baja['n_cuota']}").json()
    assert d["explicacion"]["mostrar"] is False and d["explicacion"]["frases"] == [] and d["razones"] == []
    assert d["explicacion"]["aviso"] == f"{SIN_SENALES_CUOTA}."


def test_dado_una_cuota_ya_pagada_cuando_abro_su_detalle_entonces_avisa_y_su_linea_la_marca_pagada(cliente):
    # CP-50
    d = cliente.get(f"/api/cuotas/{PAGADA.codigo_cliente}/{PAGADA.n_cuota}").json()
    assert d["cuota"]["ya_pagada"] and d["explicacion"]["aviso"] == f"{YA_PAGADA}."
    assert next(p for p in d["linea_de_tiempo"] if p["actual"])["estado"] == "pagada"


def test_dado_una_cuota_que_no_existe_cuando_la_pido_entonces_404(cliente):
    # CP-50
    assert cliente.get(f"/api/cuotas/{PRIMERA.codigo_cliente}/999").status_code == 404
    assert cliente.get("/api/cuotas/CLI00000/1").status_code == 404


def test_dado_una_cuota_cuando_la_apruebo_entonces_no_cambia_la_otra_cuota_ni_el_contrato(cliente_asesor):
    # CP-50
    cli, n = PRIMERA.codigo_cliente, int(PRIMERA.n_cuota)
    d = cliente_asesor.get(f"/api/cuotas/{cli}/{n}").json()
    r = cliente_asesor.post(f"/api/cuotas/{cli}/{n}/accion", json={"decision": "aprobada", "accion_id": d["acciones"]["sugerida"],
                                                                   "mensaje": VALIDO["mensaje"]})
    assert r.status_code == 200 and r.json()["estado_accion"] == "aprobada"
    assert r.json()["decision"]["gestor"] == "asesora1"
    estados = {(c["codigo_cliente"], c["n_cuota"]): c["estado_accion"] for c in _lista(cliente_asesor)["cuotas"]}
    assert estados[(cli, n)] == "aprobada"
    otra = next(q for q in CUOTAS[CUOTAS.codigo_cliente == cli].n_cuota if q != n)
    assert estados[(cli, int(otra))] == "pendiente"
    assert cliente_asesor.get(f"/api/contratos/{cli}").json()["decision"] is None


def test_dado_una_accion_que_no_aplica_cuando_la_apruebo_en_una_cuota_entonces_se_rechaza(cliente):
    # CP-50
    r = cliente.post(f"/api/cuotas/{PRIMERA.codigo_cliente}/{PRIMERA.n_cuota}/accion",
                     json={"decision": "aprobada", "accion_id": "no_existe"})
    assert r.status_code == 422


def test_dado_que_no_hay_sesion_cuando_pido_cuotas_entonces_401(cliente_anonimo):
    # CP-48 (mismos permisos que el resto de la app)
    assert cliente_anonimo.get("/api/cuotas").status_code == 401


# CP-51 · CA-37 ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("caso", DP["plazos"], ids=[c["caso"] for c in DP["plazos"]])
def test_dado_un_vencimiento_cuando_calculo_el_plazo_entonces_es_el_ultimo_momento_permitido_antes(caso):
    # CP-51
    contacto = leer_json("reglas.json")["contacto"]
    p = plazo_contacto(date.fromisoformat(caso["vence"]), datetime.fromisoformat(caso["desde"]), contacto)
    assert p["hasta"] == caso["hasta"] and p["mismo_dia"] is caso["mismo_dia"] and p["texto"] == caso["texto"]


def test_dado_la_vista_cuando_listo_las_cuotas_entonces_ningun_plazo_cae_despues_del_vencimiento(cliente):
    # CP-51
    for c in _lista(cliente)["cuotas"]:
        d = cliente.get(f"/api/cuotas/{c['codigo_cliente']}/{c['n_cuota']}").json() if c["puesto"] <= 3 else None
        if d:
            hasta = d["cuota"]["plazo"]["hasta"]
            assert hasta[:10] <= c["fecha_esperada"] and "07:00" <= hasta[11:] <= "20:00"


# CP-52 · CA-38 ---------------------------------------------------------------------------------------------------
def test_dado_un_texto_valido_cuando_lo_reviso_entonces_pasa():
    # CP-52
    final, motivo = agente.revisar_cuota(VALIDO, FRASES, ["Pagos", "Pagos"])
    assert final and motivo == ""


@pytest.mark.parametrize("caso", DP["textos"]["no_validos"], ids=[c["motivo"] for c in DP["textos"]["no_validos"]])
def test_dado_un_texto_que_rompe_una_regla_cuando_lo_reviso_entonces_se_rechaza(caso):
    # CP-52
    final, motivo = agente.revisar_cuota({"explicacion": caso["explicacion"], "mensaje": caso["mensaje"]}, FRASES, ["Pagos", "Pagos"])
    assert final is None and motivo


def _con_agente(monkeypatch):
    monkeypatch.setenv("ASISTENTE_APAGADO", "0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-falsa")


def test_dado_una_cuota_cuando_el_agente_responde_entonces_usa_sus_herramientas_y_sus_controles(cliente, monkeypatch):
    # CP-52
    from backend.main import detalle_cuota
    d = detalle_cuota(PRIMERA.codigo_cliente, int(PRIMERA.n_cuota))
    accion = next(a for a in d["acciones"]["aplican"] if a["sugerida"])
    bueno = {"explicacion": "Ya pagó varias cuotas con más de una semana de retraso y en los últimos días el vehículo trabajó bastante menos.",
             "mensaje": VALIDO["mensaje"]}
    falso = ClienteFalso(bueno, herramientas=("ver_cuota", "ver_historial_pagos"))
    r = agente.asistir_cuota(d, accion, d["explicacion"]["texto"], cliente=falso)
    assert r["origen"] == "agente" and r["herramientas"] == ["Resumen de la cuota", "Historial de pagos"]


def test_dado_que_el_agente_menciona_el_gps_cuando_no_corrige_entonces_se_usa_el_respaldo(cliente):
    # CP-52
    from backend.main import detalle_cuota
    d = detalle_cuota(PRIMERA.codigo_cliente, int(PRIMERA.n_cuota))
    accion = next(a for a in d["acciones"]["aplican"] if a["sugerida"])
    malo = DP["textos"]["no_validos"][-1]
    r = agente.asistir_cuota(d, accion, d["explicacion"]["texto"], cliente=ClienteFalso(malo, herramientas=()))
    assert r["origen"] == "respaldo"


def test_dado_el_asistente_apagado_cuando_pido_el_texto_de_una_cuota_entonces_frases_del_modelo_y_plantilla_con_fecha(cliente):
    # CP-52
    r = cliente.post(f"/api/cuotas/{PRIMERA.codigo_cliente}/{PRIMERA.n_cuota}/asistente", json={}).json()
    d = cliente.get(f"/api/cuotas/{PRIMERA.codigo_cliente}/{PRIMERA.n_cuota}").json()
    assert r["origen"] == "respaldo" and r["explicacion"] == d["explicacion"]["texto"]
    if any(a["id"] == r["accion_id"] and a["contacta_cliente"] for a in d["acciones"]["aplican"]):
        assert "miércoles 4 nov" in r["mensaje"]
    assert "gps" not in r["mensaje"].lower()
    for c in _lista(cliente)["cuotas"][:6]:   # ninguna plantilla menciona el GPS al titular
        t = cliente.post(f"/api/cuotas/{c['codigo_cliente']}/{c['n_cuota']}/asistente", json={}).json()
        assert not any(p in f" {t['mensaje'].lower()}" for p in agente.SEGUIMIENTO_EN_MENSAJE)


# CP-54 · CA-5 de REQ-012 (tono del 1 dic) -----------------------------------------------------------------------
@pytest.mark.parametrize("accion", [a for a in leer_json("acciones.json") if a["contacta_cliente"]], ids=lambda a: a["id"])
def test_dado_un_cliente_al_dia_cuando_uso_la_plantilla_entonces_solo_recuerda_la_cuota_y_ofrece_ayuda(cliente, accion):
    # CP-54: tono preventivo, sin preguntar por el pago y coherente con la acción del botón
    from backend.main import detalle_cuota
    d = detalle_cuota(PRIMERA.codigo_cliente, int(PRIMERA.n_cuota))
    r = agente.respaldo_cuota(d, accion, d["explicacion"]["texto"])
    m = r["mensaje"].lower()
    assert f"cuota {int(PRIMERA.n_cuota)} vence el" in m
    assert "estamos para ayudarle" in m or "cuéntenos" in m
    assert not any(p in m for p in agente.PREGUNTA_POR_EL_PAGO)
    assert not any(p in f" {m}" for p in agente.SEGUIMIENTO_EN_MENSAJE)
    if accion["id"] == "plan_pagos":
        assert "fraccionar" in m
    if accion["id"] == "consulta_uso_vehiculo":
        assert "vehículo" in m


def test_dado_un_cliente_al_dia_cuando_el_agente_pregunta_por_el_pago_entonces_se_usa_el_respaldo(cliente):
    # CP-54
    from backend.main import detalle_cuota
    d = detalle_cuota(PRIMERA.codigo_cliente, int(PRIMERA.n_cuota))
    accion = next(a for a in d["acciones"]["aplican"] if a["sugerida"])
    malo = next(c for c in DP["textos"]["no_validos"] if c["motivo"].startswith("pregunta por el pago"))
    r = agente.asistir_cuota(d, accion, d["explicacion"]["texto"], cliente=ClienteFalso(malo, herramientas=()))
    assert r["origen"] == "respaldo" and "¿cómo va con el pago?" not in r["mensaje"].lower()
