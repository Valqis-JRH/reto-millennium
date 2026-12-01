"""Genera data_sintetica/: contratos ficticios con la misma estructura que salidas/.

Sirve para construir y probar la aplicación sin datos reales y para que el repositorio público
pueda ejecutarse. Ningún valor proviene del Excel ni del GPS de Millennium.
Uso: python src/generar_datos_sinteticos.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "data_sintetica"
REGLAS = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))
CORTE = pd.Timestamp(REGLAS["fecha_corte"])
UMBRAL = REGLAS["umbral_dias_atraso"]
HORIZONTE = REGLAS["horizonte_dias"]

PRIMERA_CUOTA = pd.Timestamp("2026-09-02")          # miércoles, cuotas semanales
N_CUOTAS = 11                                       # 02 sep .. 11 nov
SEMANAS_GPS = pd.date_range("2026-08-31", "2026-10-26", freq="7D")

# Perfiles: (cantidad, nombre, atrasos por cuota pagada, situación especial, perfil de uso)
PERFILES = [
    (8, "puntual", [0, 0, 0, 0, -1, 0, 0, 0, 0], None, "estable"),
    (4, "leve", [0, 1, 0, 2, 1, 0, 3, 1, 2], None, "estable"),
    (4, "deterioro", [0, 0, 1, 3, 5, 6, 8, 9, 3], None, "cae"),
    (3, "ya_en_atraso", [2, 4, 6, 8, 9, 11, 12, None, None], None, "cae"),
    (3, "refinanciada", [3, 5, 7, 9, None, 10, 9, 8, 2], "refinanciada", "irregular"),
    (3, "fraccionada", [1, 2, 4, 6, 8, 10, 12, 9, None], "fraccionada", "irregular"),
    (3, "sin_senal", [0, 1, 2, 3, 2, 4, 5, 3, 1], None, "sin_senal"),
    (2, "adelantado", [-2, -1, -3, -1, -2, -1, -2, -2, -1], "adelantado", "estable"),
]


def historial(perfil, atrasos, especial):
    filas = []
    for i in range(N_CUOTAS):
        esp = PRIMERA_CUOTA + pd.Timedelta(days=7 * i)
        fila = dict(n_cuota=40 + i, fecha_esperada=esp.date().isoformat(), dias_atraso=None, estado="")
        if esp > CORTE:
            if especial == "adelantado" and i == N_CUOTAS - 2:
                fila.update(dias_atraso=-4, estado="pagada")
            else:
                fila["estado"] = "por_vencer"
        else:
            a = atrasos[i]
            if a is None:
                if especial == "refinanciada" and esp + pd.Timedelta(days=7) <= CORTE:
                    fila["estado"] = "refinanciada"
                elif especial == "fraccionada":
                    fila["estado"] = "fraccionada_en_curso"
                else:
                    fila["estado"] = "vencida_impaga"
            elif esp + pd.Timedelta(days=a) > CORTE:
                fila["estado"] = "vencida_impaga"
            else:
                fila.update(dias_atraso=a, estado="pagada")
        filas.append(fila)
    return filas


def uso(perfil_uso, rng):
    base = rng.uniform(38, 55)
    filas = []
    for j, semana in enumerate(SEMANAS_GPS):
        horas = base
        if perfil_uso == "cae":
            horas = base * (1 - 0.07 * j)
        elif perfil_uso == "irregular":
            horas = base * (0.55 if j % 3 == 2 else 1.0)
        sin_senal = perfil_uso == "sin_senal" and j in (5, 7, 8)
        horas = None if sin_senal else round(max(horas + rng.normal(0, 2), 0), 1)
        filas.append(dict(
            semana_inicio=semana.date().isoformat(),
            horas_movimiento=horas,
            km=None if sin_senal else round(horas * rng.uniform(17, 23), 0),
            viajes=None if sin_senal else int(horas * rng.uniform(1.4, 1.9)),
            sin_senal=sin_senal,
        ))
    return filas


EXPLICA = {k: v for k, v in json.loads((RAIZ / "config/explicaciones_variables.json").read_text(encoding="utf-8")).items()
           if not k.startswith("_")}
VARIABLES_MODELO = ["cuotas_vencidas_sin_pagar", "atraso_promedio", "cuotas_con_7_dias_atraso",
                    "porcentaje_manejo_nocturno_ultima_semana", "km_frente_a_semana_anterior",
                    "km_ultimas_2_semanas_frente_a_su_normal"]
# Manejo nocturno por perfil (fijo, para no cambiar la secuencia aleatoria del resto de los datos)
NOCTURNO = dict(puntual=0.05, leve=0.06, deterioro=0.18, ya_en_atraso=0.22, refinanciada=0.12, fraccionada=0.15,
                sin_senal=None, adelantado=0.04)


def frase(var, valor):
    """Misma regla que el notebook (sección 10) para escribir explicacion_1 y explicacion_2."""
    if valor is None or valor != valor:
        return "Sin datos del GPS para este vehículo" if EXPLICA[var]["fuente"] == "Vehículo" else ""
    e = EXPLICA[var]
    if e["tipo"] == "razon":
        return e["plantilla"].format(pct=round(abs(1 - valor) * 100), dir="menos" if valor < 1 else "más")
    if e["tipo"] == "tendencia":
        return e["plantilla"].format(pct=round(abs(valor) * 100), dir="bajando" if valor < 0 else "subiendo")
    if "plantilla_1" in e and round(valor) == 1:
        return e["plantilla_1"]
    return e["plantilla"].format(v=valor, p=valor * 100)


def variables(h, u, perfil):
    """Las 6 variables del modelo final, calculadas solo con información anterior al corte."""
    atrasos = [f["dias_atraso"] for f in h if f["estado"] == "pagada" and pd.Timestamp(f["fecha_esperada"]) <= CORTE]
    km = [x["km"] for x in u if not x["sin_senal"]]
    ultima, previa = u[-1]["km"], u[-2]["km"]
    return {
        "cuotas_vencidas_sin_pagar": sum(f["estado"] == "vencida_impaga" for f in h),
        "atraso_promedio": round(float(np.mean(atrasos)), 2) if atrasos else 0.0,
        "cuotas_con_7_dias_atraso": sum(a >= UMBRAL for a in atrasos),
        "porcentaje_manejo_nocturno_ultima_semana": NOCTURNO[perfil],
        "km_frente_a_semana_anterior": round(ultima / previa, 2) if ultima and previa else None,
        "km_ultimas_2_semanas_frente_a_su_normal": (round(float(np.mean(km[-2:]) / np.mean(km[:-2])), 2)
                                                    if len(km) >= 4 else None),
    }


def razones(v):
    """Las 2 variables que más suben el riesgo, como en el notebook (si ninguna sube, la menos favorable)."""
    puntaje = {
        "cuotas_vencidas_sin_pagar": 100 + v["cuotas_vencidas_sin_pagar"] if v["cuotas_vencidas_sin_pagar"] else 0,
        "cuotas_con_7_dias_atraso": 80 + v["cuotas_con_7_dias_atraso"] if v["cuotas_con_7_dias_atraso"] else 0,
        "atraso_promedio": 60 + v["atraso_promedio"] if v["atraso_promedio"] > 1 else 0,
        "km_ultimas_2_semanas_frente_a_su_normal": (50 + (1 - v["km_ultimas_2_semanas_frente_a_su_normal"]) * 100
                                                    if (v["km_ultimas_2_semanas_frente_a_su_normal"] or 1) < 0.9 else 0),
        "km_frente_a_semana_anterior": 40 if (v["km_frente_a_semana_anterior"] or 1) < 0.95 else 0,
        "porcentaje_manejo_nocturno_ultima_semana": 30 if (v["porcentaje_manejo_nocturno_ultima_semana"] or 0) > 0.15 else 0,
    }
    top = [k for k, p in sorted(puntaje.items(), key=lambda x: -x[1]) if p > 0][:2]
    if not top:   # riesgo bajo: la razón es débil, como en el modelo real
        top = ["km_frente_a_semana_anterior" if v["km_frente_a_semana_anterior"] else "atraso_promedio"]
    top += [""] * (2 - len(top))
    return {"razon_1": top[0], "razon_2": top[1],
            "explicacion_1": frase(top[0], v[top[0]]), "explicacion_2": frase(top[1], v[top[1]]) if top[1] else ""}


def probabilidad(nombre, rng):
    rango = dict(puntual=(0.03, 0.12), leve=(0.15, 0.35), deterioro=(0.55, 0.85), ya_en_atraso=(0.85, 0.97),
                 refinanciada=(0.60, 0.85), fraccionada=(0.65, 0.90), sin_senal=(0.25, 0.50), adelantado=(0.02, 0.06))
    return round(float(rng.uniform(*rango[nombre])), 4)


def main():
    rng = np.random.default_rng(42)
    SALIDA.mkdir(exist_ok=True)
    contratos, hist, usos, razs = [], [], [], []
    k = 0
    for cantidad, nombre, atrasos, especial, perfil_uso in PERFILES:
        for _ in range(cantidad):
            k += 1
            cli = f"CLI99{k:03d}"
            h = historial(nombre, atrasos, especial)
            u = uso(perfil_uso, rng)
            vencidas = [f for f in h if f["estado"] in ("vencida_impaga", "fraccionada_en_curso")]   # REQ-010
            contratos.append(dict(
                codigo_cliente=cli, fecha_corte=CORTE.date().isoformat(), probabilidad=probabilidad(nombre, rng),
                ya_en_atraso=bool(vencidas),
                max_dias_vencida=max([(CORTE - pd.Timestamp(f["fecha_esperada"])).days for f in vencidas], default=0),
                cuotas_horizonte=sum(CORTE < pd.Timestamp(f["fecha_esperada"]) <= CORTE + pd.Timedelta(days=HORIZONTE) for f in h),
                semanas_sin_senal=sum(x["sin_senal"] for x in u),
            ))
            hist += [dict(codigo_cliente=cli, **f) for f in h]
            usos += [dict(codigo_cliente=cli, **x) for x in u]
            v = variables(h, u, nombre)
            razs.append(dict(codigo_cliente=cli, probabilidad=contratos[-1]["probabilidad"], **razones(v), **v))

    c = pd.DataFrame(contratos).sort_values("probabilidad", ascending=False).reset_index(drop=True)
    c["ranking"] = np.arange(1, len(c) + 1)
    n = len(c)
    corte_alto, corte_medio = REGLAS["niveles"]["alto"], REGLAS["niveles"]["medio"]
    c["nivel"] = np.where(c.ranking <= round(corte_alto * n), "alto", np.where(c.ranking <= round(corte_medio * n), "medio", "bajo"))
    r = pd.DataFrame(razs).sort_values("probabilidad", ascending=False)
    principal = r.set_index("codigo_cliente")
    c["senal_principal"] = c.codigo_cliente.map(principal.explicacion_1)
    c["fuente_principal"] = c.codigo_cliente.map(principal.razon_1).map(lambda x: EXPLICA[x]["fuente"])

    c[["codigo_cliente", "fecha_corte", "probabilidad"]].to_csv(SALIDA / "prediccion_1nov.csv", index=False)
    c[["codigo_cliente", "fecha_corte", "probabilidad", "ranking", "nivel", "ya_en_atraso", "max_dias_vencida",
       "cuotas_horizonte", "semanas_sin_senal", "senal_principal", "fuente_principal"]].to_csv(SALIDA / "contratos_1nov.csv", index=False)
    r.to_csv(SALIDA / "razones_1nov.csv", index=False)
    pd.DataFrame(hist).to_csv(SALIDA / "historial_cuotas_1nov.csv", index=False)
    pd.DataFrame(usos).to_csv(SALIDA / "uso_vehiculo_1nov.csv", index=False)
    print(f"{n} contratos sintéticos en {SALIDA}")


if __name__ == "__main__":
    main()
    import generar_cuotas_sinteticas   # predicción por cuota de los mismos contratos (REQ-012)
    generar_cuotas_sinteticas.main()
