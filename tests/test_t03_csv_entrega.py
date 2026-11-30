"""T-03 · RF-02, RNF-04 · Formato del CSV de entrega `salidas/prediccion_1nov.csv` (REQ-001, HU-001, CA-02).
Valida solo la forma del archivo que se entrega; no imprime ningún código de contrato."""
import csv
import json
import math
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
CSV = RAIZ / "salidas" / "prediccion_1nov.csv"
FECHA_CORTE = json.loads((RAIZ / "config" / "reglas.json").read_text(encoding="utf-8"))["fecha_corte"]
CONTRATOS = 492   # contratos activos al corte, según el reto


@pytest.fixture(scope="module")
def filas():
    if not CSV.exists():
        pytest.skip("Aún no se generó salidas/prediccion_1nov.csv (lo crea el notebook)")
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        lector = csv.DictReader(f)
        return lector.fieldnames, list(lector)


def test_dado_el_csv_de_entrega_cuando_leo_su_cabecera_entonces_tiene_exactamente_las_3_columnas_oficiales(filas):
    # CP-02
    assert filas[0] == ["codigo_cliente", "fecha_corte", "probabilidad"]


def test_dado_el_csv_de_entrega_cuando_cuento_filas_entonces_hay_una_por_contrato_sin_repetidos(filas):
    # CP-02
    codigos = [f["codigo_cliente"] for f in filas[1]]
    assert len(codigos) == CONTRATOS
    assert len(set(codigos)) == CONTRATOS, "hay contratos repetidos"
    assert all(c.strip() for c in codigos), "hay códigos vacíos"


def test_dado_el_csv_de_entrega_cuando_reviso_la_fecha_entonces_todas_son_la_fecha_de_corte(filas):
    # CP-02
    assert {f["fecha_corte"] for f in filas[1]} == {FECHA_CORTE}


def test_dado_el_csv_de_entrega_cuando_reviso_las_probabilidades_entonces_son_numeros_entre_0_y_1(filas):
    # CP-02
    probs = [float(f["probabilidad"]) for f in filas[1]]
    assert all(not math.isnan(p) and 0 <= p <= 1 for p in probs)
    assert len(set(probs)) > 1, "todas las probabilidades son iguales: el modelo no está discriminando"
