"""T-02 · RF-01, RN-02, RN-03, RN-04, RNF-05 · Etiqueta y variables del modelo oficial (REQ-001, HU-001, CA-01).
Prueba las funciones `etiqueta` y `vars_pagos` tal como están en el notebook que se entrega, con cuotas sintéticas (DP-001).
No lee data/ ni el Excel."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
DP = json.loads((RAIZ / "tests" / "datos" / "DP-001-cuotas-modelo.json").read_text(encoding="utf-8"))
NOTEBOOK = RAIZ / "Reto_Millennium_Modelo.ipynb"


def _celda(nb, firma):
    for c in nb["cells"]:
        fuente = "".join(c["source"])
        if c["cell_type"] == "code" and firma in fuente:
            return fuente
    raise AssertionError(f"El notebook no tiene {firma}")


@pytest.fixture(scope="module")
def modelo():
    """Funciones del notebook, con las mismas reglas que lee de config/reglas.json."""
    reglas = json.loads((RAIZ / "config" / "reglas.json").read_text(encoding="utf-8"))
    ns = {"pd": pd, "np": np, "print": lambda *a, **k: None,
          "UMBRAL_DIAS": DP["umbral_dias"], "VENTANA_DIAS": DP["horizonte_dias"],
          "CORTE_DATOS": pd.Timestamp(DP["fecha_corte_datos"]),
          "REFI_CUENTAN": bool(reglas["modelo"]["refinanciadas_cuentan_como_atraso"]),
          "DIAS_REFI_CONOCIDA": DP["dias_hasta_conocer_refinanciada"]}
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    exec(_celda(nb, "def etiqueta(d, c)"), ns)
    exec(_celda(nb, "def vars_pagos(d, c)"), ns)
    return ns


def _cuotas():
    d = pd.DataFrame(DP["cuotas"])
    for col in ("esp", "f1", "fc"):
        d[col] = pd.to_datetime(d[col])
    d["com"] = d.com.fillna("")
    d["refi"] = d.com.eq("Refinanciada")
    d["frac"] = d.com.str.startswith("Fracc")
    return d


def _recortar(d, c):
    """Lo que se sabía al corte: sin pagos posteriores, refinanciación y fraccionamiento solo si ya se conocían."""
    r = d.copy()
    r.loc[r.fc > c, "fc"] = pd.NaT
    r.loc[r.f1 > c, "f1"] = pd.NaT
    r.loc[r.esp + pd.Timedelta(days=DP["dias_hasta_conocer_refinanciada"]) > c, "refi"] = False
    r.loc[r.f1.isna(), "frac"] = False
    return r


def _fila(m, d, corte, cli):
    v = m["vars_pagos"](d, pd.Timestamp(corte))
    return v[v.cli == cli].iloc[0]


def test_dado_el_notebook_cuando_lo_comparo_con_su_generador_entonces_las_funciones_son_las_mismas():
    # CP-01
    generador = (RAIZ / "src" / "generar_notebook.py").read_text(encoding="utf-8")
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    for firma in ("def etiqueta(d, c)", "def vars_pagos(d, c)"):
        funcion = _celda(nb, firma).split(firma)[1].split("\n\n")[0]
        assert funcion in generador, f"El notebook está desactualizado respecto de src/generar_notebook.py ({firma})"


@pytest.mark.parametrize("corte", DP["esperado"]["fuga"]["cortes"])
def test_dado_pagos_posteriores_al_corte_cuando_calculo_las_variables_entonces_no_cambian(modelo, corte):
    # CP-01
    c = pd.Timestamp(corte)
    d = _cuotas()
    con_todo = modelo["vars_pagos"](d, c).set_index("cli")
    al_corte = modelo["vars_pagos"](_recortar(d, c), c).set_index("cli")
    pd.testing.assert_frame_equal(con_todo, al_corte, check_dtype=False)


@pytest.mark.parametrize("e", DP["esperado"]["refinanciada"], ids=lambda e: e["corte"])
def test_dado_una_refinanciada_cuando_paso_el_corte_entonces_es_impaga_solo_hasta_que_se_conoce(modelo, e):
    # CP-04
    f = _fila(modelo, _cuotas(), e["corte"], "CLI99902")
    assert (f.cuotas_vencidas_sin_pagar, f.cuotas_refinanciadas) == (e["cuotas_vencidas_sin_pagar"], e["cuotas_refinanciadas"]), e["comentario"]


@pytest.mark.parametrize("e", DP["esperado"]["fraccionada"], ids=lambda e: e["corte"])
def test_dado_una_fraccionada_cuando_paso_el_corte_entonces_se_conoce_desde_el_primer_pago(modelo, e):
    # CP-04
    assert _fila(modelo, _cuotas(), e["corte"], "CLI99903").cuotas_fraccionadas == e["cuotas_fraccionadas"]


@pytest.mark.parametrize("e", DP["esperado"]["etiqueta"], ids=lambda e: e["cli"])
def test_dado_cuotas_de_la_ventana_cuando_armo_la_etiqueta_entonces_solo_cuenta_lo_que_ya_cumplio_7_dias(modelo, e):
    # CP-05 (cuota aún no vencida) y frontera del umbral de 7 días
    y = modelo["etiqueta"](_cuotas(), pd.Timestamp(e["corte"])).set_index("cli").y
    assert bool(y.get(e["cli"], False)) is e["y"], e["comentario"]


def test_dado_una_cuota_que_vence_despues_del_corte_cuando_calculo_variables_entonces_no_es_cuota_abierta(modelo):
    # CP-05
    e = DP["esperado"]["no_vencida_en_variables"]
    assert _fila(modelo, _cuotas(), e["corte"], e["cli"]).cuotas_vencidas_sin_pagar == e["cuotas_vencidas_sin_pagar"], e["comentario"]
