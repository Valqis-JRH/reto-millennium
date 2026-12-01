"""Datos de demostración de la predicción por cuota (REQ-012, DP-048).

Crea data_sintetica/predicciones_cuota.csv y data_sintetica/razones_cuota_1nov.csv con la misma forma que el entregable 2
del notebook (sección 12), a partir de los contratos ficticios CLI99xxx de data_sintetica/:
- solo contratos al día (sin cuota vencida al corte), con sus cuotas que vencen del 2 al 15 nov;
- la probabilidad de cada cuota es la de su contrato (el modelo real tampoco distingue la semana);
- frases con las plantillas de config/explicaciones_variables.json;
- la cuota 1 del contrato de menor riesgo figura como ya pagada al corte (probabilidad 0,001).

Uso: python src/generar_cuotas_sinteticas.py   (también lo llama src/generar_datos_sinteticos.py)
"""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "data_sintetica"
VARIABLES = ["atraso_promedio", "dias_vencida_cuota_mas_antigua", "porcentaje_manejo_nocturno_semana_siguiente",
             "km_semana_siguiente_frente_a_su_normal", "cuotas_con_7_dias_atraso"]
YA_PAGADA = ("cuota_ya_pagada_al_corte", "Esta cuota ya estaba pagada al 1 de noviembre")
PROB_YA_PAGADA = 0.001


def frase(variable: str, valor: float, plantillas: dict) -> str:
    p = plantillas[variable]["plantilla"]
    if variable == "km_semana_siguiente_frente_a_su_normal":
        return p.format(pct=round(abs(1 - valor) * 100), dir="menos" if valor < 1 else "más")
    if variable == "porcentaje_manejo_nocturno_semana_siguiente":
        return p.format(p=valor * 100)
    return p.format(v=valor)


def razones(v: dict) -> list[str]:
    """Las variables que suben el riesgo, de la más fuerte a la más débil (máximo 2)."""
    puntaje = {"atraso_promedio": v["atraso_promedio"] / 5, "cuotas_con_7_dias_atraso": v["cuotas_con_7_dias_atraso"] / 2,
               "km_semana_siguiente_frente_a_su_normal": (1 - v["km_semana_siguiente_frente_a_su_normal"]) * 3,
               "porcentaje_manejo_nocturno_semana_siguiente": v["porcentaje_manejo_nocturno_semana_siguiente"] * 2}
    orden = sorted(puntaje.items(), key=lambda x: -x[1])
    return [k for k, s in orden if s > 0.5][:2] or [orden[0][0]]   # como el notebook: siempre al menos un motivo


def main(corte: str = "2026-11-01", hasta: str = "2026-11-15") -> pd.DataFrame:
    plantillas = json.loads((RAIZ / "config" / "explicaciones_variables.json").read_text(encoding="utf-8"))
    contratos = pd.read_csv(CARPETA / "contratos_1nov.csv")
    hist = pd.read_csv(CARPETA / "historial_cuotas_1nov.csv")
    rz = pd.read_csv(CARPETA / "razones_1nov.csv").set_index("codigo_cliente")
    al_dia = contratos[~contratos.ya_en_atraso.astype(bool)].sort_values("probabilidad", ascending=False)
    menor_riesgo = al_dia.codigo_cliente.iloc[-1]
    filas = []
    for c in al_dia.itertuples():
        r = rz.loc[c.codigo_cliente]
        v = {"atraso_promedio": round(float(r.atraso_promedio), 2), "dias_vencida_cuota_mas_antigua": 0,
             "porcentaje_manejo_nocturno_semana_siguiente": round(float(r.porcentaje_manejo_nocturno_ultima_semana), 2),
             "km_semana_siguiente_frente_a_su_normal": round(float(r.km_ultimas_2_semanas_frente_a_su_normal), 2),
             "cuotas_con_7_dias_atraso": int(r.cuotas_con_7_dias_atraso)}
        cuotas = hist[(hist.codigo_cliente == c.codigo_cliente) & (hist.fecha_esperada > corte) & (hist.fecha_esperada <= hasta)]
        for k, q in enumerate(cuotas.sort_values("n_cuota").itertuples()):
            if c.codigo_cliente == menor_riesgo and k == 0:
                filas.append({"codigo_cliente": c.codigo_cliente, "n_cuota": q.n_cuota, "fecha_esperada": q.fecha_esperada,
                              "probabilidad": PROB_YA_PAGADA, "razon_1": YA_PAGADA[0], "razon_2": "",
                              "explicacion_1": YA_PAGADA[1], "explicacion_2": "", **v})
                continue
            rs = razones(v)
            filas.append({"codigo_cliente": c.codigo_cliente, "n_cuota": q.n_cuota, "fecha_esperada": q.fecha_esperada,
                          "probabilidad": round(float(c.probabilidad), 4),
                          "razon_1": rs[0] if rs else "", "razon_2": rs[1] if len(rs) > 1 else "",
                          "explicacion_1": frase(rs[0], v[rs[0]], plantillas) if rs else "",
                          "explicacion_2": frase(rs[1], v[rs[1]], plantillas) if len(rs) > 1 else "", **v})
    df = pd.DataFrame(filas, columns=["codigo_cliente", "n_cuota", "fecha_esperada", "probabilidad", "razon_1", "razon_2",
                                      "explicacion_1", "explicacion_2", *VARIABLES])
    df.to_csv(CARPETA / "razones_cuota_1nov.csv", index=False, lineterminator="\n")
    df[["codigo_cliente", "n_cuota", "fecha_esperada", "probabilidad"]].to_csv(CARPETA / "predicciones_cuota.csv", index=False, lineterminator="\n")
    print(f"Cuotas sintéticas: {len(df)} cuotas de {df.codigo_cliente.nunique()} contratos al día ({CARPETA.name}/)")
    return df


if __name__ == "__main__":
    main()
