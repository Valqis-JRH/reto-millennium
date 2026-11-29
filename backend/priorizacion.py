"""Corte del grupo priorizado según la capacidad del equipo (RF-03, RN-07)."""
import math

import pandas as pd


def n_priorizados(total: int, pct: float) -> int:
    if not 0 < pct <= 1:
        raise ValueError("pct_priorizado debe estar entre 0 y 1")
    return math.ceil(total * pct)


def priorizar(contratos: pd.DataFrame, pct: float) -> pd.DataFrame:
    """Marca como priorizados los contratos con ranking dentro del pct de mayor riesgo."""
    df = contratos.sort_values("ranking").reset_index(drop=True).copy()
    df["priorizado"] = df.index < n_priorizados(len(df), pct)
    return df
