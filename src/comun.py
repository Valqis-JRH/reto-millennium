"""Rutas, reglas y carga de datos compartidas por los scripts.
El modelo oficial es el notebook Reto_Millennium_Modelo.ipynb; estos scripts quedan como exploración inicial.
Las reglas de negocio se leen de config/reglas.json (un solo lugar para todo el proyecto)."""
import json
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
EXCEL = RAIZ / "data/excel/millennium-cuotas-y-pagos-1nov.xlsx"
CUOTAS_CSV = RAIZ / "data/procesado/cuotas.csv"
REGLAS = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))
CORTE = pd.Timestamp(REGLAS["fecha_corte"])


def leer_excel():
    """Lee la hoja 'Cuotas y pagos'. Los dias de atraso se recalculan (el Excel trae formulas)."""
    d = pd.read_excel(EXCEL, sheet_name="Cuotas y pagos", usecols="A:J")
    d.columns = ["cli", "unid", "n", "esp", "npag", "f1", "fc", "d1", "dat", "com"]
    d = d.drop(columns=["d1", "dat"])
    d["esp"] = pd.to_datetime(d.esp)
    d["f1"] = pd.to_datetime(d.f1, errors="coerce")
    d["fc"] = pd.to_datetime(d.fc, errors="coerce")
    d["refi"] = d.com.eq("Refinanciada")
    return d


def cargar_cuotas():
    d = pd.read_csv(CUOTAS_CSV, parse_dates=["esp", "f1", "fc"])
    d["com"] = d.com.fillna("")
    return d
