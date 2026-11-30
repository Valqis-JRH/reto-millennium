"""T-04 · Genera en salidas/ los archivos que lee la app desde el modelo real (REQ-008, RF-14).

Entradas: salidas/prediccion_1nov.csv y salidas/razones_1nov.csv (las escribe el notebook),
data/procesado/cuotas.csv (src/01_preparar_datos.py) y data/procesado/gps_diario.csv (src/gps_diario.py).
Salidas: salidas/contratos_1nov.csv, salidas/historial_cuotas_1nov.csv y salidas/uso_vehiculo_1nov.csv,
con las mismas columnas que data_sintetica/ (docs/04-plan.md, sección 4). No se suben al repositorio (.gitignore).
Solo usa información hasta la fecha de corte, sin coordenadas ni direcciones, y no imprime códigos.
Uso: python src/generar_archivos_app.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
PRIMERA_SEMANA = pd.Timestamp("2026-08-31")   # lunes; el GPS cubre del 1 sep al 31 oct
COBERTURA_BUENA = 0.5                          # fracción del día con reportes (igual que el notebook)
MIN_DIAS_BUENOS = 4                            # una semana con menos días buenos se marca «sin señal»
DEUDA = ("vencida_impaga", "fraccionada_en_curso")   # cuotas vencidas que siguen pendientes


def leer_reglas(raiz=RAIZ):
    return json.loads((raiz / "config" / "reglas.json").read_text(encoding="utf-8"))


def leer_fuentes(raiz=RAIZ):
    e = json.loads((raiz / "config" / "explicaciones_variables.json").read_text(encoding="utf-8"))
    return {k: v.get("fuente", "Pagos") for k, v in e.items() if not k.startswith("_")}


def historial(cuotas: pd.DataFrame, corte, horizonte: int, dias_refi: int) -> pd.DataFrame:
    """Estado de cada cuota al corte. Incluye las que vencen hasta el fin del horizonte."""
    corte = pd.Timestamp(corte)
    d = cuotas.copy()
    for col in ("esp", "f1", "fc"):
        d[col] = pd.to_datetime(d[col])
    d["com"] = d["com"].fillna("")
    d = d[d.esp <= corte + pd.Timedelta(days=horizonte)]
    pagada = d.fc.notna() & (d.fc <= corte)
    refi = d.com.eq("Refinanciada") & (d.esp + pd.Timedelta(days=dias_refi) <= corte)
    frac = d.com.str.startswith("Fracc") & d.f1.notna() & (d.f1 <= corte)
    estado = np.select(
        [pagada, d.esp > corte, refi, frac],
        ["pagada", "por_vencer", "refinanciada", "fraccionada_en_curso"], default="vencida_impaga")
    dias = (d.fc - d.esp).dt.days.where(pagada)
    out = pd.DataFrame({"codigo_cliente": d.cli, "n_cuota": d.n.astype(int), "fecha_esperada": d.esp.dt.date.astype(str),
                        "dias_atraso": dias.astype("Int64"), "estado": estado})
    return out.sort_values(["codigo_cliente", "n_cuota"]).reset_index(drop=True)


def uso_semanal(gps: pd.DataFrame, unidades: dict, corte) -> pd.DataFrame:
    """Horas, km y viajes por semana, solo con días de buena señal. Sin señal no es sin uso: queda vacío."""
    corte = pd.Timestamp(corte)
    semanas = pd.date_range(PRIMERA_SEMANA, corte - pd.Timedelta(days=6), freq="7D")
    g = gps.copy()
    g["fecha"] = pd.to_datetime(g.fecha)
    g = g[(g.fecha <= corte) & (g.cobertura >= COBERTURA_BUENA)]
    g["semana"] = PRIMERA_SEMANA + pd.to_timedelta(((g.fecha - PRIMERA_SEMANA).dt.days // 7) * 7, unit="D")
    por_semana = g.groupby(["vehiculo", "semana"]).agg(dias=("fecha", "nunique"), seg=("seg_mov", "sum"),
                                                        km=("km", "sum"), viajes=("viajes", "sum"))
    filas = []
    for cli, unid in unidades.items():
        for s in semanas:
            r = por_semana.loc[(unid, s)] if (unid, s) in por_semana.index else None
            buena = r is not None and r.dias >= MIN_DIAS_BUENOS
            filas.append({"codigo_cliente": cli, "semana_inicio": s.date().isoformat(),
                          "horas_movimiento": round(r.seg / 3600, 1) if buena else None,
                          "km": round(float(r.km)) if buena else None,
                          "viajes": int(r.viajes) if buena else None,
                          "sin_senal": not buena})
    return pd.DataFrame(filas)


def contratos(prediccion, razones, hist, uso, corte, horizonte, niveles, fuentes) -> pd.DataFrame:
    corte = pd.Timestamp(corte)
    c = prediccion[["codigo_cliente", "fecha_corte", "probabilidad"]].sort_values("probabilidad", ascending=False).reset_index(drop=True)
    c["ranking"] = np.arange(1, len(c) + 1)
    n = len(c)
    c["nivel"] = np.where(c.ranking <= round(niveles["alto"] * n), "alto",
                          np.where(c.ranking <= round(niveles["medio"] * n), "medio", "bajo"))
    h = hist.copy()
    h["esp"] = pd.to_datetime(h.fecha_esperada)
    vencidas = h[h.estado.isin(DEUDA)]   # impagas y pagadas solo en parte (Millennium, 29 nov; REQ-010)
    c["ya_en_atraso"] = c.codigo_cliente.isin(vencidas.codigo_cliente)
    c["max_dias_vencida"] = c.codigo_cliente.map((corte - vencidas.groupby("codigo_cliente").esp.min()).dt.days).fillna(0).astype(int)
    en_horizonte = h[(h.esp > corte) & (h.esp <= corte + pd.Timedelta(days=horizonte))]
    c["cuotas_horizonte"] = c.codigo_cliente.map(en_horizonte.groupby("codigo_cliente").size()).fillna(0).astype(int)
    c["semanas_sin_senal"] = c.codigo_cliente.map(uso.groupby("codigo_cliente").sin_senal.sum()).fillna(0).astype(int)
    r = razones.set_index("codigo_cliente")
    c["senal_principal"] = c.codigo_cliente.map(r.explicacion_1)
    c["fuente_principal"] = c.codigo_cliente.map(r.razon_1).map(lambda v: fuentes.get(v, "Pagos") if isinstance(v, str) and v else None)
    return c[["codigo_cliente", "fecha_corte", "probabilidad", "ranking", "nivel", "ya_en_atraso", "max_dias_vencida",
              "cuotas_horizonte", "semanas_sin_senal", "senal_principal", "fuente_principal"]]


def generar(prediccion, razones, cuotas, gps, reglas, fuentes):
    corte, horizonte = reglas["fecha_corte"], int(reglas["horizonte_dias"])
    dias_refi = int(reglas.get("modelo", {}).get("dias_hasta_conocer_refinanciada", 7))
    hist = historial(cuotas[cuotas.cli.isin(prediccion.codigo_cliente)], corte, horizonte, dias_refi)
    unidades = cuotas.drop_duplicates("cli").set_index("cli").unid.reindex(prediccion.codigo_cliente).to_dict()
    uso = uso_semanal(gps, unidades, corte)
    c = contratos(prediccion, razones, hist, uso, corte, horizonte, reglas["niveles"], fuentes)
    return c, hist, uso


def main():
    salidas, procesado = RAIZ / "salidas", RAIZ / "data" / "procesado"
    faltan = [p for p in (salidas / "prediccion_1nov.csv", salidas / "razones_1nov.csv",
                          procesado / "cuotas.csv", procesado / "gps_diario.csv") if not p.exists()]
    if faltan:
        raise SystemExit("Faltan archivos: " + ", ".join(str(p.relative_to(RAIZ)) for p in faltan))
    c, hist, uso = generar(pd.read_csv(salidas / "prediccion_1nov.csv"), pd.read_csv(salidas / "razones_1nov.csv"),
                           pd.read_csv(procesado / "cuotas.csv"), pd.read_csv(procesado / "gps_diario.csv"),
                           leer_reglas(), leer_fuentes())
    c.to_csv(salidas / "contratos_1nov.csv", index=False)
    hist.to_csv(salidas / "historial_cuotas_1nov.csv", index=False)
    uso.to_csv(salidas / "uso_vehiculo_1nov.csv", index=False)
    print(f"Listo: {len(c)} contratos, {len(hist)} cuotas y {len(uso)} semanas en salidas/. "
          f"Ya en atraso: {int(c.ya_en_atraso.sum())}. Semanas sin señal: {int(uso.sin_senal.sum())} de {len(uso)}.")


if __name__ == "__main__":
    main()
