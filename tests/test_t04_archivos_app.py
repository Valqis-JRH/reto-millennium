"""T-04 · RF-14, RN-03, RN-05, RN-06 · Archivos de la app desde las salidas reales (REQ-008, HU-008, CA-28).
Prueba src/generar_archivos_app.py con datos sintéticos (DP-036). No lee data/."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))
import generar_archivos_app as G  # noqa: E402

DP = json.loads((RAIZ / "tests" / "datos" / "DP-036-archivos-app.json").read_text(encoding="utf-8"))
E = DP["esperado"]


@pytest.fixture(scope="module")
def archivos():
    reglas = {"fecha_corte": DP["fecha_corte"], "horizonte_dias": DP["horizonte_dias"], "niveles": DP["niveles"],
              "modelo": {"dias_hasta_conocer_refinanciada": DP["dias_hasta_conocer_refinanciada"]}}
    return G.generar(pd.DataFrame(DP["prediccion"]), pd.DataFrame(DP["razones"]), pd.DataFrame(DP["cuotas"]),
                     pd.DataFrame(DP["gps_diario"]), reglas, G.leer_fuentes())


def test_dado_las_salidas_cuando_genero_entonces_las_columnas_son_las_mismas_que_los_datos_de_demostracion(archivos):
    # CP-36
    c, h, u = archivos
    for df, nombre in ((c, "contratos_1nov.csv"), (h, "historial_cuotas_1nov.csv"), (u, "uso_vehiculo_1nov.csv")):
        assert list(df.columns) == list(pd.read_csv(RAIZ / "data_sintetica" / nombre, nrows=1).columns), nombre


@pytest.mark.parametrize("cli", E["contratos"])
def test_dado_un_contrato_cuando_genero_entonces_ranking_nivel_atraso_y_senal_son_correctos(archivos, cli):
    # CP-36 y CP-42 (CLI99704: solo cuotas pagadas en parte, cuenta como «ya debe»)
    fila = archivos[0].set_index("codigo_cliente").loc[cli]
    for campo, valor in E["contratos"][cli].items():
        assert fila[campo] == valor, f"{cli} {campo}"


def test_dado_las_razones_cuando_genero_entonces_el_motivo_principal_es_la_frase_del_modelo_tal_cual(archivos):
    # CP-36
    c = archivos[0].set_index("codigo_cliente")
    for r in DP["razones"]:
        assert c.loc[r["codigo_cliente"], "senal_principal"] == r["explicacion_1"]


@pytest.mark.parametrize("cli", E["estados"])
def test_dado_cuotas_al_corte_cuando_genero_el_historial_entonces_cada_estado_es_correcto(archivos, cli):
    # CP-36 (refinanciada conocida a los 7 días, fraccionada desde el primer pago, adelantada)
    h = archivos[1]
    h = h[h.codigo_cliente == cli].set_index("n_cuota")
    for n, (estado, dias) in E["estados"][cli].items():
        assert h.loc[int(n), "estado"] == estado, f"{cli} cuota {n}"
        assert (pd.isna(h.loc[int(n), "dias_atraso"]) if dias is None else h.loc[int(n), "dias_atraso"] == dias)


def test_dado_una_cuota_despues_del_horizonte_cuando_genero_entonces_no_entra(archivos):
    # CP-36
    x = E["cuota_fuera_del_horizonte"]
    h = archivos[1]
    assert h[(h.codigo_cliente == x["cli"]) & (h.n_cuota == x["n"])].empty


@pytest.mark.parametrize("cli", E["uso"])
def test_dado_el_gps_diario_cuando_armo_las_semanas_entonces_solo_cuenta_dias_con_buena_senal(archivos, cli):
    # CP-36 (4 días buenos = con señal; 3 = sin señal; días con mala cobertura no suman)
    u = archivos[2]
    u = u[u.codigo_cliente == cli].set_index("semana_inicio")
    for semana, esperado in E["uso"][cli].items():
        for campo, valor in esperado.items():
            assert u.loc[semana, campo] == valor, f"{cli} {semana} {campo}"
        if esperado["sin_senal"]:
            assert pd.isna(u.loc[semana, "km"]), "sin señal no es cero km"


def test_dado_cualquier_archivo_generado_cuando_lo_reviso_entonces_no_hay_ubicaciones(archivos):
    # CP-36 (RN-06)
    prohibidas = {"lat", "lng", "latitud", "longitud", "direccion", "posicion"}
    for df in archivos:
        assert not prohibidas & {c.lower() for c in df.columns}
