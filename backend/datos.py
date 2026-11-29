"""Carga de las salidas del modelo según el contrato de datos (docs/04-plan.md, sección 4)."""
import math
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import carpeta_datos

ARCHIVOS = {
    "contratos": "contratos_1nov.csv",
    "razones": "razones_1nov.csv",
    "historial": "historial_cuotas_1nov.csv",
    "uso": "uso_vehiculo_1nov.csv",
}


@dataclass
class Datos:
    carpeta: Path
    contratos: pd.DataFrame
    razones: pd.DataFrame
    historial: pd.DataFrame
    uso: pd.DataFrame

    @property
    def origen(self) -> str:
        return "sintetico" if self.carpeta.name == "data_sintetica" else "modelo"


def cargar() -> Datos:
    carpeta = carpeta_datos()
    tablas = {}
    for clave, archivo in ARCHIVOS.items():
        ruta = carpeta / archivo
        tablas[clave] = pd.read_csv(ruta) if ruta.exists() else pd.DataFrame()
    c = tablas["contratos"].sort_values("ranking").reset_index(drop=True)
    return Datos(carpeta=carpeta, contratos=c, razones=tablas["razones"],
                 historial=tablas["historial"], uso=tablas["uso"])


def limpio(valor):
    """Convierte NaN y tipos de numpy a valores JSON."""
    if valor is None:
        return None
    if isinstance(valor, float) and math.isnan(valor):
        return None
    if hasattr(valor, "item"):
        valor = valor.item()
        if isinstance(valor, float) and math.isnan(valor):
            return None
    return valor


def filas(df: pd.DataFrame, columnas=None) -> list[dict]:
    if df.empty:
        return []
    df = df[columnas] if columnas else df
    return [{k: limpio(v) for k, v in fila.items()} for fila in df.to_dict(orient="records")]
