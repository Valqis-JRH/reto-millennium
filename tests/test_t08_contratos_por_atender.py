"""T-08 · RF-03, RF-04 · Lista de contratos por atender."""
import math


def test_dado_pct_por_defecto_cuando_abro_la_lista_entonces_esta_ordenada_por_riesgo(cliente):
    # CP-03 (parte de la lista)
    cuerpo = cliente.get("/api/contratos").json()
    probs = [c["probabilidad"] for c in cuerpo["contratos"]]
    assert probs == sorted(probs, reverse=True)
    assert cuerpo["pct_priorizado"] == 0.20


def test_dado_20_por_ciento_cuando_abro_la_lista_entonces_prioriza_los_primeros(cliente):
    # CP-03
    cuerpo = cliente.get("/api/contratos").json()
    esperados = math.ceil(cuerpo["total"] * 0.20)
    assert cuerpo["priorizados"] == esperados
    marcados = [c["priorizado"] for c in cuerpo["contratos"]]
    assert marcados == [True] * esperados + [False] * (cuerpo["total"] - esperados)


def test_dado_que_cambio_a_30_por_ciento_cuando_abro_la_lista_entonces_la_linea_se_mueve(cliente):
    # CP-03
    a = cliente.get("/api/contratos?pct=0.2").json()["priorizados"]
    b = cliente.get("/api/contratos?pct=0.3").json()["priorizados"]
    assert b > a


def test_dado_un_pct_invalido_cuando_abro_la_lista_entonces_responde_error(cliente):
    assert cliente.get("/api/contratos?pct=1.5").status_code == 422


def test_dado_contratos_con_cuota_vencida_cuando_abro_la_lista_entonces_muestran_ya_en_atraso(cliente):
    # CA-04
    contratos = cliente.get("/api/contratos").json()["contratos"]
    en_atraso = [c for c in contratos if c["ya_en_atraso"]]
    assert en_atraso and all(c["max_dias_vencida"] > 0 for c in en_atraso)
    assert all(c["max_dias_vencida"] == 0 for c in contratos if not c["ya_en_atraso"])


def test_dado_la_lista_cuando_la_abro_entonces_cada_contrato_trae_accion_del_catalogo_y_proxima_cuota(cliente):
    cuerpo = cliente.get("/api/contratos").json()
    ids = {a["id"] for a in cliente.get("/api/acciones").json() if a["activa"]}
    for c in cuerpo["contratos"]:
        assert c["accion_sugerida"]["id"] in ids
        assert c["proxima_cuota"]["n_cuota"] > 0
    r = cuerpo["resumen"]
    assert r["priorizados_en_atraso"] + r["priorizados_al_dia"] == cuerpo["priorizados"]
