"""Paso 3. Entrenamiento y evaluacion temporal (solo pagos). Compara linea base logistica vs boosting monotono.
Para cada corte de prueba T se entrena solo con cortes c cuya ventana de etiqueta ya cerro antes de T (c + 14 + 7 <= T)
-> sin solapamiento de ventanas ni fuga de etiqueta."""
import numpy as np, pandas as pd, warnings
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from comun import RAIZ, cargar_cuotas
from features import armar, cortes_con_etiqueta, SENTIDO, UMBRAL, VENTANA
import metricas as M
warnings.filterwarnings("ignore")

PCT = 0.20   # parametro: % de contratos priorizados (la regla puede cambiar en el evento)
d = cargar_cuotas()
cortes = cortes_con_etiqueta("2026-08-30")
D = armar(d, cortes)
X = [c for c in SENTIDO]
print("cortes con etiqueta:", [str(c.date()) for c in cortes])

def modelo(nombre):
    if nombre == "logistica":
        return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.3, max_iter=2000))
    return HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=40,
                                          l2_regularization=1.0, monotonic_cst=[SENTIDO[c] for c in X], random_state=42)

pruebas = [c for c in cortes if c >= pd.Timestamp("2026-09-27")]
filas, preds = [], []
for T in pruebas:
    tr = D[D.corte + pd.Timedelta(days=VENTANA + UMBRAL) <= T]
    te = D[D.corte == T]
    if tr.corte.nunique() < 2: continue
    for nom in ["logistica", "boosting_monotono"]:
        m = modelo(nom).fit(tr[X], tr.y)
        p = m.predict_proba(te[X])[:, 1]
        preds.append(te[["cli", "corte", "y"]].assign(p=p, modelo=nom))
        filas.append(dict(corte=T.date(), modelo=nom, n_entrena=len(tr), tasa=te.y.mean(),
                          recall=M.recall_en_k(te.y, p, PCT), techo=M.techo_recall(te.y, PCT),
                          gini=M.gini(te.y, p), ks=M.ks(te.y, p)))
R = pd.DataFrame(filas)
print("\n== Por corte de prueba ==")
print(R.round(3).to_string(index=False))
P = pd.concat(preds)
print(f"\n== Agregado (todos los cortes de prueba, recall@{PCT:.0%}) con IC95% por contrato ==")
sal = []
for nom, g in P.groupby("modelo"):
    lo, hi = M.bootstrap_ic(g.y, g.p, lambda y, p: M.recall_en_k(y, p, PCT), grupos=g.cli)
    glo, ghi = M.bootstrap_ic(g.y, g.p, M.gini, grupos=g.cli)
    sal.append(dict(modelo=nom, recall=M.recall_en_k(g.y, g.p, PCT), ic_recall=f"[{lo:.3f}, {hi:.3f}]",
                    techo=np.mean([M.techo_recall(h.y, PCT) for _, h in g.groupby("corte")]),
                    gini=M.gini(g.y, g.p), ic_gini=f"[{glo:.3f}, {ghi:.3f}]", ks=M.ks(g.y, g.p)))
print(pd.DataFrame(sal).round(3).to_string(index=False))
for k in (.10, .20, .30):
    print(f"recall@{k:.0%}:", {nom: round(M.recall_en_k(g.y, g.p, k), 3) for nom, g in P.groupby('modelo')})

g = P[P.modelo == "boosting_monotono"]
print("\n== Deciles de riesgo (boosting) ==")
print(M.deciles(g.y, g.p, 5).round(3).to_string())
print("\n== Calibracion (boosting) ==")
print(M.calibracion(g.y, g.p, 5).round(3).to_string())
(RAIZ / "salidas").mkdir(exist_ok=True)
R.to_csv(RAIZ / "salidas/evaluacion_pagos.csv", index=False)
