"""T-24 · RF-14, RN-08 · Frases del modelo tal cual, «por qué» solo en priorizados y acciones con los nombres nuevos
(REQ-008, HU-008, CA-29 a CA-32). Solo datos sintéticos (data_sintetica/)."""
import pandas as pd

from backend import agente
from backend.datos import razones_internas
from backend.explicacion import AVISO_BAJO
from backend.sugerencias import caida_uso, evaluar_acciones
from tests.conftest import RAIZ
from tests.test_t10_agente import BUENO, ClienteFalso

RAZONES = pd.read_csv(RAIZ / "data_sintetica" / "razones_1nov.csv").set_index("codigo_cliente")
PRIMERO, ULTIMO = "CLI99017", "CLI99030"
# Los motivos de CLI99017 son solo de pagos: la explicación del agente no debe hablar del vehículo (CP-45)
BUENO_PAGOS = {**BUENO, "explicacion": "Ya debe 2 cuotas y antes pagó varias con más de una semana de retraso, "
                                       "así que las próximas cuotas también podrían atrasarse."}


def test_dado_un_priorizado_cuando_abro_el_detalle_entonces_las_frases_son_exactamente_las_del_modelo(cliente):
    # CP-37
    e = cliente.get(f"/api/contratos/{PRIMERO}").json()["explicacion"]
    esperadas = [t for t in RAZONES.loc[PRIMERO, ["explicacion_1", "explicacion_2"]] if isinstance(t, str) and t]
    assert e["mostrar"] is True and e["origen"] == "modelo"
    assert [f["texto"] for f in e["frases"]] == esperadas


def test_dado_explicacion_2_vacia_cuando_leo_las_razones_entonces_queda_una_sola_frase():
    # CP-37
    fila = pd.DataFrame([{"codigo_cliente": "CLI99999", "probabilidad": 0.9, "razon_1": "atraso_promedio", "razon_2": "",
                          "explicacion_1": "En promedio pagó sus cuotas con 9.0 días de atraso", "explicacion_2": None,
                          "atraso_promedio": 9.0, "cuotas_vencidas_sin_pagar": 0}])
    r = razones_internas(fila, pd.DataFrame(columns=["codigo_cliente", "estado"]))
    con_texto = r[r.texto.notna()]
    assert list(con_texto.texto) == ["En promedio pagó sus cuotas con 9.0 días de atraso"]
    assert list(con_texto.fuente) == ["Pagos"]


def test_dado_un_no_priorizado_cuando_abro_el_detalle_entonces_no_hay_razones_sino_el_aviso(cliente):
    # CP-38
    cuerpo = cliente.get(f"/api/contratos/{ULTIMO}").json()
    assert cuerpo["explicacion"]["mostrar"] is False
    assert cuerpo["explicacion"]["aviso"] == AVISO_BAJO and cuerpo["explicacion"]["texto"] == AVISO_BAJO
    assert cuerpo["razones"] == [] and cuerpo["explicacion"]["frases"] == []


def test_dado_la_lista_cuando_la_abro_entonces_solo_el_riesgo_bajo_sin_atraso_oculta_su_motivo(cliente):
    # CP-38 (corregido el 30 nov)
    for c in cliente.get("/api/contratos").json()["contratos"]:
        if c["nivel"] != "bajo" or c["ya_en_atraso"]:
            assert c["senal_principal"] == RAZONES.loc[c["codigo_cliente"], "explicacion_1"]
        else:
            assert c["senal_principal"] == "Sin señales fuertes de atraso" and c["fuente_principal"] is None


def _con_agente(monkeypatch):
    monkeypatch.setenv("ASISTENTE_APAGADO", "0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-falsa")


def _sugerida(d):
    return next(a for a in d["acciones"]["aplican"] if a["sugerida"])


def test_dado_un_contrato_con_senales_cuando_el_asistente_responde_entonces_explica_en_lenguaje_natural(cliente, monkeypatch):
    # CP-39 (corrección del 30 nov, 12:10: el «por qué» va en lenguaje natural)
    _con_agente(monkeypatch)
    d = cliente.get(f"/api/contratos/{PRIMERO}").json()
    r = agente.asistir(d, _sugerida(d), d["explicacion"]["texto"], cliente=ClienteFalso(BUENO_PAGOS))
    assert r["origen"] == "agente" and r["explicacion"] == BUENO_PAGOS["explicacion"]


def test_dado_riesgo_bajo_sin_atraso_cuando_el_asistente_responde_entonces_el_aviso_no_cambia(cliente, monkeypatch):
    # CP-39
    _con_agente(monkeypatch)
    d = cliente.get(f"/api/contratos/{ULTIMO}").json()
    otra = {**BUENO, "explicacion": "Una explicación distinta escrita por el agente."}
    r = agente.asistir(d, _sugerida(d), d["explicacion"]["texto"], cliente=ClienteFalso(otra))
    assert r["origen"] == "agente" and r["explicacion"] == AVISO_BAJO


def test_dado_el_asistente_apagado_cuando_pido_el_texto_entonces_el_respaldo_usa_la_explicacion_del_modelo(cliente):
    # CP-39
    d = cliente.get(f"/api/contratos/{PRIMERO}").json()
    r = cliente.post(f"/api/contratos/{PRIMERO}/asistente", json={}).json()
    assert r["origen"] == "respaldo" and r["explicacion"] == d["explicacion"]["texto"]


def test_dado_el_resumen_del_contrato_cuando_el_agente_lo_consulta_entonces_recibe_la_explicacion_del_modelo(cliente):
    # CP-39
    d = cliente.get(f"/api/contratos/{PRIMERO}").json()
    assert agente._datos_herramientas(d)["ver_contrato"]["explicacion_del_modelo"] == d["explicacion"]["texto"]


def test_dado_km_de_las_ultimas_2_semanas_frente_a_su_normal_cuando_calculo_la_caida_entonces_es_su_complemento():
    # CP-40
    assert caida_uso({"km_ultimas_2_semanas_frente_a_su_normal": 0.65}) == 0.35
    assert caida_uso({"km_ultimas_2_semanas_frente_a_su_normal": 1.2}) == 0
    assert caida_uso({"km_ultimas_2_semanas_frente_a_su_normal": float("nan")}) == 0
    assert caida_uso({}) == 0


def test_dado_una_cuota_refinanciada_en_el_historial_cuando_leo_las_razones_entonces_hay_dificultad_y_aplica_refinanciamiento():
    # CP-40
    fila = pd.DataFrame([{"codigo_cliente": "CLI99999", "probabilidad": 0.9, "razon_1": "cuotas_vencidas_sin_pagar",
                          "razon_2": "", "explicacion_1": "Tiene 1 cuota vencida sin pagar", "explicacion_2": "",
                          "cuotas_vencidas_sin_pagar": 1}])
    hist = pd.DataFrame([{"codigo_cliente": "CLI99999", "estado": "refinanciada"}])
    razones = razones_internas(fila, hist).to_dict(orient="records")
    assert any(r["variable"] == "dificultad" for r in razones)
    catalogo = pd.read_json(RAIZ / "config" / "acciones.json").to_dict(orient="records")
    r = evaluar_acciones({"nivel": "alto", "ya_en_atraso": True}, razones, catalogo)
    assert "refinanciamiento" in {a["id"] for a in r["aplican"]}


def test_dado_un_contrato_medio_fuera_del_20_por_ciento_cuando_abro_el_detalle_entonces_muestra_sus_frases(cliente):
    # CP-38 (caso real del 30 nov: puesto 100 de 492, 89 % y cuotas vencidas, recibía el aviso)
    lista = cliente.get("/api/contratos").json()["contratos"]
    medio = next(c for c in lista if c["nivel"] == "medio" and not c["priorizado"])
    e = cliente.get(f"/api/contratos/{medio['codigo_cliente']}").json()["explicacion"]
    assert e["mostrar"] is True and e["frases"] and e["aviso"] is None


FRASES = ["En promedio pagó sus cuotas con 4.8 días de atraso", "El vehículo recorrió 72 % menos km que la semana anterior"]
MSJ = "Buenos días, le saludamos de Millennium. ¿Todo bien con su vehículo?"


def test_dado_una_explicacion_que_recomienda_una_accion_cuando_la_reviso_entonces_se_rechaza():
    # CP-44 (caso real del 30 nov: «Preguntar ahora permite ayudarle…»)
    texto = {"explicacion": "El vehículo trabajó mucho menos. Preguntar ahora permite ayudarle antes del vencimiento.", "mensaje": MSJ}
    final, motivo = agente.revisar(texto, FRASES)
    assert final is None and "acción" in motivo


def test_dado_una_explicacion_que_copia_una_frase_del_modelo_cuando_la_reviso_entonces_se_rechaza():
    # CP-44
    texto = {"explicacion": f"{FRASES[1]}. Eso pone en riesgo las cuotas.", "mensaje": MSJ}
    final, motivo = agente.revisar(texto, FRASES)
    assert final is None and "copia" in motivo


def test_dado_una_explicacion_con_sus_palabras_cuando_la_reviso_entonces_pasa():
    # CP-44
    texto = {"explicacion": "Suele pagar con unos días de retraso y esta semana el vehículo trabajó mucho menos; "
                            "con menos ingreso, las próximas cuotas pueden atrasarse.", "mensaje": MSJ}
    final, _ = agente.revisar(texto, FRASES)
    assert final is not None


def test_dado_un_agente_que_primero_recomienda_cuando_corrige_entonces_se_muestra_la_explicacion_corregida(cliente, monkeypatch):
    # CP-44
    import json
    from types import SimpleNamespace as N
    _con_agente(monkeypatch)
    d = cliente.get(f"/api/contratos/{PRIMERO}").json()

    class RecomiendaUnaVez(ClienteFalso):
        def create(self, **kw):
            self.llamadas += 1
            if self.llamadas == 1:
                mala = {"explicacion": "Debe cuotas. Conviene llamarlo hoy mismo.", "mensaje": BUENO["mensaje"]}
                return N(content=[N(type="text", text=json.dumps(mala, ensure_ascii=False))])
            assert "acción" in kw["messages"][-1]["content"]
            return N(content=[N(type="text", text=json.dumps(BUENO_PAGOS, ensure_ascii=False))])

    r = agente.asistir(d, _sugerida(d), d["explicacion"]["texto"], cliente=RecomiendaUnaVez(BUENO_PAGOS, herramientas=()))
    assert r["origen"] == "agente" and r["explicacion"] == BUENO_PAGOS["explicacion"]


def test_dado_motivos_solo_de_pagos_cuando_la_explicacion_habla_del_vehiculo_entonces_se_rechaza():
    # CP-45 (caso real del 30 nov, puesto 115)
    texto = {"explicacion": "Pagó varias cuotas con más de una semana de retraso y el vehículo trabajó menos de lo normal; "
                            "las próximas cuotas podrían atrasarse.", "mensaje": MSJ}
    final, motivo = agente.revisar(texto, [], ["Pagos", "Pagos"])
    assert final is None and "vehículo" in motivo


def test_dado_un_motivo_de_vehiculo_cuando_la_explicacion_habla_del_vehiculo_entonces_pasa():
    # CP-45
    texto = {"explicacion": "Suele pagar con unos días de retraso y esta semana el vehículo trabajó mucho menos; "
                            "las próximas cuotas pueden atrasarse.", "mensaje": MSJ}
    final, _ = agente.revisar(texto, [], ["Pagos", "Vehículo"])
    assert final is not None


def test_dado_motivos_solo_de_pagos_cuando_la_explicacion_habla_solo_de_pagos_entonces_pasa():
    # CP-45
    texto = {"explicacion": "Ya pagó varias cuotas con más de una semana de retraso, así que las próximas también podrían atrasarse.",
             "mensaje": MSJ}
    final, _ = agente.revisar(texto, [], ["Pagos", "Pagos"])
    assert final is not None
