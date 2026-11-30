"""Paso 2. Etiqueta + linea base con SOLO pagos. Mide recall@k (por defecto 20 %).
Etiqueta de un contrato en un corte c: alguna cuota que vence en (c, c+14 dias] llega a >=7 dias de
atraso (completada con >=7, o impaga y ya vencida hace >=7 dias al 1 nov). Las refinanciadas no cuentan.
Solo se usa informacion conocida hasta el corte c."""
import argparse
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from comun import CORTE, REGLAS, cargar_cuotas

UMBRAL, VENTANA = REGLAS["umbral_dias_atraso"], REGLAS["horizonte_dias"]  # config/reglas.json


def etiqueta(d, c, umbral=UMBRAL, ventana=VENTANA):
    w = d[(d.esp > c) & (d.esp <= c + pd.Timedelta(days=ventana))]
    atraso = (w.fc - w.esp).dt.days
    y = (atraso >= umbral) | (w.fc.isna() & (w.esp + pd.Timedelta(days=umbral) <= CORTE) & ~w.refi)
    return y.groupby(w.cli).any().rename("y").reset_index()


def señales_pagos(d, c):
    filas = []
    for cli, g in d.groupby("cli"):
        p = g[g.esp <= c]
        comp = p[p.fc.notna() & (p.fc <= c)]
        late = (comp.fc - comp.esp).dt.days
        abiertas = p[~p.index.isin(comp.index) & ~p.refi]
        od = (c - abiertas.esp).dt.days
        u3 = late.iloc[-3:]
        filas.append(dict(
            cli=cli, n_comp=len(comp),
            late_mean=late.mean() if len(late) else 0, late_max=late.max() if len(late) else 0,
            n_late7=(late >= 7).sum(), n_late3=(late >= 3).sum(), last3=u3.mean() if len(u3) else 0,
            n_open=len(abiertas), max_od=od.max() if len(od) else 0, n_refi=p.refi.sum(),
            n_frac=p.com.str.startswith("Fracc").sum()))
    return pd.DataFrame(filas)


def recall_en_k(y, score, k):
    n = int(np.ceil(len(y) * k))
    top = np.argsort(-score)[:n]
    return y[top].sum() / max(y.sum(), 1)


def armar(d, cortes):
    out = []
    for c in cortes:
        f = señales_pagos(d, c).merge(etiqueta(d, c), on="cli", how="left")
        f["y"] = f.y.fillna(False).astype(int); f["corte"] = c
        out.append(f)
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=float, default=REGLAS["pct_priorizado"], help="fraccion priorizada (config/reglas.json)")
    a = ap.parse_args()
    d = cargar_cuotas()
    # ultimo corte con etiqueta observable completa: 11 oct (vencimientos hasta 25 oct + 7 dias <= 1 nov)
    cortes = pd.date_range("2026-09-13", "2026-10-11", freq="7D")
    D = armar(d, cortes)
    F = [c for c in D.columns if c not in ("cli", "y", "corte")]
    tr, te = D[D.corte <= "2026-09-27"], D[D.corte > "2026-09-27"].reset_index(drop=True)
    sc = StandardScaler().fit(tr[F])
    m = LogisticRegression(C=0.3, max_iter=500).fit(sc.transform(tr[F]), tr.y)
    s = m.predict_proba(sc.transform(te[F]))[:, 1]
    print(D.groupby("corte").y.agg(tasa="mean", n="size").to_string())
    techo = min(1.0, a.k / te.y.mean())
    print(f"\nrecall@{a.k:.0%} (solo pagos, evaluado en cortes 4 y 11 oct): {recall_en_k(te.y.values, s, a.k):.3f}"
          f"  | azar {a.k:.2f} | techo {techo:.2f}")
    print({f: round(float(c), 2) for f, c in zip(F, m.coef_[0])})
