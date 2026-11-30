# Diccionario de datos: dataset de modelado

Reto Millennium "Del volante a la cuota" · HACK[CIS] UNI 2026 · generado por `Reto_Millennium_Modelo.ipynb` (secciones 2 y 9).

## 1. Granularidad

**Una fila = un contrato × una fecha de corte.** Llave única: (`cli`, `corte`).

- Cortes: domingos. Con etiqueta: 30 ago → 11 oct 2026. Sin etiqueta (a puntuar): 1 nov 2026.
- Desarrollo del modelo: cortes 13 sep → 4 oct. OOT: 11 oct. Los cortes 30 ago y 6 sep se descartan (sin historial).
- Base de pagos: 498 contratos × 7 cortes con etiqueta = 3 486 filas. Con GPS: solo los contratos/cortes cuya ventana de 7 días ya está descargada.
- **Regla de oro:** toda variable de un corte `c` usa solo información con fecha ≤ `c`.

## 2. Fuentes

| Fuente | Contenido | Tratamiento |
|---|---|---|
| Excel `millennium-cuotas-y-pagos-1nov.xlsx`, hoja "Cuotas y pagos" | Una fila por cuota: contrato, unidad, nº de cuota, fecha esperada, fecha del primer pago, fecha de pago completo, comentario | `01_preparar_datos.py` → `data/procesado/cuotas.csv`. Los días de atraso se recalculan (el Excel trae fórmulas). |
| API Millennium Tracker (`/api/integrations/v1/code/{codigo}`) | Historial de viajes/paradas (hora de Lima) y eventos (hora UTC) por vehículo | `descargar_gps.py` → `data/gps/<codigo>/*.json.gz` → `gps_diario.py` → `data/procesado/gps_diario.csv` (una fila por vehículo y día, hora de Lima). Los datos disponibles empiezan el 1 sep 2026. |

> **Hora de los recorridos (auditoría 30 nov):** el campo `timestamp` de viajes y paradas viene adelantado 5 h. La hora real es la del campo `formatted` (y la de las posiciones). `gps_diario.py` resta 5 h al `timestamp` (`DESFASE_TS`). Los eventos (`time`) sí vienen en UTC real. Con la corrección, el GPS cubre exactamente del 1 sep al 31 oct. Las variables GPS vigentes (23 candidatas) están en la sección 4 del notebook.

Un contrato = una unidad (vehículo); `cuotas.csv` trae `cli` ↔ `unid` y con eso se une el GPS.

## 3. Identificadores, corte y etiqueta

| Campo | Tipo | Definición |
|---|---|---|
| `cli` | texto | Código de contrato (anonimizado), p. ej. `CLI12859`. |
| `corte` | fecha | Fecha de corte (domingo). La información usada llega hasta este día inclusive. |
| `y` | 0/1 | **Etiqueta.** 1 si alguna cuota con vencimiento en `(corte, corte+14 días]` termina con ≥ 7 días de atraso. Cuenta como atraso: cuota completada con (`fc − esp`) ≥ 7 días, o cuota impaga y vencida hace ≥ 7 días al 1 nov. Las refinanciadas no cuentan como impagas. Solo existe si `corte + 14 + 7 ≤ 1 nov`. Parámetros `UMBRAL_DIAS`, `VENTANA_DIAS` configurables. |

## 4. Variables de pagos (15 candidatas)

Notación: "vencidas" = cuotas con fecha esperada ≤ `corte`; "completadas" = vencidas con pago completo ≤ `corte`; atraso = fecha de pago completo − fecha esperada, en días (negativo = pagada por adelantado). "Sentido" = efecto esperado sobre el riesgo (+ lo sube, − lo baja, 0 libre); se usa como restricción de monotonía del boosting.

| Variable | Tipo | Definición | Nulos | Sentido |
|---|---|---|---|---|
| `atraso_promedio` | decimal (días) | Atraso promedio de las cuotas completadas. 0 si no hay. | 0% | + |
| `atraso_maximo` | decimal (días) | Atraso máximo de las cuotas completadas. 0 si no hay. | 0% | + |
| `cuotas_con_7_dias_atraso` | entero | Nº de cuotas completadas con atraso ≥ 7 días. | 0% | + |
| `cuotas_con_3_dias_atraso` | entero | Nº de cuotas completadas con atraso ≥ 3 días. | 0% | + |
| `atraso_ultimas_3_cuotas` | decimal (días) | Atraso promedio de las últimas 3 cuotas completadas (en orden de cuota). | 0% | + |
| `porcentaje_cuotas_puntuales` | 0–1 | Proporción de cuotas completadas con atraso ≤ 0. | 21% (sin completadas) | − |
| `cuotas_vencidas_sin_pagar` | entero | Cuotas vencidas sin completar al corte (excluye refinanciadas). | 0% | + |
| `dias_vencida_cuota_mas_antigua` | entero (días) | Máximo de días vencida (`corte − esperada`) entre las cuotas abiertas. 0 si no hay. | 0% | + |
| `dias_desde_ultimo_pago` | entero (días) | Días desde el último pago completo hasta el corte. | 21% (sin completadas) | + |
| `cuotas_con_pago_parcial` | entero | Cuotas vencidas con primer pago ≤ corte pero sin completar (pago parcial). | 0% | + |
| `proximas_cuotas_pagadas_por_adelantado` | entero | De las cuotas que vencen en la ventana (corte, corte+14], las ya pagadas completas al corte. | 0% | − |
| `proximas_cuotas_con_pago_parcial` | entero | Cuotas de la ventana con primer pago ≤ corte y sin completar. | 0% | 0 |
| `proximas_cuotas_por_vencer` | entero (1–2) | Nº de cuotas que vencen en la ventana. | 0% | + |
| `cuotas_refinanciadas` | entero | Cuotas vencidas marcadas "Refinanciada". | 0% | 0 |
| `cuotas_fraccionadas` | entero | Cuotas vencidas cuyo comentario empieza por "Fraccionada" (acuerdo de pago). | 0% | 0 |

Calculada pero **excluida del modelo**: `cuotas_pagadas` (nº de cuotas completadas). Crece con el calendario y actúa como proxy de la fecha, no del riesgo.

> **Advertencia de fuga (por validar):** `cuotas_refinanciadas` y `cuotas_fraccionadas` salen del campo de comentario del Excel, que describe la situación **al 1 nov** ("completada", "en curso al 1 nov", "Refinanciada"). Para cortes anteriores no está garantizado que esa condición se conociera en la fecha de corte. Hasta confirmarlo, usarlas con cautela o excluirlas.

## 5. Variables GPS (11 candidatas)

Ventana = los 7 días terminados en `corte` (días de Lima, el día del corte completo). Si la ventana tiene menos de 5 días descargados, la fila **no se calcula** (no se inventa). Los segmentos de viaje/parada se reparten entre los días que cruzan; los km van al día de inicio del viaje. Eventos: hora UTC convertida a Lima.

| Variable | Tipo | Definición | Sentido |
|---|---|---|---|
| `km_por_dia_ultima_semana` | decimal (km) | Km recorridos por día en la ventana. | 0 (libre) |
| `horas_en_movimiento_por_dia_ultima_semana` | decimal (h) | Horas en movimiento por día. | 0 |
| `viajes_por_dia_ultima_semana` | decimal | Viajes (segmentos "drive") por día. | 0 |
| `gps_dias_sin_uso_7d` | entero | Días con buena cobertura (≥ 80% del día con datos) y < 1 km. | 0 |
| `gps_dias_sin_senal_7d` | entero | Días con cobertura < 50% + días faltantes de la ventana. **Variable propia: sin señal ≠ inactividad.** | 0 |
| `parada_mas_larga_horas_ultima_semana` | decimal (h) | Mayor tramo continuo de parada dentro de un día de la ventana (máx. 24). | 0 |
| `km_frente_a_su_normal` | decimal | km/día de la ventana ÷ km/día de los 7 días previos. Vacío si hay < 4 días previos o el previo es 0. | 0 |
| `gps_manip_dia_7d` | decimal | Eventos "Posible Manipulación" por día. **Candidata a fuga:** podría ser consecuencia del atraso, no causa. | 0 |
| `frenados_bruscos_cada_100_km` | decimal | Eventos de frenado brusco por 100 km. | 0 |
| `gps_noct_7d` | entero | Alertas de conducción nocturna en la ventana. | 0 |
| `alertas_fuera_de_linea_ultima_semana` | entero | Alertas de "tiempo fuera de línea" en la ventana. | 0 |

La tabla diaria (`gps_diario.csv`) trae además: `seg_mov`, `seg_par` (segundos), `km`, `viajes`, `par_max_h`, `vel_max`, contadores de eventos (`ev_manip`, `ev_frenado`, `ev_acel`, `ev_giro`, `ev_crash`, `ev_exceso_vel`, `ev_noct`, `ev_offline`, `ev_otro`) y `cobertura` (fracción del día con datos, 0–1).

## 6. Salida: CSV de predicción

Una fila por contrato y fecha de corte. Versión actual (`salidas/prediccion_1nov_PRELIMINAR.csv`, solo pagos):

| Campo | Definición |
|---|---|
| `cli` | Contrato. |
| `corte` | Fecha de corte puntuada (2026-11-01). |
| `probabilidad` | Probabilidad estimada de ≥ 7 días de atraso en las 2 semanas siguientes (2–15 nov). |
| `ranking` | 1 = mayor riesgo (empates resueltos por orden de aparición). |
| `priorizado` | `True` si el contrato está dentro del `PCT_PRIORIZAR` (20%) con mayor probabilidad. |
| variables del modelo | Las variables seleccionadas por el funnel, para trazabilidad. |

Pendiente para la versión final: `razon` (top factores del modelo) y `accion_sugerida` (del catálogo permitido; el modelo decide el riesgo, el LLM solo lo explica).

## 7. Parámetros configurables (sección 0 del notebook)

`UMBRAL_DIAS = 7` · `VENTANA_DIAS = 14` · `PCT_PRIORIZAR = 0.20` · `CORTE_DATOS = 2026-11-01` · criterios del funnel (`MAX_NULOS`, `MAX_DOMINANCIA`, `MIN_CV`, `PSI_DESCARTE`, `MIN_GINI`, `MIN_IV`, `MAX_CORR`). La regla de negocio puede cambiar durante el evento: se cambia en una celda y se vuelve a ejecutar.

## 8. Confidencialidad

Los datos del reto son confidenciales y anonimizados (Ley 29733): este diccionario no contiene valores reales. `data/`, `.env` y las salidas con datos de contratos **no se suben al repositorio público**.
