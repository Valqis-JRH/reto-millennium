"""Paso 2. EDA de pagos: calidad, distribucion del atraso y de la etiqueta. Guarda tablas y graficos en salidas/eda/."""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from comun import RAIZ, CORTE, cargar_cuotas
from features import armar, cortes_con_etiqueta

SAL = RAIZ / "salidas/eda"; SAL.mkdir(parents=True, exist_ok=True)
d = cargar_cuotas()
d["atraso"] = (d.fc - d.esp).dt.days
hist = d[d.esp <= CORTE]
print("== Calidad ==")
print(f"contratos {d.cli.nunique()} | filas {len(d)} | duplicados (contrato, cuota) {d.duplicated(['cli','n']).sum()}")
print(f"cuotas por contrato: min {d.groupby('cli').size().min()}, max {d.groupby('cli').size().max()}")
print("comentarios:\n", d.com.replace('', '(sin comentario)').value_counts().to_string())
print("cuotas de historia sin completar al 1 nov:", int(hist.fc.isna().sum()), f"({hist.fc.isna().mean():.1%})")
print("cuotas a predecir (2-15 nov) con pago adelantado:", int(((d.esp > CORTE) & d.f1.notna()).sum()), "de", int((d.esp > CORTE).sum()))

print("\n== Atraso de las cuotas completadas (dias) ==")
a = hist.atraso.dropna()
print(a.describe().round(2).to_string())
print(f">=7 dias: {(a >= 7).mean():.1%} | >=15: {(a >= 15).mean():.1%} | negativos (adelanto): {(a < 0).mean():.1%}")
tabla_atraso = pd.cut(a, [-np.inf, -1, 0, 3, 6, 14, np.inf], labels=["adelantada", "mismo dia", "1-3", "4-6", "7-14", "15+"]).value_counts(normalize=True).sort_index()
tabla_atraso.to_csv(SAL / "distribucion_atraso.csv")

print("\n== Semana de vencimiento: % de cuotas con >=7 dias de atraso (o impagas vencidas >=7 dias) ==")
sem = hist.assign(sem=hist.esp.dt.isocalendar().week, mal=lambda x: (x.atraso >= 7) | (x.fc.isna() & (x.esp + pd.Timedelta(days=7) <= CORTE) & ~x.refi))
sem = sem[sem.esp + pd.Timedelta(days=7) <= CORTE].groupby("sem").mal.agg(["mean", "size"])
print(sem.round(3).to_string())

print("\n== Etiqueta por corte (contratos positivos) ==")
cortes = cortes_con_etiqueta()
D = armar(d, cortes)
tasa = D.groupby("corte").y.agg(["mean", "sum", "size"])
print(tasa.round(3).to_string()); tasa.to_csv(SAL / "tasa_por_corte.csv")

print("\n== Concentracion: ¿los atrasos se repiten en los mismos contratos? ==")
por_c = D.groupby("cli").y.mean()
print(f"contratos que nunca son positivos: {(por_c == 0).mean():.1%} | siempre positivos: {(por_c == 1).mean():.1%} | mixtos: {((por_c > 0) & (por_c < 1)).mean():.1%}")
fut = D.sort_values(["cli", "corte"]); fut["y_sig"] = fut.groupby("cli").y.shift(-1)
x = fut.dropna(subset=["y_sig"])
print("P(positivo en el corte siguiente | positivo ahora) =", round(x[x.y == 1].y_sig.mean(), 3), "| P(positivo | no positivo ahora) =", round(x[x.y == 0].y_sig.mean(), 3))

print("\n== Señales vs etiqueta (tasa positiva por tramo, ultimo corte con etiqueta) ==")
U = D[D.corte == D.corte.max()]
for col, bins in [("n_open", [-1, 0, 1, 2, 99]), ("n_late7", [-1, 0, 1, 2, 99]), ("n_adelantadas_ventana", [-1, 0, 1, 99]), ("max_od", [-1, 0, 6, 13, 999])]:
    print(col, U.groupby(pd.cut(U[col], bins), observed=True).y.agg(["mean", "size"]).round(3).to_dict("index"))

fig, ax = plt.subplots(1, 3, figsize=(14, 3.6))
tabla_atraso.plot.bar(ax=ax[0], color="#CE0058"); ax[0].set_title("Atraso de las cuotas completadas"); ax[0].set_xlabel("")
sem["mean"].plot(marker="o", ax=ax[1], color="#CE0058"); ax[1].set_title("% de cuotas con >=7 dias por semana ISO")
tasa["mean"].plot(marker="o", ax=ax[2], color="#CE0058"); ax[2].set_title("Contratos positivos por corte"); ax[2].set_ylim(0, .5)
plt.tight_layout(); fig.savefig(SAL / "eda_pagos.png", dpi=150); print("\nGuardado en", SAL)
