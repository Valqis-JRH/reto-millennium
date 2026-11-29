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


def _n(x, decimales=1):
    """Número con coma decimal, como se escribe en Perú en las pantallas."""
    return f"{x:.{decimales}f}".replace(".", ",")


def _plural(n, singular, plural):
    return singular if n == 1 else plural


def razones(h, u):
    """2 a 4 razones legibles, calculadas solo con información anterior al corte.
    Describen el contrato y el vehículo, nunca la conducta de la persona."""
    pagadas = [f for f in h if f["estado"] == "pagada" and pd.Timestamp(f["fecha_esperada"]) <= CORTE]
    atrasos = [f["dias_atraso"] for f in pagadas]
    vencidas = [f for f in h if f["estado"] == "vencida_impaga"]
    out = []
    if vencidas:
        dias = (CORTE - pd.Timestamp(vencidas[0]["fecha_esperada"])).days
        texto = (f"La cuota {vencidas[0]['n_cuota']} está vencida sin pagar hace {dias} días" if len(vencidas) == 1
                 else f"{len(vencidas)} cuotas vencidas sin pagar, la más antigua hace {dias} días")
        out.append(("Pagos", "sube", "cuotas_vencidas", len(vencidas), texto))
    n7 = sum(a >= UMBRAL for a in atrasos)
    if n7:
        out.append(("Pagos", "sube", "n_atraso_7", n7,
                    f"{n7} {_plural(n7, 'cuota pagada', 'cuotas pagadas')} con {UMBRAL} días o más de atraso"))
    if len(atrasos) >= 6 and np.mean(atrasos[-3:]) > np.mean(atrasos[:3]) + 2:
        prom = float(np.mean(atrasos[-3:]))
        out.append(("Pagos", "sube", "tendencia", round(prom, 1),
                    f"Las últimas 3 cuotas se pagaron con {_n(prom, 0)} días de atraso en promedio, más que al inicio"))
    if any(f["estado"] in ("refinanciada", "fraccionada_en_curso") for f in h):
        out.append(("Pagos", "sube", "dificultad", 1, "El contrato tuvo una cuota refinanciada o en plan de pagos"))
    horas = [x["horas_movimiento"] for x in u if not x["sin_senal"]]
    if len(horas) >= 4 and np.mean(horas[-2:]) < 0.75 * np.mean(horas[:-2]):
        caida = 1 - np.mean(horas[-2:]) / np.mean(horas[:-2])
        out.append(("Vehículo", "sube", "caida_uso", round(float(caida), 2),
                    f"El vehículo trabaja {round(caida * 100)} % menos de lo normal en las últimas 2 semanas"))
    n_sin = sum(x["sin_senal"] for x in u)
    if n_sin:
        out.append(("Vehículo", "neutral", "sin_senal", n_sin,
                    f"{n_sin} {_plural(n_sin, 'semana', 'semanas')} sin señal GPS, lo que no significa que el vehículo estuvo parado"))
    puntual = float(np.mean([a <= 0 for a in atrasos])) if atrasos else 0
    if atrasos and puntual >= 0.75:
        out.append(("Pagos", "baja", "puntualidad", round(puntual, 2),
                    f"El {round(puntual * 100)} % de las cuotas se pagó a tiempo o antes"))
    if atrasos and not any(x[2] == "puntualidad" for x in out):
        prom = float(np.mean(atrasos))
        out.append(("Pagos", "sube" if prom > 1 else "baja", "atraso_promedio", round(prom, 1),
                    f"Las cuotas se pagan con {_n(prom)} días de atraso en promedio"))
    if any(f["estado"] == "pagada" and pd.Timestamp(f["fecha_esperada"]) > CORTE for f in h):
        out.append(("Pagos", "baja", "adelantada", 1, "Ya se adelantó el pago de una cuota del periodo"))
    out.sort(key=lambda x: {"sube": 0, "baja": 1, "neutral": 2}[x[1]])   # la señal principal es la que más explica
    while len(out) < 2:
        out.append(("Pagos", "baja", "sin_alertas", 0, "Sin otras señales de riesgo"))
    return out[:4]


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
            vencidas = [f for f in h if f["estado"] == "vencida_impaga"]
            contratos.append(dict(
                codigo_cliente=cli, fecha_corte=CORTE.date().isoformat(), probabilidad=probabilidad(nombre, rng),
                ya_en_atraso=bool(vencidas),
                max_dias_vencida=max([(CORTE - pd.Timestamp(f["fecha_esperada"])).days for f in vencidas], default=0),
                cuotas_horizonte=sum(CORTE < pd.Timestamp(f["fecha_esperada"]) <= CORTE + pd.Timedelta(days=HORIZONTE) for f in h),
                semanas_sin_senal=sum(x["sin_senal"] for x in u),
            ))
            hist += [dict(codigo_cliente=cli, **f) for f in h]
            usos += [dict(codigo_cliente=cli, **x) for x in u]
            razs += [dict(codigo_cliente=cli, orden=i + 1, fuente=r[0], sentido=r[1], variable=r[2], valor=r[3], texto=r[4])
                     for i, r in enumerate(razones(h, u))]

    c = pd.DataFrame(contratos).sort_values("probabilidad", ascending=False).reset_index(drop=True)
    c["ranking"] = np.arange(1, len(c) + 1)
    n = len(c)
    corte_alto, corte_medio = REGLAS["niveles"]["alto"], REGLAS["niveles"]["medio"]
    c["nivel"] = np.where(c.ranking <= round(corte_alto * n), "alto", np.where(c.ranking <= round(corte_medio * n), "medio", "bajo"))
    r = pd.DataFrame(razs)
    principal = r[r.orden == 1].set_index("codigo_cliente")
    c["senal_principal"] = c.codigo_cliente.map(principal.texto)
    c["fuente_principal"] = c.codigo_cliente.map(principal.fuente)

    c[["codigo_cliente", "fecha_corte", "probabilidad"]].to_csv(SALIDA / "prediccion_1nov.csv", index=False)
    c[["codigo_cliente", "fecha_corte", "probabilidad", "ranking", "nivel", "ya_en_atraso", "max_dias_vencida",
       "cuotas_horizonte", "semanas_sin_senal", "senal_principal", "fuente_principal"]].to_csv(SALIDA / "contratos_1nov.csv", index=False)
    r.to_csv(SALIDA / "razones_1nov.csv", index=False)
    pd.DataFrame(hist).to_csv(SALIDA / "historial_cuotas_1nov.csv", index=False)
    pd.DataFrame(usos).to_csv(SALIDA / "uso_vehiculo_1nov.csv", index=False)
    print(f"{n} contratos sintéticos en {SALIDA}")


if __name__ == "__main__":
    main()
