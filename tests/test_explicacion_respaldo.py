"""T-24 · RF-06, RF-14, RN-08 · Explicación del caso con las frases del modelo (REQ-008, CA-29, CA-30) (CP-34).
Antes del 30 nov esta explicación se armaba con reglas; ahora usa explicacion_1 y explicacion_2 tal cual."""
from backend.explicacion import AVISO_BAJO, SIN_SENALES, explicar, frases

R1 = {"orden": 1, "fuente": "Pagos", "sentido": "sube", "variable": "cuotas_vencidas_sin_pagar", "valor": 2,
      "texto": "Tiene 2 cuotas vencidas sin pagar"}
R2 = {"orden": 2, "fuente": "Vehículo", "sentido": "sube", "variable": "km_frente_a_semana_anterior", "valor": 0.8,
      "texto": "El vehículo recorrió 20 % menos km que la semana anterior"}
CONTEXTO = {"orden": 10, "fuente": "Pagos", "sentido": "contexto", "variable": "atraso_promedio", "valor": 3.0, "texto": None}


def test_dado_un_priorizado_con_dos_razones_cuando_explico_entonces_une_las_frases_sin_cambiarlas():
    # CP-34
    texto = explicar({"priorizado": True, "nivel": "alto"}, [R2, CONTEXTO, R1])
    assert texto == "Tiene 2 cuotas vencidas sin pagar. El vehículo recorrió 20 % menos km que la semana anterior."


def test_dado_una_sola_razon_cuando_explico_entonces_solo_aparece_esa_frase():
    # CP-34
    assert explicar({"nivel": "alto"}, [R1]) == "Tiene 2 cuotas vencidas sin pagar."
    assert frases([R1, CONTEXTO]) == [{"texto": R1["texto"], "fuente": "Pagos"}]


def test_dado_variables_de_contexto_cuando_armo_las_frases_entonces_no_se_muestran():
    # CP-34
    assert [f["texto"] for f in frases([CONTEXTO, R2])] == [R2["texto"]]


def test_dado_un_contrato_no_priorizado_de_riesgo_bajo_cuando_explico_entonces_muestra_el_aviso():
    # CP-34
    assert explicar({"priorizado": False, "nivel": "bajo"}, [R1, R2]) == AVISO_BAJO


def test_dado_un_no_priorizado_de_nivel_medio_cuando_explico_entonces_muestra_sus_frases():
    # CP-34 (corrección del 30 nov: el contrato del puesto 100 con 89 % recibía el aviso)
    assert explicar({"priorizado": False, "nivel": "medio"}, [R1]) == "Tiene 2 cuotas vencidas sin pagar."


def test_dado_riesgo_bajo_con_una_cuota_vencida_cuando_explico_entonces_muestra_sus_frases():
    # CP-34
    assert explicar({"priorizado": False, "nivel": "bajo", "ya_en_atraso": True}, [R1]) == "Tiene 2 cuotas vencidas sin pagar."


def test_dado_un_priorizado_sin_razones_cuando_explico_entonces_lo_dice_sin_inventar():
    # CP-34
    assert explicar({"nivel": "medio"}, []) == SIN_SENALES
