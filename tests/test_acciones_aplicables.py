"""RF-06, RF-07, RN-08 · Qué acciones aplican a cada contrato y registro de la decisión del gestor (CP-07)."""
import json
from pathlib import Path

from backend.sugerencias import evaluar_acciones

CATALOGO = json.loads((Path(__file__).resolve().parent.parent / "config/acciones.json").read_text(encoding="utf-8"))
ACTIVAS = {a["id"] for a in CATALOGO if a["activa"]}


def ids(lista):
    return {a["id"] for a in lista}


def test_dado_cualquier_contrato_cuando_evaluo_acciones_entonces_la_sugerida_aplica_y_no_hay_repetidas(cliente):
    for c in cliente.get("/api/contratos").json()["contratos"]:
        a = cliente.get(f"/api/contratos/{c['codigo_cliente']}").json()["acciones"]
        assert a["sugerida"] in ids(a["aplican"])
        assert not ids(a["aplican"]) & ids(a["no_aplican"])
        assert ids(a["aplican"]) | ids(a["no_aplican"]) == ACTIVAS
        assert all(x["motivo"] for x in a["no_aplican"])
        assert all(x["por_que"] for x in a["aplican"])


def test_dado_la_lista_y_el_detalle_cuando_comparo_entonces_sugieren_la_misma_accion(cliente):
    for c in cliente.get("/api/contratos").json()["contratos"]:
        detalle = cliente.get(f"/api/contratos/{c['codigo_cliente']}").json()
        assert c["accion_sugerida"]["id"] == detalle["acciones"]["sugerida"]


def test_dado_una_cuota_vencida_cuando_evaluo_entonces_recordatorio_y_seguimiento_no_aplican(cliente):
    detalle = cliente.get("/api/contratos/CLI99017").json()
    assert detalle["contrato"]["ya_en_atraso"]
    bloqueadas = {a["id"]: a["motivo"] for a in detalle["acciones"]["no_aplican"]}
    assert "recordatorio_anticipado" in bloqueadas and "ya venció" in bloqueadas["recordatorio_anticipado"]
    assert "seguimiento_normal" in bloqueadas


def test_dado_semanas_sin_senal_cuando_evaluo_entonces_revisar_gps_aplica_solo_si_hay_dos_o_mas(cliente):
    con = cliente.get("/api/contratos/CLI99026").json()["acciones"]
    sin = cliente.get("/api/contratos/CLI99001").json()["acciones"]
    assert "revisar_equipo_gps" in ids(con["aplican"])
    assert "revisar_equipo_gps" in ids(sin["no_aplican"])


def test_dado_un_contrato_sin_cuotas_refinanciadas_cuando_evaluo_entonces_refinanciamiento_no_aplica():
    r = evaluar_acciones({"nivel": "alto", "ya_en_atraso": True}, [], CATALOGO)
    assert "refinanciamiento" in ids(r["no_aplican"])
    r = evaluar_acciones({"nivel": "alto", "ya_en_atraso": True}, [{"variable": "dificultad", "valor": 1}], CATALOGO)
    assert "refinanciamiento" in ids(r["aplican"])


def test_dado_una_accion_desactivada_cuando_evaluo_entonces_no_aparece():
    catalogo = [dict(a, activa=a["id"] != "llamada_gestor") for a in CATALOGO]
    r = evaluar_acciones({"nivel": "alto", "ya_en_atraso": True}, [], catalogo)
    assert "llamada_gestor" not in ids(r["aplican"]) | ids(r["no_aplican"])
    assert r["sugerida"] != "llamada_gestor"


def test_dado_la_sugerida_cuando_el_gestor_la_aprueba_entonces_queda_aprobada(cliente):
    sug = cliente.get("/api/contratos/CLI99017").json()["acciones"]["sugerida"]
    r = cliente.post("/api/contratos/CLI99017/accion", json={"decision": "aprobada", "accion_id": sug})
    assert r.status_code == 200 and r.json()["estado_accion"] == "aprobada"
    fila = next(c for c in cliente.get("/api/contratos").json()["contratos"] if c["codigo_cliente"] == "CLI99017")
    assert fila["estado_accion"] == "aprobada"


def test_dado_otra_accion_que_aplica_cuando_el_gestor_la_aprueba_entonces_queda_cambiada(cliente):
    a = cliente.get("/api/contratos/CLI99017").json()["acciones"]
    otra = next(x["id"] for x in a["aplican"] if not x["sugerida"])
    r = cliente.post("/api/contratos/CLI99017/accion", json={"decision": "aprobada", "accion_id": otra})
    assert r.json()["estado_accion"] == "cambiada"
    fila = next(c for c in cliente.get("/api/contratos").json()["contratos"] if c["codigo_cliente"] == "CLI99017")
    assert fila["accion_sugerida"]["id"] == otra


def test_dado_una_accion_que_no_aplica_cuando_intento_aprobarla_entonces_se_rechaza(cliente):
    r = cliente.post("/api/contratos/CLI99017/accion", json={"decision": "aprobada", "accion_id": "recordatorio_anticipado"})
    assert r.status_code == 422


def test_dado_un_contrato_cuando_el_gestor_descarta_entonces_queda_sin_accion(cliente):
    r = cliente.post("/api/contratos/CLI99017/accion", json={"decision": "descartada"})
    assert r.json()["estado_accion"] == "sin_accion"


def test_dado_una_cuota_vencida_cuando_abro_el_detalle_entonces_la_linea_de_tiempo_empieza_por_ella(cliente):
    # CP-43 (desde REQ-010 la línea muestra todas las vencidas y luego 2 por vencer)
    linea = cliente.get("/api/contratos/CLI99017").json()["linea_de_tiempo"]
    vencidas = [p for p in linea if p["estado"] == "vencida"]
    assert linea[0]["estado"] == "vencida" and linea[0]["dias"] > 0 and len(vencidas) >= 1
    assert [p["estado"] for p in linea[len(vencidas):]] == ["por_vencer", "por_vencer"]


def test_dado_el_detalle_cuando_lo_leo_entonces_los_textos_no_usan_separadores_de_punto_medio(cliente):
    detalle = json.dumps(cliente.get("/api/contratos/CLI99013").json(), ensure_ascii=False)
    assert "·" not in detalle
