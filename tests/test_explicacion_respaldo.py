"""T-13 · RF-06, RN-08 · Explicación de respaldo (sin IA): une las señales en una historia corta y nunca inventa datos (CP-34)."""
from backend.explicacion import explicar
from backend.main import detalle_contrato


def texto(cliente, codigo):
    return cliente.get(f"/api/contratos/{codigo}").json()["explicacion"]["texto"]


def test_dado_cuota_vencida_y_caida_de_uso_cuando_explico_entonces_une_pagos_y_vehiculo_y_dice_que_significa(cliente):
    # CP-34
    t = texto(cliente, "CLI99017")
    assert "vencidas sin pagar" in t and "vehículo trabaja" in t and "menos ingreso para las cuotas" in t


def test_dado_una_cuota_fraccionada_cuando_explico_entonces_no_la_llama_impaga(cliente):
    # CP-34
    t = texto(cliente, "CLI99024")
    assert "plan de pagos con saldo pendiente" in t and "vencida sin pagar" not in t


def test_dado_semanas_sin_senal_cuando_explico_entonces_aclara_que_no_significa_parado(cliente):
    # CP-34
    assert "no indica que el vehículo estuvo parado" in texto(cliente, "CLI99026")


def test_dado_un_contrato_puntual_cuando_explico_entonces_dice_que_no_hay_senales_de_riesgo(cliente):
    # CP-34
    assert texto(cliente, "CLI99001").startswith("El contrato no muestra señales de riesgo")


def test_dado_cualquier_contrato_cuando_explico_entonces_son_pocas_frases_y_sin_separadores(cliente):
    # CP-34
    for c in cliente.get("/api/contratos").json()["contratos"]:
        t = texto(cliente, c["codigo_cliente"])
        assert t and "·" not in t and t.count(".") <= 5 and len(t) < 420


def test_dado_razones_que_las_reglas_no_conocen_cuando_explico_entonces_usa_su_texto_tal_cual():
    # CP-34
    razones = [{"variable": "nueva_senal", "sentido": "sube", "texto": "Señal nueva del modelo", "valor": 1}]
    assert explicar({"nivel": "alto"}, razones) == "Señal nueva del modelo."
