"""RN-08 · La acción sugerida solo sale del catálogo activo (CP-07, parte por regla).
Catálogo: 6 acciones base de Millennium + propuestas del equipo. Reglas de contacto: lunes a viernes, 7:00 a 20:00, sin feriados."""
import json
from datetime import datetime
from pathlib import Path

from backend.sugerencias import proximo_contacto, sugerir

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO = json.loads((RAIZ / "config/acciones.json").read_text(encoding="utf-8"))
CONTACTO = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))["contacto"]
BASE = {"seguimiento_normal", "mensaje_whatsapp", "llamada_gestor", "plan_pagos", "refinanciamiento", "escalar_supervisor"}


def test_dado_el_catalogo_cuando_lo_leo_entonces_estan_las_6_acciones_base_de_millennium():
    assert BASE <= {a["id"] for a in CATALOGO}


def test_dado_una_accion_propuesta_cuando_la_leo_entonces_dice_que_senal_la_activa_y_por_que():
    for a in CATALOGO:
        if a["origen"] == "propuesta":
            assert a.get("senal") and a.get("por_que")


def test_dado_un_contrato_ya_en_atraso_cuando_sugiero_entonces_propone_llamada():
    assert sugerir({"nivel": "alto", "ya_en_atraso": True}, [], CATALOGO)["id"] == "llamada_gestor"


def test_dado_varias_cuotas_con_atraso_cuando_sugiero_entonces_propone_plan_de_pagos():
    razones = [{"variable": "cuotas_con_7_dias_atraso", "valor": 4}]   # CP-40: nombre nuevo de la variable
    assert sugerir({"nivel": "alto", "ya_en_atraso": False}, razones, CATALOGO)["id"] == "plan_pagos"


def test_dado_atraso_y_dificultad_previa_cuando_sugiero_entonces_propone_refinanciamiento():
    razones = [{"variable": "dificultad", "valor": 2}]
    assert sugerir({"nivel": "alto", "ya_en_atraso": True}, razones, CATALOGO)["id"] == "refinanciamiento"


def test_dado_riesgo_alto_y_14_dias_vencida_cuando_sugiero_entonces_escala():
    c = {"nivel": "alto", "ya_en_atraso": True, "max_dias_vencida": 15}
    assert sugerir(c, [], CATALOGO)["id"] == "escalar_supervisor"


def test_dado_gps_desconectado_cuando_sugiero_entonces_escala_sin_tocar_el_vehiculo():
    assert sugerir({"nivel": "bajo", "gps_desconectado": True}, [], CATALOGO)["id"] == "escalar_supervisor"


def test_dado_riesgo_alto_al_dia_cuando_sugiero_entonces_recuerda_antes_del_vencimiento():
    assert sugerir({"nivel": "alto", "ya_en_atraso": False}, [], CATALOGO)["id"] == "recordatorio_anticipado"


def test_dado_caida_de_uso_del_vehiculo_cuando_sugiero_entonces_consulta_por_el_vehiculo():
    razones = [{"variable": "km_ultimas_2_semanas_frente_a_su_normal", "valor": 0.55}]   # CP-40: 45 % menos km que lo normal
    assert sugerir({"nivel": "medio", "ya_en_atraso": False}, razones, CATALOGO)["id"] == "consulta_uso_vehiculo"


def test_dado_riesgo_bajo_cuando_sugiero_entonces_seguimiento_normal():
    assert sugerir({"nivel": "bajo"}, [], CATALOGO)["id"] == "seguimiento_normal"


def test_dado_que_la_accion_preferida_esta_desactivada_cuando_sugiero_entonces_usa_otra_activa():
    catalogo = [dict(a, activa=a["id"] != "llamada_gestor") for a in CATALOGO]
    accion = sugerir({"nivel": "alto", "ya_en_atraso": True}, [], catalogo)
    assert accion["id"] != "llamada_gestor" and accion["activa"]


def test_dado_un_catalogo_sin_acciones_activas_cuando_sugiero_entonces_no_inventa_ninguna():
    assert sugerir({"nivel": "alto"}, [], [dict(a, activa=False) for a in CATALOGO]) is None


def test_dado_un_sabado_cuando_busco_hora_de_contacto_entonces_pasa_al_lunes_7am():
    assert proximo_contacto(datetime(2026, 11, 7, 10, 0), CONTACTO) == datetime(2026, 11, 9, 7, 0)


def test_dado_un_viernes_9pm_cuando_busco_hora_de_contacto_entonces_pasa_al_lunes_7am():
    assert proximo_contacto(datetime(2026, 11, 6, 21, 0), CONTACTO) == datetime(2026, 11, 9, 7, 0)


def test_dado_un_feriado_cuando_busco_hora_de_contacto_entonces_pasa_al_siguiente_habil():
    assert proximo_contacto(datetime(2026, 12, 8, 9, 0), CONTACTO) == datetime(2026, 12, 10, 7, 0)


def test_dado_un_martes_10am_cuando_busco_hora_de_contacto_entonces_es_ese_mismo_momento():
    assert proximo_contacto(datetime(2026, 11, 3, 10, 0), CONTACTO) == datetime(2026, 11, 3, 10, 0)


def test_dado_un_cambio_de_umbral_en_config_cuando_sugiero_entonces_usa_el_nuevo(tmp_path, monkeypatch):
    """Cambio de regla sin tocar código: el umbral de caída de uso sale de config/reglas.json."""
    reglas = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))
    reglas["umbrales_acciones"]["caida_uso"] = 0.50
    (tmp_path / "reglas.json").write_text(json.dumps(reglas), encoding="utf-8")
    monkeypatch.setenv("CONFIG_DIR", str(tmp_path))
    razones = [{"variable": "km_ultimas_2_semanas_frente_a_su_normal", "valor": 0.55}]   # CP-40: 45 % menos km que lo normal
    assert sugerir({"nivel": "medio", "ya_en_atraso": False}, razones, CATALOGO)["id"] != "consulta_uso_vehiculo"
