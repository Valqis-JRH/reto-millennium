"""Metricas de evaluacion (metodologia del proyecto Data Lab, adaptada al reto de cobranzas).
Todas reciben y (0/1) y un puntaje p (mayor = mas riesgo)."""
import numpy as np
import pandas as pd
from scipy.stats import beta, norm
from sklearn.metrics import roc_auc_score, roc_curve


def gini(y, p):
    return 2 * roc_auc_score(y, p) - 1


def ks(y, p):
    fpr, tpr, _ = roc_curve(y, p)
    return float(np.max(tpr - fpr))


def recall_en_k(y, p, k=0.20):
    """Metrica del reto: de los malos reales, que fraccion cae en el k% con mayor puntaje."""
    y, p = np.asarray(y), np.asarray(p)
    n = int(np.ceil(len(y) * k))
    top = np.argsort(-p, kind="mergesort")[:n]
    return float(y[top].sum() / max(y.sum(), 1))


def precision_en_k(y, p, k=0.20):
    y, p = np.asarray(y), np.asarray(p)
    n = int(np.ceil(len(y) * k))
    top = np.argsort(-p, kind="mergesort")[:n]
    return float(y[top].mean())


def techo_recall(y, k=0.20):
    """Maximo recall posible si se prioriza el k%: se alcanza solo con un modelo perfecto."""
    y = np.asarray(y)
    return float(min(1.0, int(np.ceil(len(y) * k)) / max(y.sum(), 1)))


def psi(ref, act, bins=10):
    """PSI entre dos muestras (bordes por deciles de la referencia; vacios como grupo propio)."""
    ref, act = pd.Series(ref), pd.Series(act)
    r, a = ref.dropna(), act.dropna()
    if r.nunique() <= 1:
        return 0.0
    b = np.unique(np.quantile(r, np.linspace(0, 1, bins + 1)))
    b[0], b[-1] = -np.inf, np.inf
    dr = pd.cut(ref, b).astype(object).where(ref.notna(), "Vacio").astype(str).value_counts(normalize=True)
    da = pd.cut(act, b).astype(object).where(act.notna(), "Vacio").astype(str).value_counts(normalize=True)
    idx = dr.index.union(da.index)
    dr, da = dr.reindex(idx).fillna(0) + 1e-4, da.reindex(idx).fillna(0) + 1e-4
    return float(((da - dr) * np.log(da / dr)).sum())


def iv(grupo, y):
    t = pd.crosstab(pd.Series(grupo).astype(str), pd.Series(y)).reindex(columns=[0, 1], fill_value=0) + 0.5
    pb, pm = t[0] / t[0].sum(), t[1] / t[1].sum()
    return float(((pb - pm) * np.log(pb / pm)).sum())


def deciles(y, p, n=10):
    d = pd.DataFrame({"p": np.asarray(p), "y": np.asarray(y)})
    d["grupo"] = pd.qcut(d.p.rank(method="first", ascending=False), n, labels=range(1, n + 1))  # 1 = mayor riesgo
    t = d.groupby("grupo", observed=True).agg(contratos=("y", "size"), puntaje_medio=("p", "mean"), tasa=("y", "mean"), malos=("y", "sum"))
    t["% malos capturados (acum)"] = t.malos.cumsum() / max(t.malos.sum(), 1)
    return t


def banda_jeffreys(malos, n, conf=0.95):
    a = (1 - conf) / 2
    return beta.ppf(a, malos + .5, n - malos + .5), beta.ppf(1 - a, malos + .5, n - malos + .5)


def calibracion(y, p, n=5):
    """Probabilidad media vs tasa real por grupo, con banda de Jeffreys (sirve con pocos positivos)."""
    t = deciles(y, p, n)[["contratos", "malos", "puntaje_medio", "tasa"]].copy()
    bandas = [banda_jeffreys(r.malos, r.contratos) for r in t.itertuples()]
    t["inf"], t["sup"] = [b[0] for b in bandas], [b[1] for b in bandas]
    t["lectura"] = np.where(t.puntaje_medio > t.sup, "Sobrestima", np.where(t.puntaje_medio < t.inf, "Subestima", "Calibrado"))
    return t


def bootstrap_ic(y, p, fn, B=500, semilla=42, grupos=None):
    """Intervalo 95% de una metrica remuestreando contratos (si se pasan `grupos`, se remuestrean grupos completos)."""
    rng = np.random.default_rng(semilla)
    y, p = np.asarray(y), np.asarray(p)
    vals = []
    if grupos is None:
        for _ in range(B):
            i = rng.integers(0, len(y), len(y))
            if y[i].sum() and y[i].sum() < len(i):
                vals.append(fn(y[i], p[i]))
    else:
        g = pd.Series(np.asarray(grupos))
        idx = g.groupby(g).indices
        claves = list(idx)
        for _ in range(B):
            sel = rng.choice(len(claves), len(claves))
            i = np.concatenate([idx[claves[s]] for s in sel])
            if y[i].sum() and y[i].sum() < len(i):
                vals.append(fn(y[i], p[i]))
    return float(np.quantile(vals, .025)), float(np.quantile(vals, .975))
