import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
def md(s): C.append(nbf.v4.new_markdown_cell(s.strip()))
def code(s): C.append(nbf.v4.new_code_cell(s.strip()))

md("""# Reto Millennium — "Del volante a la cuota"
**Objetivo:** para cada contrato, la probabilidad de que alguna cuota que vence en las 2 semanas siguientes al corte se pague con **7 días o más de atraso** o no se pague. Se priorizan los contratos de mayor riesgo y se mide qué % de los atrasos reales cae en el **top 20%**, comparado contra un modelo de **solo historial de pagos**.

**Recorrido (metodología Data Lab):**

| # | Sección | Qué hace |
|---|---|---|
| 0 | Parámetros | Regla de negocio configurable (puede cambiar en el evento) y criterios del embudo |
| 1 | Carga y calidad | Revisa el Excel de pagos y la tabla diaria del GPS |
| 2 | Etiqueta | Define quién es "malo" en cada fecha de corte |
| 3 | Candidatas de pagos | Todas las variables de historial de pagos, con su sentido de negocio |
| 4 | Candidatas de GPS | Todas las variables de uso del vehículo, con su sentido de negocio, y los campos que no se pueden usar |
| 5 | Dataset unido | Una fila por contrato y fecha de corte |
| 6 | Split | Train / test / OOT por contrato |
| 7 | Embudo | Cada candidata pasa los filtros; **la tabla dice por qué se descarta cada una** |
| 8 | Modelo | Regresión logística: pagos + GPS contra solo pagos |
| 9 | Validación | Métricas, intervalos, calibración, 10-fold |
| 10 | Predicción | CSV oficial (492 contratos) y razones por contrato para el agente |

> **Regla de oro:** para una fecha de corte `c` solo se usa información conocida hasta `c`.""")

md("""## 0. Parámetros
Las **reglas de negocio** (atraso que cuenta como mora, horizonte, % a priorizar, fecha de corte y reglas del modelo) se leen de `config/reglas.json`, el mismo archivo que usa la app. Si Millennium cambia una regla, se edita ese archivo y se vuelve a correr el notebook: no se toca el código (ver `docs/07-cambio-de-regla.md`). Al final se guarda `salidas/reglas_usadas.json` para saber con qué reglas se generó cada entrega.""")
code("""
import warnings; warnings.filterwarnings("ignore")
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import beta, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split, StratifiedKFold

RAIZ = Path.cwd()                                       # el notebook vive en la raiz de Reto-Millennium
CUOTAS = RAIZ / "data/procesado/cuotas.csv"             # lo genera src/01_preparar_datos.py desde el Excel
GPS_CSV = RAIZ / "data/procesado/gps_diario.csv"        # lo genera src/gps_diario.py desde los JSON de la API
SALIDAS = RAIZ / "salidas"; SALIDAS.mkdir(exist_ok=True)

# ---- Reglas de negocio: se leen de config/reglas.json (un solo lugar para el notebook y la app) ----
REGLAS = json.loads((RAIZ / "config/reglas.json").read_text(encoding="utf-8"))
MODELO = REGLAS["modelo"]
UMBRAL_DIAS   = int(REGLAS["umbral_dias_atraso"])          # atraso que cuenta como mora
VENTANA_DIAS  = int(REGLAS["horizonte_dias"])              # horizonte de prediccion
PCT_PRIORIZAR = float(REGLAS["pct_priorizado"])            # % de contratos a priorizar
CORTE_DATOS   = pd.Timestamp(REGLAS["fecha_corte"])        # corte oficial (ultimo dia con informacion)
REFI_CUENTAN  = bool(MODELO["refinanciadas_cuentan_como_atraso"])   # Millennium (29 nov): cuentan igual que las demas
DIAS_REFI_CONOCIDA = int(MODELO["dias_hasta_conocer_refinanciada"]) # la refinanciacion se conoce 7 dias despues del vencimiento
PRIMER_DIA_GPS = pd.Timestamp(MODELO["primer_dia_gps"])    # Millennium (29 nov): GPS completo del 1 sep al 31 oct
ULTIMO_DIA_GPS = pd.Timestamp(MODELO["ultimo_dia_gps"])
SOLO_CONTRATOS_CON_GPS = bool(MODELO["solo_contratos_con_gps"])     # pagos y GPS se comparan sobre los mismos contratos
SEMILLA = 42
print(f"Reglas vigentes: mora desde {UMBRAL_DIAS} dias | horizonte {VENTANA_DIAS} dias | priorizar {PCT_PRIORIZAR:.0%} | "
      f"corte {CORTE_DATOS.date()} | refinanciadas cuentan: {REFI_CUENTAN}")

# ---- Criterios del embudo (Data Lab) ----
MAX_NULOS, MAX_DOMINANCIA, MIN_CV = 0.75, 0.85, 0.04
PSI_DESCARTE = 0.50    # Data Lab usa 0.20; aqui las variables acumuladas crecen con el calendario por construccion (ver seccion 7)
MIN_GINI, MIN_IV, IV_REVISAR = 0.03, 0.02, 0.50
MAX_CORR = 0.85
""")

md("## 1. Carga y calidad de datos")
code("""
d = pd.read_csv(CUOTAS, parse_dates=["esp", "f1", "fc"]); d["com"] = d.com.fillna("")
for _c in ["cli", "unid", "com"]: d[_c] = d[_c].astype(object)   # pandas 3 lee texto con un tipo nuevo; se usa el clasico para compatibilidad
d["frac"] = d.com.str.startswith("Fracc")
# cli=contrato, unid=vehiculo, n=nro de cuota, esp=fecha esperada, f1=primer pago, fc=pago completo, com=comentario
print(f"PAGOS  contratos {d.cli.nunique()} | filas {len(d)} | duplicados (contrato, cuota): {d.duplicated(['cli','n']).sum()}")
print("       rango fecha esperada:", d.esp.min().date(), "->", d.esp.max().date(), "| vehiculos por contrato (max):", d.groupby("cli").unid.nunique().max())
print("       pagos completos despues del corte (no deberian existir):", int((d.fc > CORTE_DATOS).sum()))
print("       comentarios:", d.com.replace("", "(vacio)").value_counts().to_dict())

gdia = pd.read_csv(GPS_CSV, parse_dates=["fecha"])
print("GPS: se ignoran", int(((gdia.fecha < PRIMER_DIA_GPS) | (gdia.fecha > ULTIMO_DIA_GPS)).sum()),
      "filas fuera del 1 sep - 31 oct: el modelo por contrato (entregable 1) solo usa datos al 1 nov; la semana nueva (1-8 nov) solo la usa la seccion 12")
gdia = gdia[(gdia.fecha >= PRIMER_DIA_GPS) & (gdia.fecha <= ULTIMO_DIA_GPS)].reset_index(drop=True)
gdia["cli"] = gdia.vehiculo.map(d[["cli", "unid"]].drop_duplicates().set_index("unid").cli)
print(f"\\nGPS    vehiculos {gdia.vehiculo.nunique()} de {d.unid.nunique()} | dias {len(gdia)} | rango {gdia.fecha.min().date()} -> {gdia.fecha.max().date()}")
print("       vehiculos sin contrato asociado:", int(gdia.cli.isna().sum()))
print("       cobertura diaria (fraccion del dia con reportes):", gdia.cobertura.describe()[["mean", "25%", "50%"]].round(2).to_dict())
print("       dias sin reportes (cobertura < 0.5):", f"{(gdia.cobertura < 0.5).mean():.1%}", "-> se tratan como 'sin senal', NUNCA como 'sin uso'")
""")

md("""## 2. Etiqueta
Una fila = **contrato × fecha de corte** (domingos). `y = 1` si alguna cuota que vence en `(c, c+14]` termina con ≥ 7 días de atraso (pagada tarde, o impaga, total o parcialmente, y ya con ≥ 7 días vencida al 1 nov). **Las refinanciadas y fraccionadas siguen la misma regla** (respuesta de Millennium del 29 nov): cuentan si se completaron con ≥ 7 días de atraso o siguen pendientes. Es la misma definición con la que Millennium evaluará las cuotas del 2 al 15 nov (todo lo cobrado hasta el 30 nov).
Un corte tiene etiqueta completa solo si `c + 14 + 7 ≤ 1 nov` → el último corte con etiqueta es el 11 oct.""")
code("""
def etiqueta(d, c):
    w = d[(d.esp > c) & (d.esp <= c + pd.Timedelta(days=VENTANA_DIAS))]
    atraso = (w.fc - w.esp).dt.days
    y = (atraso >= UMBRAL_DIAS) | (w.fc.isna() & (w.esp + pd.Timedelta(days=UMBRAL_DIAS) <= CORTE_DATOS) & (REFI_CUENTAN | ~w.refi))
    return y.groupby(w.cli).any().rename("y").reset_index()

cortes = [c for c in pd.date_range("2026-09-13", CORTE_DATOS, freq="7D") if c + pd.Timedelta(days=VENTANA_DIAS + UMBRAL_DIAS) <= CORTE_DATOS]
print("cortes con etiqueta:", [str(c.date()) for c in cortes])
print("(30 ago y 6 sep no se usan: los contratos aun no tienen 2 pagos de historia)")
""")

md("""## 3. Variables candidatas de historial de pagos
Todas se calculan **solo con lo conocido al corte**. El sentido es la hipótesis de negocio, definida **antes** de mirar los datos (+ sube el riesgo, − lo baja, 0 sin hipótesis). En la sección 7 el embudo decide cuáles quedan.

Comentario (respuesta de Millennium, 28 nov): **Refinanciada** se conoce 7 días después de la fecha esperada; **Fraccionada**, desde la fecha del primer pago.

| Variable | Definición | Sentido | Hipótesis de negocio |
|---|---|---|---|
| `atraso_promedio` | Promedio de días de atraso de sus cuotas completadas | + | Su hábito de pago |
| `atraso_maximo` | Peor atraso de una cuota completada | + | Un atraso fuerte en el pasado puede repetirse |
| `atraso_ultimas_3_cuotas` | Atraso promedio de sus últimas 3 cuotas completadas | + | El comportamiento reciente pesa más |
| `cuotas_con_7_dias_atraso` | Cuotas pagadas con ≥ 7 días de atraso | + | Ya hizo el evento que predecimos |
| `cuotas_con_3_dias_atraso` | Cuotas pagadas con ≥ 3 días de atraso | + | Atrasos leves anteceden a los graves |
| `porcentaje_cuotas_puntuales` | % de cuotas pagadas a tiempo o antes | − | El puntual sigue siendo puntual |
| `cuotas_pagadas` | Cuotas completadas al corte | 0 | Crece con el calendario; se espera que no sea estable |
| `cuotas_vencidas_sin_pagar` | Cuotas vencidas sin completar al corte | + | Deuda acumulada |
| `dias_vencida_cuota_mas_antigua` | Días de atraso de su cuota impaga más antigua | + | Si ya debe, es probable que llegue a 7 días |
| `cuotas_con_pago_parcial` | Cuotas con pago parcial al corte | + | Paga pero no le alcanza |
| `dias_desde_ultimo_pago` | Días desde su último pago completo | + | Dejó de pagar |
| `cuotas_refinanciadas` | Cuotas refinanciadas ya conocidas al corte | + | Millennium: muestra dificultad para pagar |
| `cuotas_fraccionadas` | Cuotas fraccionadas ya conocidas al corte | + | Idem |
| `cuotas_refinanciadas_o_fraccionadas` | `cuotas_refinanciadas + cuotas_fraccionadas` | + | Idem, en una sola variable |
| `antiguedad_en_cuotas` | N° de cuota del contrato al corte | − | Contratos más antiguos ya superaron los primeros meses |
| `proximas_cuotas_pagadas_por_adelantado` | Cuotas de las 2 semanas siguientes ya pagadas por adelantado | − | Se adelantó al vencimiento |
| `proximas_cuotas_con_pago_parcial` | Cuotas de las 2 semanas siguientes con pago parcial | 0 | Sin hipótesis clara |
| `proximas_cuotas_por_vencer` | Cuotas que vencen en las 2 semanas siguientes | + | Más cuotas, más chances de atrasarse |""")
code("""
SENTIDO_PAGOS = dict(atraso_promedio=1, atraso_maximo=1, atraso_ultimas_3_cuotas=1, cuotas_con_7_dias_atraso=1, cuotas_con_3_dias_atraso=1, porcentaje_cuotas_puntuales=-1, cuotas_pagadas=0, cuotas_vencidas_sin_pagar=1, dias_vencida_cuota_mas_antigua=1, cuotas_con_pago_parcial=1,
                     dias_desde_ultimo_pago=1, cuotas_refinanciadas=1, cuotas_fraccionadas=1, cuotas_refinanciadas_o_fraccionadas=1, antiguedad_en_cuotas=-1, proximas_cuotas_pagadas_por_adelantado=-1,
                     proximas_cuotas_con_pago_parcial=0, proximas_cuotas_por_vencer=1)

def vars_pagos(d, c):
    fin = c + pd.Timedelta(days=VENTANA_DIAS); filas = []
    refi_conocida = d.refi & (d.esp + pd.Timedelta(days=DIAS_REFI_CONOCIDA) <= c)
    for cli, g in d.groupby("cli"):
        p = g[g.esp <= c]                                    # cuotas ya vencidas al corte
        comp = p[p.fc.notna() & (p.fc <= c)]                 # completadas y conocidas al corte
        late = (comp.sort_values("esp").fc - comp.sort_values("esp").esp).dt.days
        rc = refi_conocida.loc[p.index]
        abiertas = p[~p.index.isin(comp.index) & ~rc]        # una refinanciada cuenta como impaga hasta que se conoce
        cuotas_refinanciadas = int(rc.sum()); cuotas_fraccionadas = int((p.frac & (p.f1 <= c)).sum())
        w = g[(g.esp > c) & (g.esp <= fin)]
        filas.append(dict(
            cli=cli, unid=g.unid.iloc[0],
            atraso_promedio=late.mean() if len(late) else 0.0, atraso_maximo=late.max() if len(late) else 0.0,
            atraso_ultimas_3_cuotas=late.iloc[-3:].mean() if len(late) else 0.0,
            cuotas_con_7_dias_atraso=int((late >= 7).sum()), cuotas_con_3_dias_atraso=int((late >= 3).sum()),
            porcentaje_cuotas_puntuales=(late <= 0).mean() if len(late) else np.nan, cuotas_pagadas=len(comp),
            cuotas_vencidas_sin_pagar=len(abiertas), dias_vencida_cuota_mas_antigua=int((c - abiertas.esp).dt.days.max()) if len(abiertas) else 0,
            cuotas_con_pago_parcial=int(((p.f1 <= c) & (p.fc.isna() | (p.fc > c))).sum()),
            dias_desde_ultimo_pago=(c - comp.fc.max()).days if len(comp) else np.nan,
            cuotas_refinanciadas=cuotas_refinanciadas, cuotas_fraccionadas=cuotas_fraccionadas, cuotas_refinanciadas_o_fraccionadas=cuotas_refinanciadas + cuotas_fraccionadas,
            antiguedad_en_cuotas=int(p.n.max()) if len(p) else int(g.n.min()),
            proximas_cuotas_pagadas_por_adelantado=int((w.fc <= c).sum()),
            proximas_cuotas_con_pago_parcial=int(((w.f1 <= c) & (w.fc.isna() | (w.fc > c))).sum()),
            proximas_cuotas_por_vencer=len(w)))
    return pd.DataFrame(filas)
""")

md("""## 4. Variables candidatas de GPS
Se calculan desde la tabla diaria por vehículo (`src/gps_diario.py`: viajes, paradas, km, horas, eventos por día, hora de Lima), **solo con días ≤ corte**. Reglas del reto:
- **Sin señal ≠ sin uso.** "Sin uso" solo cuenta días con buena cobertura y casi 0 km; los días sin reportes van aparte en `dias_sin_senal_ultimas_2_semanas`.
- Si la última semana tiene menos de 5 días descargados, las variables quedan vacías (no se inventan).

| Variable | Definición | Sentido | Hipótesis de negocio |
|---|---|---|---|
| `km_por_dia_ultima_semana` | Km por día, última semana | − | El vehículo es su herramienta de trabajo: más uso, más ingreso |
| `horas_en_movimiento_por_dia_ultima_semana` | Horas en movimiento por día, última semana | − | Idem |
| `viajes_por_dia_ultima_semana` | Viajes por día, última semana | − | Idem |
| `horas_de_noche_por_dia_ultima_semana` | Horas manejadas entre 22:00 y 06:00 por día | + | **Hipótesis ajustada con los datos (30 nov):** el equipo supuso «−» (el trabajo nocturno paga más), pero no era un dato de Millennium; en sep-oct los vehículos con más manejo nocturno se atrasan más (Spearman +0.11, Gini 0.14). Se cambió a «+». Se describe el vehículo, no a la persona |
| `dias_sin_uso_ultimas_2_semanas` | Días con señal pero sin moverse (< 1 km), últimas 2 semanas | + | Vehículo parado = no genera ingreso |
| `dias_sin_senal_ultimas_2_semanas` | Días sin reportes, últimas 2 semanas | + | GPS apagado o desconectado |
| `km_frente_a_su_normal` | Km/día de la última semana ÷ su promedio de antes | − | Trabaja menos que lo habitual (se compara contra sí mismo) |
| `horas_frente_a_su_normal` | Horas en movimiento/día de la última semana ÷ su promedio de antes | − | Idem |
| `parada_mas_larga_horas_ultima_semana` | Parada más larga de la última semana (horas) | + | Paradas largas = días sin trabajar |
| `alertas_fuera_de_linea_ultima_semana` | Alertas "fuera de línea" de la última semana | + | Desconexión del equipo |
| `frenados_bruscos_cada_100_km` | Frenados bruscos cada 100 km | 0 | Estilo de manejo; sin hipótesis clara |
| `aceleraciones_bruscas_cada_100_km` | Aceleraciones bruscas cada 100 km | 0 | Idem |
| `giros_bruscos_cada_100_km` | Giros bruscos cada 100 km | 0 | Idem |
| `excesos_de_velocidad_ultima_semana` | Alertas de exceso de velocidad, última semana | 0 | Idem |
| `alertas_de_impacto_ultima_semana` | Alertas de impacto, última semana | 0 | Un choque puede dejar el vehículo parado |
| `dias_trabajados_ultima_semana` | Días con 20 km o más en la última semana (solo días con buena señal, llevado a 7 días) | − | Cuántos días trabajó el vehículo |
| `dias_trabajados_frente_a_su_normal` | Días trabajados de la última semana ÷ su promedio semanal anterior | − | Trabaja menos días que lo habitual |
| `km_ultimas_2_semanas_frente_a_su_normal` | Km/día de las últimas 2 semanas ÷ su promedio anterior | − | Caída de uso más sostenida que la de 1 semana |
| `km_frente_a_semana_anterior` | Km/día de la última semana ÷ los de la semana previa | − | Caída reciente y brusca |
| `tendencia_km_4_semanas` | Pendiente de los km semanales de las últimas 4 semanas (relativa a su promedio) | − | Uso que viene bajando |
| `irregularidad_km_diaria_2_semanas` | Variación de los km diarios en 2 semanas (desviación ÷ promedio) | + | Trabajo irregular, ingresos inestables |
| `porcentaje_manejo_nocturno_ultima_semana` | % del tiempo en movimiento de la última semana que fue entre 22:00 y 06:00 | + | Agregada el 30 nov tras ver que el manejo nocturno sube el riesgo: mide qué parte del trabajo del vehículo es de noche, no cuánto trabaja |
| `porcentaje_km_fin_de_semana` | % de los km de 2 semanas recorridos en sábado y domingo | 0 | Sin hipótesis clara |
| `desconexiones_del_gps_ultimas_4_semanas` | Veces que el GPS fue desconectado, últimas 4 semanas: "Posible Manipulación" seguida de "Energía Externa Desconectada" en ≤ 60 s | + | Millennium (29 nov): esa cadena indica que casi seguro alguien desconectó el GPS |

"Su promedio de antes" = días previos a la última semana (desde el 1 sep).

**Campos de la API que no entran al embudo (descarte previo, con motivo):**

| Campo | Motivo |
|---|---|
| Coordenadas (`lat`, `lng`), `address`, `positions` | El reto prohíbe reconstruir domicilios o rutinas (Ley 29733) |
| Evento "Posible Manipulación" (conteo suelto) | Millennium (29 nov): se dispara con el vehículo apagado y vibraciones (el conductor esperando adentro, camiones cerca). No recomienda usarlo solo. Además aparece decenas de veces por día en casi todos los vehículos (evidencia abajo). Solo se usa dentro de la cadena `desconexiones_del_gps_ultimas_4_semanas` |
| Sensores de las posiciones (batería, señal, odómetro, `Bloqueo`) | No están en la tabla diaria. `Bloqueo` queda pendiente de revisar con la descarga completa |""")
code("""
# Evidencia del descarte de "Posible Manipulacion": si aparece igual en todos los vehiculos, no puede distinguir a nadie
por_veh = gdia.groupby("vehiculo").ev_manip.mean()
print(f"'Posible Manipulacion': {gdia.ev_manip.mean():.1f} alertas por dia en promedio | vehiculos con alertas casi todos los dias: "
      f"{(gdia.assign(t=gdia.ev_manip > 0).groupby('vehiculo').t.mean() > .8).mean():.0%} | mediana por vehiculo: {por_veh.median():.1f}/dia")
cad = gdia.groupby("vehiculo").ev_desconexion.sum()
print(f"Cadena manipulacion -> energia desconectada (<= 60 s): {int(cad.sum())} veces en {(cad > 0).sum()} de {len(cad)} vehiculos "
      f"| energia desconectada sin cadena: {int(gdia.ev_energia.sum() - cad.sum())}")

SENTIDO_GPS = dict(km_por_dia_ultima_semana=-1, horas_en_movimiento_por_dia_ultima_semana=-1, viajes_por_dia_ultima_semana=-1, horas_de_noche_por_dia_ultima_semana=1, dias_sin_uso_ultimas_2_semanas=1,
                   dias_sin_senal_ultimas_2_semanas=1, km_frente_a_su_normal=-1, horas_frente_a_su_normal=-1, parada_mas_larga_horas_ultima_semana=1, alertas_fuera_de_linea_ultima_semana=1,
                   frenados_bruscos_cada_100_km=0, aceleraciones_bruscas_cada_100_km=0, giros_bruscos_cada_100_km=0, excesos_de_velocidad_ultima_semana=0, alertas_de_impacto_ultima_semana=0,
                   desconexiones_del_gps_ultimas_4_semanas=1,
                   dias_trabajados_ultima_semana=-1, dias_trabajados_frente_a_su_normal=-1, km_ultimas_2_semanas_frente_a_su_normal=-1,
                   km_frente_a_semana_anterior=-1, tendencia_km_4_semanas=-1, irregularidad_km_diaria_2_semanas=1, porcentaje_km_fin_de_semana=0,
                   porcentaje_manejo_nocturno_ultima_semana=1)
BUENA_SENAL, KM_DIA_TRABAJADO, KM_NORMAL_MINIMO, TOPE_RAZON = 0.8, 20, 10, 3.0   # auditoria 30 nov: sin senal != sin uso, razones acotadas

def vars_gps_vehiculo(g, c):
    c = min(c, ULTIMO_DIA_GPS)
    w7 = g[(g.fecha > c - pd.Timedelta(days=7)) & (g.fecha <= c)]
    w14 = g[(g.fecha > c - pd.Timedelta(days=14)) & (g.fecha <= c)]
    w28 = g[(g.fecha > c - pd.Timedelta(days=28)) & (g.fecha <= c)]
    dias14 = (c - max(c - pd.Timedelta(days=13), PRIMER_DIA_GPS)).days + 1   # dias de la ventana con GPS disponible
    if len(w7) < 5: return None
    b7, b14, b28 = (w[w.cobertura >= BUENA_SENAL] for w in (w7, w14, w28))   # solo dias con buena senal: sin senal != sin uso
    antes = g[(g.fecha <= c - pd.Timedelta(days=7)) & (g.cobertura >= BUENA_SENAL)]
    antes14 = g[(g.fecha <= c - pd.Timedelta(days=14)) & (g.cobertura >= BUENA_SENAL)]
    prev7 = g[(g.fecha > c - pd.Timedelta(days=14)) & (g.fecha <= c - pd.Timedelta(days=7)) & (g.cobertura >= BUENA_SENAL)]
    def razon(a, b, minimo):
        return float(np.clip(a / b, 0, TOPE_RAZON)) if (a == a and b == b and b >= minimo) else np.nan
    km7 = b7.km.mean() if len(b7) >= 4 else np.nan
    base_km = antes.km.mean() if len(antes) >= 5 else np.nan
    base_h = antes.seg_mov.mean() if len(antes) >= 5 else np.nan
    trab7 = (b7.km >= KM_DIA_TRABAJADO).mean() * 7 if len(b7) >= 4 else np.nan
    base_trab = (antes.km >= KM_DIA_TRABAJADO).mean() * 7 if len(antes) >= 5 else np.nan
    semanas = [b28[(b28.fecha > c - pd.Timedelta(days=7 * (k + 1))) & (b28.fecha <= c - pd.Timedelta(days=7 * k))].km.mean() for k in range(4)][::-1]
    semanas = [x for x in semanas if x == x]
    tend = (np.polyfit(range(len(semanas)), semanas, 1)[0] / np.mean(semanas)) if len(semanas) >= 3 and np.mean(semanas) >= KM_NORMAL_MINIMO else np.nan
    finde = b14.fecha.dt.dayofweek >= 5
    return dict(
        km_por_dia_ultima_semana=km7, horas_en_movimiento_por_dia_ultima_semana=b7.seg_mov.mean() / 3600 if len(b7) >= 4 else np.nan,
        viajes_por_dia_ultima_semana=b7.viajes.mean() if len(b7) >= 4 else np.nan,
        horas_de_noche_por_dia_ultima_semana=b7.seg_noche.mean() / 3600 if len(b7) >= 4 else np.nan,
        dias_sin_uso_ultimas_2_semanas=int((b14.km < 1).sum()),
        dias_sin_senal_ultimas_2_semanas=int((w14.cobertura < 0.5).sum()) + (dias14 - len(w14)),
        km_frente_a_su_normal=razon(km7, base_km, KM_NORMAL_MINIMO),
        horas_frente_a_su_normal=razon(b7.seg_mov.mean() if len(b7) >= 4 else np.nan, base_h, 1800),
        parada_mas_larga_horas_ultima_semana=w7.par_max_h.max(), alertas_fuera_de_linea_ultima_semana=int(w7.ev_offline.sum()),
        frenados_bruscos_cada_100_km=w7.ev_frenado.sum() / max(w7.km.sum(), 1) * 100, aceleraciones_bruscas_cada_100_km=w7.ev_acel.sum() / max(w7.km.sum(), 1) * 100,
        giros_bruscos_cada_100_km=w7.ev_giro.sum() / max(w7.km.sum(), 1) * 100, excesos_de_velocidad_ultima_semana=int(w7.ev_exceso_vel.sum()),
        alertas_de_impacto_ultima_semana=int(w7.ev_crash.sum()), desconexiones_del_gps_ultimas_4_semanas=int(w28.ev_desconexion.sum()),
        dias_trabajados_ultima_semana=trab7, dias_trabajados_frente_a_su_normal=razon(trab7, base_trab, 1),
        km_ultimas_2_semanas_frente_a_su_normal=razon(b14.km.mean() if len(b14) >= 8 else np.nan, antes14.km.mean() if len(antes14) >= 5 else np.nan, KM_NORMAL_MINIMO),
        km_frente_a_semana_anterior=razon(km7, prev7.km.mean() if len(prev7) >= 4 else np.nan, KM_NORMAL_MINIMO),
        tendencia_km_4_semanas=tend,
        irregularidad_km_diaria_2_semanas=(b14.km.std() / b14.km.mean()) if len(b14) >= 8 and b14.km.mean() >= KM_NORMAL_MINIMO else np.nan,
        porcentaje_km_fin_de_semana=(b14.km[finde].sum() / b14.km.sum()) if len(b14) >= 8 and b14.km.sum() > 0 else np.nan,
        porcentaje_manejo_nocturno_ultima_semana=(b7.seg_noche.sum() / b7.seg_mov.sum()) if len(b7) >= 4 and b7.seg_mov.sum() >= 3600 else np.nan)

def vars_gps(c):
    filas = [dict(cli=cli, **f) for cli, g in gdia.groupby("cli") if (f := vars_gps_vehiculo(g, c))]
    return pd.DataFrame(filas, columns=["cli"] + list(SENTIDO_GPS))
""")

md("""## 5. Dataset unido
Una fila por **contrato × fecha de corte**: pagos + GPS + etiqueta. Se une por contrato (el Código de unidad del Excel es el del GPS, relación 1 a 1).""")
code("""
SENTIDO = {**SENTIDO_PAGOS, **SENTIDO_GPS}
VARS_PAGOS, VARS_GPS = list(SENTIDO_PAGOS), list(SENTIDO_GPS); VARS = VARS_PAGOS + VARS_GPS

def armar(c, con_y=True):
    f = vars_pagos(d, c).merge(vars_gps(c), on="cli", how="left")
    if con_y:
        f = f.merge(etiqueta(d, c), on="cli", how="left"); f["y"] = f.y.fillna(False).astype(int)
    f.insert(2, "fecha_corte", c)
    return f[f.proximas_cuotas_por_vencer > 0]

D = pd.concat([armar(c) for c in cortes], ignore_index=True)
con_gps = D.groupby("cli")[VARS_GPS].apply(lambda x: x.notna().any(axis=None))
print(f"contratos con GPS: {con_gps.sum()} de {len(con_gps)}")
if SOLO_CONTRATOS_CON_GPS:
    D = D[D.cli.isin(con_gps[con_gps].index)].reset_index(drop=True)
D.to_csv(RAIZ / "data/procesado/dataset_modelado.csv", index=False)     # en data/: no se sube al repositorio
print("dataset:", D.shape, "| columnas:", len(D.columns))
print(D.groupby("fecha_corte").y.agg(contratos="size", tasa_malos="mean").round(3).to_string())
D.head(3)
""")

md("""### Prueba anti-fuga: ninguna variable usa información futura
Para un corte `c` se borra todo lo que ocurrió después de `c` (pagos con fecha posterior y días de GPS posteriores) y se recalculan las 33 variables. Si alguna mirara el futuro, su valor cambiaría y la prueba falla.""")
code("""
def prueba_sin_futuro(c):
    global gdia
    a = vars_pagos(d, c).merge(vars_gps(c), on="cli", how="left").set_index("cli")[VARS]   # con TODOS los datos
    d_cortado = d.copy()
    d_cortado.loc[d_cortado.fc > c, "fc"] = pd.NaT                  # pagos completados despues del corte: no se conocian
    d_cortado.loc[d_cortado.f1 > c, "f1"] = pd.NaT                  # primeros pagos despues del corte: no se conocian
    d_cortado.loc[d_cortado.esp + pd.Timedelta(days=DIAS_REFI_CONOCIDA) > c, "refi"] = False   # refinanciacion aun no conocida
    d_cortado.loc[d_cortado.f1.isna(), "frac"] = False              # fraccionada se conoce desde el primer pago
    original, gdia = gdia, gdia[gdia.fecha <= min(c, ULTIMO_DIA_GPS)]   # GPS: se borran los dias posteriores
    try:
        b = vars_pagos(d_cortado, c).merge(vars_gps(c), on="cli", how="left").set_index("cli")[VARS]
    finally:
        gdia = original
    return [v for v in VARS if not np.allclose(a[v].astype(float), b.loc[a.index, v].astype(float), equal_nan=True)]

for c in [pd.Timestamp("2026-09-20"), pd.Timestamp("2026-10-04"), pd.Timestamp("2026-10-11")]:
    dif = prueba_sin_futuro(c)
    print(c.date(), "-> OK: ninguna de las", len(VARS), "variables usa informacion posterior al corte" if not dif else f"-> FUGA en: {dif}")
    assert not dif
""")

md("""## 6. Split: train / test / OOT
Un contrato aparece en varios cortes; un split aleatorio por filas filtraría información. Por eso:

| Muestra | Qué contiene |
|---|---|
| `train` / `test` | Cortes 13 sep → 4 oct, **partidos por contrato** (70/30) y **estratificados** por comportamiento (nunca / a veces / siempre malo) |
| `oot` | Corte del 11 oct, solo contratos de test (futuro y nunca vistos) |
| `prediccion` | Corte oficial del 1 nov (sección 10) |""")
code("""
CORTES_DESARROLLO = [pd.Timestamp(x) for x in ["2026-09-13", "2026-09-20", "2026-09-27", "2026-10-04"]]
CORTE_OOT = pd.Timestamp("2026-10-11")
dev = D[D.fecha_corte.isin(CORTES_DESARROLLO)]
tasa_c = dev.groupby("cli").y.mean()
estrato = pd.cut(tasa_c, [-.01, 0, .99, 1], labels=["nunca", "a_veces", "siempre"])
cli_tr, cli_te = map(set, train_test_split(np.asarray(tasa_c.index, dtype=object), test_size=.30, stratify=estrato, random_state=SEMILLA))
train = dev[dev.cli.isin(cli_tr)].reset_index(drop=True)
test = dev[dev.cli.isin(cli_te)].reset_index(drop=True)
oot = D[(D.fecha_corte == CORTE_OOT) & D.cli.isin(cli_te)].reset_index(drop=True)
assert not (set(train.cli) & set(test.cli)) and not (set(train.cli) & set(oot.cli)), "fuga: contratos repetidos"
print(pd.DataFrame({"filas": [len(train), len(test), len(oot)], "contratos": [train.cli.nunique(), test.cli.nunique(), oot.cli.nunique()],
                    "tasa_malos": [train.y.mean(), test.y.mean(), oot.y.mean()]}, index=["train", "test", "oot"]).round(3))
""")

md("## Funciones de métricas")
code("""
def gini(y, p): return 2 * roc_auc_score(y, p) - 1
def ks(y, p):
    df = pd.DataFrame({"y": y, "p": p}).sort_values("p", ascending=False)
    return float(np.max(np.abs(np.cumsum(df.y) / df.y.sum() - np.cumsum(1 - df.y) / (1 - df.y).sum())))
def recall_top(y, p, k=PCT_PRIORIZAR):
    \"\"\"% de los malos reales que caen en el top k% de riesgo.\"\"\"
    y, p = np.asarray(y), np.asarray(p); n = max(1, int(round(len(y) * k)))
    return y[np.argsort(-p, kind="stable")[:n]].sum() / y.sum()
def techo(y, k=PCT_PRIORIZAR):
    y = np.asarray(y); n = max(1, int(round(len(y) * k))); return min(n, y.sum()) / y.sum()
def psi(ref, act, bins=10):
    ref, act = pd.Series(ref).dropna(), pd.Series(act).dropna()
    if len(ref) < 10 or len(act) < 10: return np.nan
    q = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(q) < 3: return 0.0
    q[0], q[-1] = -np.inf, np.inf
    a, b = np.histogram(ref, q)[0] / len(ref), np.histogram(act, q)[0] / len(act)
    a, b = np.clip(a, 1e-4, None), np.clip(b, 1e-4, None)
    return float(np.sum((b - a) * np.log(b / a)))
def iv(x, y, bins=5):
    df = pd.DataFrame({"x": x, "y": y}).dropna()
    g = df.x if df.x.nunique() <= bins else pd.qcut(df.x, bins, duplicates="drop")
    if g.nunique() < 2: return 0.0
    t = df.groupby(g, observed=True).y.agg(["sum", "count"]); b, gd = t["sum"], t["count"] - t["sum"]
    pb, pg = np.clip(b / b.sum(), 1e-4, None), np.clip(gd / gd.sum(), 1e-4, None)
    return float(((pg - pb) * np.log(pg / pb)).sum())
def gini_var(x, y):
    m = x.notna(); return abs(gini(y[m], x[m])) if m.sum() > 10 and y[m].nunique() > 1 else 0.0
def bootstrap_ic(y, p, fn, grupos, B=500):
    rng = np.random.default_rng(SEMILLA); y, p = np.asarray(y), np.asarray(p)
    idx = pd.Series(np.asarray(grupos)).groupby(np.asarray(grupos)).indices; claves = list(idx); v = []
    for _ in range(B):
        i = np.concatenate([idx[claves[s]] for s in rng.choice(len(claves), len(claves))])
        if 0 < y[i].sum() < len(i): v.append(fn(y[i], p[i]))
    return float(np.quantile(v, .025)), float(np.quantile(v, .975))
""")

md("""## 7. Embudo de variables
Todas las candidatas (pagos y GPS) pasan por los mismos filtros, en este orden. **Ninguna se elimina a mano:** la columna `motivo` dice en qué filtro se cayó cada una.

| Filtro | Se descarta si… | Por qué |
|---|---|---|
| 1. Nulos | > 75% vacía en train | No hay datos suficientes |
| 2. Dominancia | Un solo valor ocupa > 85% | Casi no varía: no puede separar buenos de malos |
| 3. Variabilidad | Coeficiente de variación < 0.04 | Idem |
| 4. Estabilidad | PSI entre el primer corte (13 sep) y el último (11 oct) > 0.50, todos los contratos | Cambia demasiado en el tiempo. *Adaptación:* Data Lab usa 0.20, pero aquí las variables acumuladas crecen con el calendario por construcción |
| 5. Poder predictivo | Gini < 0.03 en train o en test, o IV < 0.02 | No ayuda a predecir (o no se sostiene fuera de train) |
| 6. Sentido de negocio | El signo observado contradice la hipótesis | No se puede explicar ni defender |
| 7. Correlación | \\|rho\\| > 0.85 con otra que pasa y tiene más Gini en train | Redundante. Se desempata por Gini porque mide la capacidad de ordenar contratos, que es lo que se evalúa (el IV se calcula en 5 tramos y favorece variables con muchos ceros) |
| 8. Signo en el modelo | Su coeficiente en la logística sale contrario a la hipótesis | Se vuelve inexplicable en conjunto (sección 8) |

IV > 0.50 no descarta, pero se marca para revisar posible fuga de información.""")
code("""
def embudo(vars_, tr, te, oo, base=None):
    base = D if base is None else base       # base: dataset con todos los cortes (para la estabilidad / PSI)
    f = pd.DataFrame(index=vars_)
    f["origen"] = ["pagos" if v in SENTIDO_PAGOS else "cuota" if v in globals().get("SENTIDO_CUOTA", {}) else "gps" for v in vars_]
    f["sentido"] = [SENTIDO[v] for v in vars_]
    f["nulos"] = tr[vars_].isna().mean()
    f["dominancia"] = [tr[v].round(2).value_counts(normalize=True, dropna=True).iloc[0] if tr[v].notna().any() else 1 for v in vars_]
    f["cv"] = (tr[vars_].std() / tr[vars_].mean().abs().replace(0, np.nan)).abs()
    # estabilidad: distribucion de la variable en el primer corte vs el ultimo corte con etiqueta, todos los contratos (no usa y)
    ini, fin_ = base[base.fecha_corte == CORTES_DESARROLLO[0]], base[base.fecha_corte == CORTE_OOT]
    f["psi"] = [psi(ini[v], fin_[v], bins=5) for v in vars_]
    f["gini_train"] = [gini_var(tr[v], tr.y) for v in vars_]; f["gini_test"] = [gini_var(te[v], te.y) for v in vars_]
    f["iv"] = [iv(tr[v], tr.y) for v in vars_]
    f["spearman"] = [spearmanr(tr[v], tr.y, nan_policy="omit")[0] for v in vars_]
    f["motivo"] = ""
    def caer(v, txt):
        if not f.at[v, "motivo"]: f.at[v, "motivo"] = txt
    for v in vars_:
        r = f.loc[v]
        if r.nulos > MAX_NULOS: caer(v, f"1. nulos: {r.nulos:.0%} vacia")
        if r.dominancia > MAX_DOMINANCIA: caer(v, f"2. dominancia: un valor ocupa {r.dominancia:.0%}")
        if r.cv == r.cv and r.cv < MIN_CV: caer(v, f"3. variabilidad: CV {r.cv:.3f}")
        if r.psi == r.psi and r.psi > PSI_DESCARTE: caer(v, f"4. inestable: PSI {r.psi:.2f}")
        if r.gini_train < MIN_GINI or r.gini_test < MIN_GINI or r.iv < MIN_IV:
            caer(v, f"5. sin poder predictivo: Gini train {r.gini_train:.3f} / test {r.gini_test:.3f}, IV {r.iv:.3f}")
        if r.sentido != 0 and r.spearman == r.spearman and np.sign(r.spearman) != r.sentido:
            caer(v, f"6. sentido contrario: esperado {'+' if r.sentido > 0 else '-'}, observado {'+' if r.spearman > 0 else '-'}")
    pasan = f[f.motivo == ""].sort_values("gini_train", ascending=False).index.tolist(); sel = []   # entre dos parecidas gana la que mejor ordena (Gini), que es lo que se evalua
    for v in pasan:
        par = [u for u in sel if abs(spearmanr(tr[v], tr[u], nan_policy="omit")[0]) > MAX_CORR]
        if par: caer(v, f"7. correlacionada con {par[0]}")
        else: sel.append(v)
    f["revisar_fuga"] = f.iv > IV_REVISAR
    return f, sel

funnel, pasan_7 = embudo(VARS, train, test, oot)
""")

md("""## 8. Modelo: regresión logística
Una sola regresión logística (variables estandarizadas): estable con pocos datos y cada coeficiente se lee directo, así el agente puede explicar el riesgo.

**Filtro 8 del embudo:** si el coeficiente de una variable sale con signo contrario a su hipótesis (pasa cuando dos variables se pisan), se quita la más débil de esas y se reentrena.

Se entrenan dos modelos con el mismo procedimiento:
- **Solo pagos** (línea base: lo que ya se haría sin GPS).
- **Pagos + GPS** (la propuesta del reto).""")
code("""
def logistica():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=0.3, max_iter=2000))

def ajustar(sel, f, tr):
    sel = list(sel)
    while sel:
        m = logistica().fit(tr[sel], tr.y); coef = pd.Series(m[-1].coef_[0], index=sel)
        malas = [v for v in sel if SENTIDO[v] != 0 and np.sign(coef[v]) != SENTIDO[v]]
        if not malas: return m, sel, coef
        v = min(malas, key=lambda x: abs(coef[x])); sel.remove(v)
        if f is not None: f.at[v, "motivo"] = f"8. signo contrario en el modelo (coef {coef[v]:+.3f})"
    raise ValueError("ninguna variable sobrevive")

# El signo tambien debe sostenerse al entrenar con todos los cortes con etiqueta, igual que el modelo final de la seccion 10.
# Si una variable lo invierte, no aporta (coeficiente cercano a 0) y daria razones sin logica al asesor: se quita (filtro 8).
# Nota: este control mira el corte OOT solo para revisar signos; no elige variables por su desempeno en el OOT.
DEV_TODOS = D[D.fecha_corte <= CORTE_OOT]
_, SELECCION, _ = ajustar(pasan_7, funnel, train)
_, SELECCION, _ = ajustar(SELECCION, funnel, DEV_TODOS)
modelo_full, SELECCION, coef_full = ajustar(SELECCION, funnel, train)
funnel.loc[SELECCION, "motivo"] = "SELECCIONADA"
pasan_pagos = [v for v in pasan_7 if v in SENTIDO_PAGOS]
_, SEL_PAGOS, _ = ajustar(pasan_pagos, None, train)
_, SEL_PAGOS, _ = ajustar(SEL_PAGOS, None, DEV_TODOS)
modelo_pagos, SEL_PAGOS, coef_pagos = ajustar(SEL_PAGOS, None, train)

cols = ["origen", "sentido", "nulos", "dominancia", "psi", "gini_train", "gini_test", "iv", "spearman", "motivo"]
pd.set_option("display.max_colwidth", 90)
print(f"EMBUDO: {len(VARS)} candidatas ({len(VARS_PAGOS)} pagos + {len(VARS_GPS)} GPS) -> {len(SELECCION)} seleccionadas\\n")
print(funnel[cols].round(3).sort_values(["origen", "motivo"]).to_string())
funnel.round(4).to_csv(SALIDAS / "funnel_variables.csv")
print("\\nSELECCION (pagos + GPS):", SELECCION); print("SELECCION (solo pagos): ", SEL_PAGOS)
print("\\nCoeficientes (variables estandarizadas; + sube el riesgo):"); print(coef_full.sort_values(ascending=False).round(3).to_string())
""")

md("""## 9. Validación
Mismas métricas para los dos modelos en test y OOT: **% de malos capturados en el top 20%** (con intervalo por bootstrap de contratos), Gini y KS. Luego un 10-fold por contrato como respaldo (cada contrato se puntúa con un modelo que no lo vio).""")
code("""
filas = []
for nom, m, sel in [("solo_pagos", modelo_pagos, SEL_PAGOS), ("pagos_gps", modelo_full, SELECCION)]:
    for etq, df in [("train", train), ("test", test), ("oot", oot)]:
        p = m.predict_proba(df[sel])[:, 1]
        lo, hi = bootstrap_ic(df.y, p, recall_top, df.cli) if etq != "train" else (np.nan, np.nan)
        filas.append(dict(modelo=nom, muestra=etq, top20=recall_top(df.y, p), ic_lo=lo, ic_hi=hi, techo=techo(df.y), gini=gini(df.y, p), ks=ks(df.y, p)))
val = pd.DataFrame(filas); print(val.round(3).to_string(index=False)); val.to_csv(SALIDAS / "evaluacion_modelos.csv", index=False)
""")
code("""
# 10-fold por contrato, estratificado (respaldo: con pocos contratos el test depende de pocas filas)
dev_all = D[D.fecha_corte <= CORTE_OOT].reset_index(drop=True)
tasa_a = dev_all.groupby("cli").y.mean(); est_a = pd.cut(tasa_a, [-.01, 0, .99, 1], labels=["nunca", "a_veces", "siempre"])
nf = int(max(2, min(10, est_a.value_counts().min())))
oof = {k: pd.Series(np.nan, index=dev_all.index) for k in ["solo_pagos", "pagos_gps"]}
for i_tr, i_va in StratifiedKFold(n_splits=nf, shuffle=True, random_state=SEMILLA).split(np.asarray(tasa_a.index, dtype=object), est_a):
    a, b = dev_all[dev_all.cli.isin(np.asarray(tasa_a.index, dtype=object)[i_tr])], dev_all[dev_all.cli.isin(np.asarray(tasa_a.index, dtype=object)[i_va])]
    for k, sel in [("solo_pagos", SEL_PAGOS), ("pagos_gps", SELECCION)]:
        oof[k].loc[b.index] = logistica().fit(a[sel], a.y).predict_proba(b[sel])[:, 1]
cv = pd.DataFrame([dict(modelo=k, top20=recall_top(dev_all.y, p), ic95="[{:.2f}, {:.2f}]".format(*bootstrap_ic(dev_all.y, p, recall_top, dev_all.cli)),
                        gini=gini(dev_all.y, p)) for k, p in oof.items()])
print(f"{nf}-fold por contrato | {dev_all.cli.nunique()} contratos | techo top20 = {techo(dev_all.y):.3f}"); print(cv.round(3).to_string(index=False))
cv.to_csv(SALIDAS / "validacion_10fold.csv", index=False)
""")
code("""
# Calibracion en OOT (intervalo de Jeffreys por quintil de riesgo)
p = modelo_full.predict_proba(oot[SELECCION])[:, 1]
t = pd.DataFrame({"y": oot.y, "p": p}); t["quintil"] = pd.qcut(t.p.rank(method="first", ascending=False), 5, labels=range(1, 6))
t = t.groupby("quintil", observed=True).agg(contratos=("y", "size"), malos=("y", "sum"), prob_media=("p", "mean"))
t["tasa_real"] = t.malos / t.contratos
t["ic_inf"] = beta.ppf(.025, t.malos + .5, t.contratos - t.malos + .5); t["ic_sup"] = beta.ppf(.975, t.malos + .5, t.contratos - t.malos + .5)
t["lectura"] = np.where(t.prob_media > t.ic_sup, "sobrestima", np.where(t.prob_media < t.ic_inf, "subestima", "calibrado"))
print(t.round(3).to_string())
""")

md("""## 10. Predicción oficial (corte 1 nov) y razones por contrato
El modelo final se reentrena con todos los cortes con etiqueta (13 sep → 11 oct) y se aplica al corte del 1 nov. **Formato oficial:** una fila por contrato con cuotas del 2 al 15 nov (492), columnas `codigo_cliente`, `fecha_corte`, `probabilidad`.

Además se guardan las **2 razones principales** de cada contrato (las variables que más suben su riesgo frente al promedio). Esto es lo que usa el agente para explicar: el modelo decide el riesgo, el agente solo lo explica.""")
code("""
TODO = D[D.fecha_corte <= CORTE_OOT]
final, sel_final, coef_final = ajustar(SELECCION, None, TODO)
if sel_final != SELECCION:
    print("Aviso: con todos los cortes se quitan por signo:", [v for v in SELECCION if v not in sel_final]); SELECCION = sel_final
print("Coeficientes del modelo final:", coef_final.round(3).to_dict())
F = armar(CORTE_DATOS, con_y=False).reset_index(drop=True)
F["probabilidad"] = final.predict_proba(F[SELECCION])[:, 1].round(4)
entrega = (F.rename(columns={"cli": "codigo_cliente"}).assign(fecha_corte=CORTE_DATOS.strftime("%Y-%m-%d"))
           [["codigo_cliente", "fecha_corte", "probabilidad"]].sort_values("codigo_cliente").reset_index(drop=True))
assert entrega.codigo_cliente.is_unique and entrega.probabilidad.between(0, 1).all()
# Control contra la plantilla oficial de Millennium (confidencial: vive en data/, que no se sube al repositorio)
PLANTILLA = RAIZ / "data/plantilla_predicciones.csv"
if PLANTILLA.exists():
    plantilla = pd.read_csv(PLANTILLA)
    assert list(entrega.columns) == list(plantilla.columns), "columnas distintas a la plantilla"
    assert list(entrega.codigo_cliente) == list(plantilla.codigo_cliente), "clientes u orden distintos a la plantilla"
    assert (entrega.fecha_corte == plantilla.fecha_corte).all(), "fecha de corte distinta a la plantilla"
    print("Control contra la plantilla de Millennium: OK (mismas columnas, mismos", len(plantilla), "clientes, mismo orden)")
else:
    print("Aviso: falta data/plantilla_predicciones.csv; no se comparo contra la plantilla")
entrega.to_csv(SALIDAS / "predicciones_contrato.csv", index=False, lineterminator="\\n")   # entregable 1 (nombre oficial desde el 30 nov)
entrega.to_csv(SALIDAS / "prediccion_1nov.csv", index=False)         # copia con el nombre anterior: la lee src/generar_archivos_app.py
json.dump({"fecha_generacion": pd.Timestamp.now().isoformat(timespec="seconds"), "variables_del_modelo": SELECCION,
           **{k: v for k, v in REGLAS.items() if k in ("fecha_corte", "umbral_dias_atraso", "horizonte_dias", "pct_priorizado", "modelo")}},
          open(SALIDAS / "reglas_usadas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("filas:", len(entrega), "| contratos sin GPS en el corte:", int(F[VARS_GPS].isna().all(axis=1).sum()),
      "| probabilidad media:", round(entrega.probabilidad.mean(), 3))

# Razones: aporte de cada variable = coeficiente x valor estandarizado (positivo = sube el riesgo)
imp, esc, lr = final[0], final[1], final[2]
z = pd.DataFrame(esc.transform(imp.transform(F[SELECCION])), columns=SELECCION)
aporte = z * lr.coef_[0]
top = aporte.apply(lambda r: [v for v in r.sort_values(ascending=False).index[:2] if r[v] > 0] or [r.idxmax()], axis=1)   # solo razones que suben el riesgo
EXPLICA = {k: v for k, v in json.loads((RAIZ / "config/explicaciones_variables.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
faltan = [v for v in VARS if v not in EXPLICA]
assert not faltan, f"faltan explicaciones en config/explicaciones_variables.json: {faltan}"

def explicar(var, valor):
    # Frase para el asesor: describe el vehiculo o el contrato, nunca a la persona
    if var == "" or valor != valor: return "Sin datos del GPS para este vehículo" if var in VARS_GPS else ""
    e = EXPLICA[var]; t = e["tipo"]
    if t == "razon": return e["plantilla"].format(pct=round(abs(1 - valor) * 100), dir="menos" if valor < 1 else "más")
    if t == "tendencia": return e["plantilla"].format(pct=round(abs(valor) * 100), dir="bajando" if valor < 0 else "subiendo")
    if "plantilla_1" in e and round(valor) == 1: return e["plantilla_1"]
    return e["plantilla"].format(v=valor, p=valor * 100)

razones = pd.DataFrame({"codigo_cliente": F.cli, "probabilidad": F.probabilidad,
                        "razon_1": [t[0] for t in top], "razon_2": [t[1] if len(t) > 1 else "" for t in top]})
razones["explicacion_1"] = [explicar(r, F.at[i, r]) if r else "" for i, r in zip(F.index, razones.razon_1)]
razones["explicacion_2"] = [explicar(r, F.at[i, r]) if r else "" for i, r in zip(F.index, razones.razon_2)]
for v in SELECCION: razones[v] = F[v].round(2)
razones.sort_values("probabilidad", ascending=False).to_csv(SALIDAS / "razones_1nov.csv", index=False)
razones.sort_values("probabilidad", ascending=False).head()
""")

md("""## 12. Entregable 2: predicción por cuota (cambio de regla del 30 nov)
**La regla nueva de Millennium:** para cada contrato **al día** al 1 nov, la probabilidad de que **cada una** de sus dos cuotas del 2 al 15 nov se pague con 7 días o más de atraso o siga impaga al 30 nov. Quedan fuera los contratos en mora: los que al 1 nov tenían alguna cuota con fecha esperada hasta el 25 oct sin completar (incluidas las refinanciadas). Se puede usar una **semana adicional de GPS (hasta el 8 nov)**. Se evalúa con Recall@20 % sobre 702 cuotas. Archivo: `salidas/predicciones_cuota.csv`.

**Qué cambiamos y por qué:**
| Cambio | Por qué |
|---|---|
| Una fila por **cuota**, no por contrato | Cobranzas gestiona cuotas con fecha de vencimiento: saber cuál falla dice cuándo actuar |
| Población: solo contratos **al día** en cada corte (misma definición de Millennium) | Los que ya están en mora ya están en gestión. Al 1 nov da exactamente 351 contratos y 702 cuotas, como la plantilla |
| Variables de **cuota**: semana de vencimiento, si ya estaba pagada o pagada en parte, cuotas recién vencidas (menos de 7 días) sin pagar | En contratos al día, el pago reciente es la señal más fuerte |
| **GPS de la semana siguiente al corte** (1 al 8 nov para la predicción; para entrenar, los 7 días después de cada corte pasado) | La regla lo permite y es la información más reciente del vehículo |
| Excepción al filtro de dominancia: si IV ≥ 0.30 no se descarta | En la población al día los atrasos son raros por definición; ese filtro botaba variables con mucha señal |
| **Filtro 9 (aporte):** se quita una por una la variable cuya salida no baja el Gini en validación cruzada (5 partes por contrato, cortes antes del OOT) | Quedan solo las que suman; ninguna se elige a mano |
| Regla: una cuota **ya pagada** al corte recibe probabilidad 0.001 | No puede atrasarse. En la historia, 48 de 48 no se atrasaron. No es una variable: es un hecho |""")
code("""
RC = REGLAS["entregable_cuota"]
ULTIMO_GPS_CUOTA = pd.Timestamp(RC["ultimo_dia_gps"])
gfull = pd.read_csv(GPS_CSV, parse_dates=["fecha"])
gfull = gfull[(gfull.fecha >= PRIMER_DIA_GPS) & (gfull.fecha <= ULTIMO_GPS_CUOTA)].copy()
gfull["cli"] = gfull.vehiculo.map(d[["cli", "unid"]].drop_duplicates().set_index("unid").cli)
GF = {k: g for k, g in gfull.groupby("cli")}
GPS_SEMANA_NUEVA_OK = gfull.fecha.max() >= ULTIMO_GPS_CUOTA - pd.Timedelta(days=1)
print("GPS disponible hasta:", gfull.fecha.max().date(), "| semana nueva completa:", GPS_SEMANA_NUEVA_OK)

def contratos_al_dia(c):
    en_mora = d[(d.esp <= c - pd.Timedelta(days=UMBRAL_DIAS)) & ~(d.fc <= c)]     # cuota vencida hace 7+ dias sin completar (refinanciadas incluidas)
    return set(d.cli) - set(en_mora.cli)

def vars_gps_siguiente(g, c):
    # GPS de los 7 dias despues del corte (solo dias con buena senal: sin senal no es sin uso)
    w = g[(g.fecha > c) & (g.fecha <= c + pd.Timedelta(days=7))]
    b = w[w.cobertura >= BUENA_SENAL]; antes = g[(g.fecha <= c) & (g.cobertura >= BUENA_SENAL)]
    base_ = antes.km.mean() if len(antes) >= 5 else np.nan
    km = b.km.mean() if len(b) >= 3 else np.nan
    return dict(km_por_dia_semana_siguiente=km,
                km_semana_siguiente_frente_a_su_normal=float(np.clip(km / base_, 0, TOPE_RAZON)) if km == km and base_ == base_ and base_ >= KM_NORMAL_MINIMO else np.nan,
                dias_trabajados_semana_siguiente=(b.km >= KM_DIA_TRABAJADO).mean() * 7 if len(b) >= 3 else np.nan,
                porcentaje_manejo_nocturno_semana_siguiente=(b.seg_noche.sum() / b.seg_mov.sum()) if len(b) >= 3 and b.seg_mov.sum() >= 3600 else np.nan,
                dias_sin_senal_semana_siguiente=int((w.cobertura < 0.5).sum()) + (7 - len(w)) if len(w) else np.nan)

def armar_cuotas(c, con_y=True):
    ok = contratos_al_dia(c) if RC["excluir_contratos_en_mora"] else set(d.cli)
    q = d[(d.esp > c) & (d.esp <= c + pd.Timedelta(days=VENTANA_DIAS)) & d.cli.isin(ok)].copy()
    q["cuota_segunda_semana"] = (q.esp > c + pd.Timedelta(days=7)).astype(int)
    q["cuota_ya_pagada_al_corte"] = (q.fc <= c).astype(int)
    q["cuota_pagada_en_parte_al_corte"] = ((q.f1 <= c) & ~(q.fc <= c)).astype(int)
    gracia = d[(d.esp > c - pd.Timedelta(days=UMBRAL_DIAS)) & (d.esp <= c) & ~(d.fc <= c)].groupby("cli").size()
    q["cuotas_recien_vencidas_sin_pagar"] = q.cli.map(gracia).fillna(0).astype(int)
    if con_y:
        atraso = (q.fc - q.esp).dt.days
        q["y"] = ((atraso >= UMBRAL_DIAS) | (q.fc.isna() & (q.esp + pd.Timedelta(days=UMBRAL_DIAS) <= CORTE_DATOS) & (REFI_CUENTAN | ~q.refi))).astype(int)
    gs = pd.DataFrame([dict(cli=k, **vars_gps_siguiente(g, c)) for k, g in GF.items()])
    q = q.merge(vars_pagos(d, c).drop(columns=["unid"]), on="cli", how="left").merge(vars_gps(c), on="cli", how="left").merge(gs, on="cli", how="left")
    q.insert(1, "fecha_corte", c)
    return q.reset_index(drop=True)

Q = pd.concat([armar_cuotas(c) for c in cortes], ignore_index=True)
P1 = armar_cuotas(CORTE_DATOS, con_y=False)
print(Q.groupby("fecha_corte").agg(cuotas=("y", "size"), contratos=("cli", "nunique"), tasa_atraso=("y", "mean")).round(3).to_string())
print("Al 1 nov:", len(P1), "cuotas de", P1.cli.nunique(), "contratos al dia")
""")
code("""
SENTIDO_CUOTA = dict(cuota_segunda_semana=0, cuota_ya_pagada_al_corte=-1, cuota_pagada_en_parte_al_corte=1, cuotas_recien_vencidas_sin_pagar=1)
SENTIDO_GPS_SIG = dict(km_por_dia_semana_siguiente=-1, km_semana_siguiente_frente_a_su_normal=-1, dias_trabajados_semana_siguiente=-1,
                       porcentaje_manejo_nocturno_semana_siguiente=1, dias_sin_senal_semana_siguiente=1)
SENTIDO.update(SENTIDO_CUOTA); SENTIDO.update(SENTIDO_GPS_SIG)
VARS_Q = VARS_PAGOS + list(SENTIDO_CUOTA) + VARS_GPS + list(SENTIDO_GPS_SIG)
devq = Q[Q.fecha_corte.isin(CORTES_DESARROLLO)]
trq = devq[devq.cli.isin(cli_tr)].reset_index(drop=True); teq = devq[devq.cli.isin(cli_te)].reset_index(drop=True)
ooq = Q[(Q.fecha_corte == CORTE_OOT) & Q.cli.isin(cli_te)].reset_index(drop=True)
funnel_q, pasan_q = embudo(VARS_Q, trq, teq, ooq, base=Q)
# excepcion de dominancia: mucha senal aunque casi todos tengan el mismo valor
rescatadas = [v for v in funnel_q.index if str(funnel_q.at[v, "motivo"]).startswith("2.") and funnel_q.at[v, "iv"] >= RC["iv_excepcion_dominancia"] and funnel_q.at[v, "gini_test"] >= MIN_GINI]
for v in rescatadas:
    if all(abs(spearmanr(trq[v], trq[u], nan_policy="omit")[0]) <= MAX_CORR for u in pasan_q): pasan_q.append(v); funnel_q.at[v, "motivo"] = ""
_, SEL_Q, _ = ajustar(pasan_q, funnel_q, trq); _, SEL_Q, _ = ajustar(SEL_Q, funnel_q, Q); _, SEL_Q, _ = ajustar(SEL_Q, funnel_q, trq)
# filtro 9: aporte (eliminacion hacia atras por Gini en validacion cruzada, cortes antes del OOT)
devd = Q[Q.fecha_corte < CORTE_OOT].reset_index(drop=True); td = devd.groupby("cli").y.max()
fo5 = list(StratifiedKFold(n_splits=5, shuffle=True, random_state=SEMILLA).split(np.asarray(td.index, dtype=object), td.values))
def gini_cv(sel):
    o = pd.Series(np.nan, index=devd.index)
    for a_, b_ in fo5:
        A_, B_ = devd[devd.cli.isin(np.asarray(td.index, dtype=object)[a_])], devd[devd.cli.isin(np.asarray(td.index, dtype=object)[b_])]
        o.loc[B_.index] = logistica().fit(A_[sel], A_.y).predict_proba(B_[sel])[:, 1]
    return gini(devd.y, o)
actual = gini_cv(SEL_Q)
while len(SEL_Q) > 1:
    prueba = {v: gini_cv([u for u in SEL_Q if u != v]) for v in SEL_Q}
    v, g_sin = max(prueba.items(), key=lambda kv: kv[1])
    if g_sin < actual - 0.002: break
    funnel_q.at[v, "motivo"] = f"9. no aporta: Gini sin ella {g_sin:.3f} vs {actual:.3f} con ella"; SEL_Q.remove(v); actual = gini_cv(SEL_Q)
funnel_q.loc[SEL_Q, "motivo"] = "SELECCIONADA"
funnel_q.round(4).to_csv(SALIDAS / "funnel_variables_cuota.csv")
print(funnel_q[funnel_q.motivo.str.startswith(("SELEC", "9."))][["origen", "gini_train", "gini_test", "iv", "motivo"]].round(3).to_string())
print("SELECCION por cuota:", SEL_Q)
""")
code("""
def regla_pagada(p, X): return np.where(X.cuota_ya_pagada_al_corte.values == 1, RC["probabilidad_cuota_ya_pagada"], p)
pasan_pq = [v for v in SEL_Q if v in VARS_PAGOS or v in SENTIDO_CUOTA]
MODELOS_Q = {"solo pagos y cuota": pasan_pq, "final (pagos + GPS)": SEL_Q}
devall = Q[Q.fecha_corte <= CORTE_OOT].reset_index(drop=True); tasa_q = devall.groupby("cli").y.max()
fo10 = list(StratifiedKFold(n_splits=10, shuffle=True, random_state=SEMILLA).split(np.asarray(tasa_q.index, dtype=object), tasa_q.values))
filas = []
for nom, sel in MODELOS_Q.items():
    o = pd.Series(np.nan, index=devall.index)
    for a_, b_ in fo10:
        A_, B_ = devall[devall.cli.isin(np.asarray(tasa_q.index, dtype=object)[a_])], devall[devall.cli.isin(np.asarray(tasa_q.index, dtype=object)[b_])]
        o.loc[B_.index] = regla_pagada(logistica().fit(A_[sel], A_.y).predict_proba(B_[sel])[:, 1], B_)
    lo, hi = bootstrap_ic(devall.y, o, recall_top, devall.cli)
    tr_, te_ = Q[Q.fecha_corte < CORTE_OOT], Q[Q.fecha_corte == CORTE_OOT]
    pf = regla_pagada(logistica().fit(tr_[sel], tr_.y).predict_proba(te_[sel])[:, 1], te_)
    filas.append(dict(modelo=nom, variables=len(sel), recall20_10fold=recall_top(devall.y, o), ic95=f"[{lo:.2f}, {hi:.2f}]", gini_10fold=gini(devall.y, o),
                      recall20_futuro_11oct=recall_top(te_.y, pf), gini_futuro=gini(te_.y, pf)))
eval_q = pd.DataFrame(filas); print(eval_q.round(3).to_string(index=False)); eval_q.round(4).to_csv(SALIDAS / "evaluacion_cuota.csv", index=False)
""")
code("""
final_q, sel_fq, coef_q = ajustar(SEL_Q, None, Q)
if sel_fq != SEL_Q: print("Aviso: con todos los cortes se quitan por signo:", [v for v in SEL_Q if v not in sel_fq]); SEL_Q = sel_fq
print("Coeficientes del modelo por cuota:", coef_q.round(3).to_dict())
if not GPS_SEMANA_NUEVA_OK:
    print("AVISO: falta descargar y procesar el GPS del 1 al 8 nov; las variables de la semana nueva se imputan. NO ENTREGAR este archivo.")
P1["probabilidad"] = regla_pagada(final_q.predict_proba(P1[SEL_Q])[:, 1], P1).round(4)
P1["fecha_esperada"] = P1.esp.dt.strftime("%Y-%m-%d"); P1["fecha_corte"] = CORTE_DATOS.strftime("%Y-%m-%d")
PLANT_Q = RAIZ / "data/plantilla_predicciones_cuota.csv"
if PLANT_Q.exists():
    pq = pd.read_csv(PLANT_Q); llave = [c for c in pq.columns if c != "probabilidad"]
    P1 = P1.rename(columns={"cli": "codigo_cliente", "n": "n_cuota"})
    for c in llave:
        if c in P1 and pq[c].dtype != P1[c].dtype: P1[c] = P1[c].astype(pq[c].dtype)
    entrega_q = pq[llave].merge(P1[llave + ["probabilidad"]], on=llave, how="left")
    assert entrega_q.probabilidad.notna().all(), "hay cuotas de la plantilla sin prediccion"
    assert len(entrega_q) == len(pq) == len(P1), f"filas distintas: plantilla {len(pq)}, nuestras {len(P1)}"
    print("Control contra la plantilla de cuotas: OK (", len(pq), "cuotas, mismas llaves y orden )")
else:
    print("Aviso: falta data/plantilla_predicciones_cuota.csv; se usa el formato propio")
    entrega_q = P1.rename(columns={"cli": "codigo_cliente", "n": "n_cuota"})[["codigo_cliente", "n_cuota", "fecha_esperada", "probabilidad"]]
entrega_q.to_csv(SALIDAS / "predicciones_cuota.csv", index=False, lineterminator="\\n")
print("cuotas:", len(entrega_q), "| probabilidad media:", round(entrega_q.probabilidad.mean(), 3), "| cuotas ya pagadas (prob 0.001):", int(P1.cuota_ya_pagada_al_corte.sum()))
# razones por cuota con frases para el asesor
imp_q, esc_q, lr_q = final_q[0], final_q[1], final_q[2]
zq = pd.DataFrame(esc_q.transform(imp_q.transform(P1[SEL_Q])), columns=SEL_Q) * lr_q.coef_[0]
topq = zq.apply(lambda r: [v for v in r.sort_values(ascending=False).index[:2] if r[v] > 0] or [r.idxmax()], axis=1)
VARS_GPS = VARS_GPS + list(SENTIDO_GPS_SIG)    # para que explicar() reconozca los vacios del GPS de la semana nueva
cli_col = "codigo_cliente" if "codigo_cliente" in P1 else "cli"; n_col = "n_cuota" if "n_cuota" in P1 else "n"
raz_q = pd.DataFrame({"codigo_cliente": P1[cli_col], "n_cuota": P1[n_col], "fecha_esperada": P1.fecha_esperada, "probabilidad": P1.probabilidad,
                      "razon_1": [t[0] for t in topq], "razon_2": [t[1] if len(t) > 1 else "" for t in topq]})
raz_q["explicacion_1"] = [explicar(r, P1.at[i, r]) for i, r in zip(P1.index, raz_q.razon_1)]
raz_q["explicacion_2"] = [explicar(r, P1.at[i, r]) if r else "" for i, r in zip(P1.index, raz_q.razon_2)]
raz_q.loc[P1.cuota_ya_pagada_al_corte.values == 1, ["razon_1", "razon_2", "explicacion_1", "explicacion_2"]] = ["cuota_ya_pagada_al_corte", "", "Esta cuota ya estaba pagada al 1 de noviembre", ""]
for v in SEL_Q: raz_q[v] = P1[v].round(2)
raz_q.sort_values("probabilidad", ascending=False).to_csv(SALIDAS / "razones_cuota_1nov.csv", index=False)
raz_q.sort_values("probabilidad", ascending=False).head()
""")

md("""## 11. Pendiente y verificaciones
1. Con la descarga completa del GPS: `python src/gps_diario.py` y volver a correr todo el notebook.
2. Sensor `Bloqueo` (salida del inmovilizador según la documentación de la API): revisado en 79 vehículos y 35,7 millones de puntos GPS, **siempre en OFF** antes del 1 nov. No se usa como variable y no hay riesgo de que muestre una medida de cobranza posterior.
3. Si cambia una regla de negocio: editar `config/reglas.json` y volver a correr (ver `docs/07-cambio-de-regla.md`).""")

nb["cells"] = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, "Reto_Millennium_Modelo.ipynb")
