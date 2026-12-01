"""Carga de las salidas del modelo según el contrato de datos (docs/04-plan.md, sección 4)."""
import math
from dataclasses import dataclass
from pathlib import Path

import json

import pandas as pd

from .config import RAIZ, carpeta_datos

# Variables del modelo final (notebook, 30 nov). Sus valores llegan en razones_1nov.csv.
VARIABLES_MODELO = ["cuotas_vencidas_sin_pagar", "atraso_promedio", "cuotas_con_7_dias_atraso",
                    "porcentaje_manejo_nocturno_ultima_semana", "km_frente_a_semana_anterior",
                    "km_ultimas_2_semanas_frente_a_su_normal"]
ESTADOS_DIFICULTAD = ("refinanciada", "fraccionada_en_curso")
# Variables del modelo por cuota (sección 12 del notebook, regla del 30 nov). Llegan en razones_cuota_1nov.csv (REQ-012).
VARIABLES_CUOTA = ["atraso_promedio", "dias_vencida_cuota_mas_antigua", "cuotas_con_7_dias_atraso",
                   "km_semana_siguiente_frente_a_su_normal", "porcentaje_manejo_nocturno_semana_siguiente"]
RAZON_YA_PAGADA = "cuota_ya_pagada_al_corte"


def fuentes() -> dict:
    """Pagos o Vehículo para cada variable, desde config/explicaciones_variables.json."""
    ruta = RAIZ / "config" / "explicaciones_variables.json"
    e = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    return {k: v.get("fuente", "Pagos") for k, v in e.items() if not k.startswith("_")}


def razones_internas(razones: pd.DataFrame, historial: pd.DataFrame) -> pd.DataFrame:
    """Pasa razones_1nov.csv (una fila por contrato, como lo escribe el notebook) a una fila por señal.
    Las razones 1 y 2 llevan la frase del modelo tal cual (texto); el resto de variables va como contexto
    (sin texto) para las reglas de acciones. «dificultad» sale del historial (cuotas refinanciadas o fraccionadas)."""
    if razones.empty or "explicacion_1" not in razones.columns:
        return razones
    fuente = fuentes()
    dificultad = set(historial[historial.estado.isin(ESTADOS_DIFICULTAD)].codigo_cliente) if not historial.empty else set()
    filas = []
    for r in razones.to_dict(orient="records"):
        cli, usadas = r["codigo_cliente"], set()
        for k in (1, 2):
            var, texto = r.get(f"razon_{k}"), r.get(f"explicacion_{k}")
            if isinstance(var, str) and var and isinstance(texto, str) and texto.strip():
                filas.append(dict(codigo_cliente=cli, orden=k, fuente=fuente.get(var, "Pagos"), sentido="sube",
                                  variable=var, valor=r.get(var), texto=texto.strip()))
                usadas.add(var)
        for i, var in enumerate(v for v in VARIABLES_MODELO if v not in usadas and v in r):
            filas.append(dict(codigo_cliente=cli, orden=10 + i, fuente=fuente.get(var, "Pagos"), sentido="contexto",
                              variable=var, valor=r.get(var), texto=None))
        if cli in dificultad:
            filas.append(dict(codigo_cliente=cli, orden=20, fuente="Pagos", sentido="contexto",
                              variable="dificultad", valor=1, texto=None))
    return pd.DataFrame(filas)

def razones_cuota(fila: dict, fuente: dict | None = None) -> list[dict]:
    """Una fila de razones_cuota_1nov.csv a señales, con el mismo formato que razones_internas: las razones 1 y 2
    llevan la frase del modelo tal cual; el resto de variables va como contexto para las reglas de acciones."""
    fuente = fuente if fuente is not None else fuentes()
    salida, usadas = [], set()
    for k in (1, 2):
        var, texto = fila.get(f"razon_{k}"), fila.get(f"explicacion_{k}")
        if isinstance(var, str) and var and isinstance(texto, str) and texto.strip():
            salida.append(dict(orden=k, fuente=fuente.get(var, "Pagos"), sentido="sube", variable=var,
                               valor=limpio(fila.get(var)), texto=texto.strip()))
            usadas.add(var)
    for i, var in enumerate(v for v in VARIABLES_CUOTA if v not in usadas and v in fila):
        salida.append(dict(orden=10 + i, fuente=fuente.get(var, "Pagos"), sentido="contexto", variable=var,
                           valor=limpio(fila.get(var)), texto=None))
    return salida


ARCHIVOS = {
    "cuotas": "razones_cuota_1nov.csv",   # entregable 2 con sus frases (REQ-012); trae también predicciones_cuota.csv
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
    cuotas: pd.DataFrame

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
    return Datos(carpeta=carpeta, contratos=c, razones=razones_internas(tablas["razones"], tablas["historial"]),
                 historial=tablas["historial"], uso=tablas["uso"], cuotas=tablas["cuotas"])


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
