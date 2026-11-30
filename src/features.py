"""Etiqueta y señales de pago por contrato y fecha de corte.
Regla de oro: para un corte c solo se usa informacion conocida hasta c (pagos con fecha <= c)."""
import numpy as np
import pandas as pd
from comun import CORTE, REGLAS

UMBRAL, VENTANA = REGLAS["umbral_dias_atraso"], REGLAS["horizonte_dias"]   # config/reglas.json
REFI_CUENTAN = REGLAS.get("modelo", {}).get("refinanciadas_cuentan_como_atraso", True)

# Sentido economico esperado de cada señal (+1 sube el riesgo, -1 lo baja, 0 libre). Se usa como restriccion monotona.
SENTIDO = {
    "n_comp": 0, "late_mean": 1, "late_max": 1, "n_late7": 1, "n_late3": 1, "last3": 1, "pct_puntual": -1,
    "n_open": 1, "max_od": 1, "n_refi": 0, "n_frac": 0, "n_part": 1, "dias_sin_pagar": 1,
    "n_adelantadas_ventana": -1, "n_parciales_ventana": 0, "n_cuotas_ventana": 1,
}


def etiqueta(d, c, umbral=UMBRAL, ventana=VENTANA):
    """1 si alguna cuota que vence en (c, c+ventana] llega a >= umbral dias de atraso.
    Cuenta como atraso observado: cuota completada con >= umbral, o impaga y vencida hace >= umbral dias al 1 nov.
    Las refinanciadas cuentan igual que las demás salvo que config/reglas.json diga lo contrario (Millennium, 29 nov)."""
    w = d[(d.esp > c) & (d.esp <= c + pd.Timedelta(days=ventana))]
    atraso = (w.fc - w.esp).dt.days
    y = (atraso >= umbral) | (w.fc.isna() & (w.esp + pd.Timedelta(days=umbral) <= CORTE) & (REFI_CUENTAN | ~w.refi))
    return y.groupby(w.cli).any().rename("y").reset_index()


def observable(c, umbral=UMBRAL, ventana=VENTANA):
    """El corte tiene etiqueta completa si toda cuota de la ventana ya pudo acumular `umbral` dias antes del 1 nov."""
    return c + pd.Timedelta(days=ventana + umbral) <= CORTE + pd.Timedelta(days=0)


def señales(d, c, ventana=VENTANA):
    filas = []
    fin = c + pd.Timedelta(days=ventana)
    for cli, g in d.groupby("cli"):
        p = g[g.esp <= c]
        comp = p[p.fc.notna() & (p.fc <= c)]
        late = (comp.fc - comp.esp).dt.days
        abiertas = p[~p.index.isin(comp.index) & ~p.refi]
        od = (c - abiertas.esp).dt.days
        u3 = late.iloc[-3:]
        w = g[(g.esp > c) & (g.esp <= fin)]
        filas.append(dict(
            cli=cli,
            n_comp=len(comp),
            late_mean=late.mean() if len(late) else 0.0,
            late_max=late.max() if len(late) else 0.0,
            n_late7=int((late >= 7).sum()), n_late3=int((late >= 3).sum()),
            last3=u3.mean() if len(u3) else 0.0,
            pct_puntual=(late <= 0).mean() if len(late) else np.nan,
            n_open=len(abiertas), max_od=od.max() if len(od) else 0,
            n_refi=int(p.refi.sum()),
            n_frac=int(p.com.str.startswith("Fracc").sum()),
            n_part=int(((p.f1 <= c) & (p.fc.isna() | (p.fc > c))).sum()),
            dias_sin_pagar=(c - comp.fc.max()).days if len(comp) else np.nan,
            n_adelantadas_ventana=int((w.fc <= c).sum()),            # cuotas futuras ya cubiertas al corte
            n_parciales_ventana=int(((w.f1 <= c) & (w.fc.isna() | (w.fc > c))).sum()),
            n_cuotas_ventana=len(w),
        ))
    return pd.DataFrame(filas)


def armar(d, cortes, con_etiqueta=True):
    """Una fila por contrato y corte."""
    out = []
    for c in cortes:
        f = señales(d, c)
        if con_etiqueta:
            f = f.merge(etiqueta(d, c), on="cli", how="left")
            f["y"] = f.y.fillna(False).astype(int)
        f["corte"] = c
        out.append(f)
    return pd.concat(out, ignore_index=True)


def cortes_con_etiqueta(desde="2026-09-06"):
    """Domingos desde `desde` cuya etiqueta ya es observable (ultimo: 11 oct)."""
    cs = pd.date_range(desde, CORTE, freq="7D")
    return [c for c in cs if observable(c)]
