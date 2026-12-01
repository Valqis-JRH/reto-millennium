"""Predicción por cuota en la app (REQ-012, RF-16, RN-11, HU-010).

Lee el entregable 2 (razones_cuota_1nov.csv: una fila por cuota de los contratos al día) y lo prepara para la vista
«Cuotas por vencer» y el detalle de cuota. No cambia probabilidades ni frases: vienen del notebook (sección 12).
"""
import pandas as pd

from .datos import RAZON_YA_PAGADA, VARIABLES_CUOTA

SIN_SENALES_CUOTA = "Sin señales fuertes de atraso"
YA_PAGADA = "Esta cuota ya estaba pagada al 1 de noviembre"


def n_priorizadas(total: int, pct: float) -> int:
    """Corte del grupo a atender primero con redondeo, igual que el Recall@20 % del notebook (702 × 0,2 = 140)."""
    return max(1, int(round(total * pct))) if total else 0


def tabla(cuotas: pd.DataFrame, pct: float, niveles: dict) -> pd.DataFrame:
    """Ordena de mayor a menor probabilidad (empate: vence antes primero) y agrega puesto, priorizada y nivel.
    El nivel sigue «niveles» de las reglas (alto hasta el 20 %, medio hasta el 50 %); «priorizado», la capacidad elegida."""
    if cuotas.empty:
        return cuotas
    df = cuotas.assign(_orden=-cuotas.probabilidad).sort_values(
        ["_orden", "fecha_esperada", "codigo_cliente", "n_cuota"], kind="stable").drop(columns="_orden").reset_index(drop=True)
    total = len(df)
    n_alto, n_medio = n_priorizadas(total, niveles.get("alto", 0.2)), n_priorizadas(total, niveles.get("medio", 0.5))
    df["puesto"] = df.index + 1
    df["priorizado"] = df.index < n_priorizadas(total, pct)
    df["nivel"] = ["alto" if i < n_alto else "medio" if i < n_medio else "bajo" for i in df.index]
    df["ya_pagada"] = df["razon_1"].eq(RAZON_YA_PAGADA) if "razon_1" in df else False
    return df


def mostrar(fila: dict) -> bool:
    """Los motivos se muestran salvo en riesgo bajo o en una cuota que ya estaba pagada (REQ-012)."""
    return fila["nivel"] != "bajo" and not fila.get("ya_pagada")


def aviso(fila: dict) -> str:
    return f"{YA_PAGADA}." if fila.get("ya_pagada") else f"{SIN_SENALES_CUOTA}."


def motivo(fila: dict, fuente: dict) -> tuple[str, str | None]:
    """Motivo principal para la lista: la frase 1 del modelo tal cual, o el aviso."""
    if fila.get("ya_pagada"):
        return YA_PAGADA, None
    if not mostrar(fila) or not isinstance(fila.get("explicacion_1"), str):
        return SIN_SENALES_CUOTA, None
    return fila["explicacion_1"].strip(), fuente.get(fila.get("razon_1"), "Pagos")


def contrato(fila: dict, semanas_sin_senal: int, del_contrato: list[int]) -> dict:
    """La cuota vista como un contrato al día, con la forma que usan las reglas de acciones y el asistente."""
    return {
        "codigo_cliente": fila["codigo_cliente"], "probabilidad": fila["probabilidad"], "ranking": fila["puesto"],
        "nivel": fila["nivel"], "priorizado": bool(fila["priorizado"]), "ya_en_atraso": False, "max_dias_vencida": 0,
        "semanas_sin_senal": int(semanas_sin_senal or 0), "cuota_vencida": None,
        "cuotas_por_vencer": del_contrato, "proxima_cuota": {"n_cuota": fila["n_cuota"], "fecha_esperada": fila["fecha_esperada"]},
        **{v: fila.get(v) for v in VARIABLES_CUOTA},
    }
