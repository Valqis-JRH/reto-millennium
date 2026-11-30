# 04 · Plan técnico

> Pendiente de aprobación del equipo antes de programar.

## 1. Arquitectura
```
 Proceso offline (Python, src/)                    Aplicación (un solo servidor)
 ┌──────────────────────────────┐                  ┌──────────────────────────────────────────┐
 │ Excel + GPS (local, privado) │                  │ FastAPI (backend/)                        │
 │   → preparar datos           │   salidas/*.csv  │   · lee salidas y config/                 │
 │   → señales al corte         │ ───────────────▶ │   · prioriza según % configurado          │
 │   → modelo                   │                  │   · llama al agente (API de Claude)       │
 │   → predicción + razones     │ ◀─── recalcular  │   · registra la acción del gestor         │
 └──────────────────────────────┘                  │   · sirve el frontend ya compilado        │
            ▲                                       └──────────────▲───────────────────────────┘
            │ config/reglas.json                                   │ /api/*
            └──────────────────────────────────────────  React + TypeScript (frontend/, Vite)
```
- **Proceso offline:** reutiliza `src/` (`features.py`, `03_entrenar.py`, `metricas.py`). Genera las salidas que consume la aplicación.
- **Backend:** FastAPI. Nunca lee el Excel ni el GPS crudo: solo `salidas/` y `config/`.
- **Frontend:** React + TypeScript con Vite. Se compila y lo sirve el mismo FastAPI: un solo comando para correr.
- **Agente:** API de Claude. Recibe solo las razones calculadas por el modelo y el resumen del contrato; devuelve explicación y acción del catálogo.

## 2. Tecnología
| Capa | Elección |
| --- | --- |
| Modelo y datos | Python 3, pandas, scikit-learn (regresión logística; existente en `src/`) |
| Backend | FastAPI, Uvicorn, Pydantic |
| Agente | SDK de Anthropic; clave `ANTHROPIC_API_KEY` y modelo `ANTHROPIC_MODEL` en `.env` |
| Frontend | React + TypeScript, Vite, gráficos propios en SVG/CSS, tipografía Poppins. `frontend/dist` se versiona para que la app corra solo con Python |
| Pruebas | pytest (backend y modelo), Vitest opcional (frontend) |
| Estado de la app | Archivos JSON en `estado/` (acciones aprobadas); sin base de datos |

## 3. Estructura del repositorio
```
├── CLAUDE.md · README.md · LICENSE (MIT)
├── config/
│   ├── reglas.json          ← umbral (7), horizonte (14), pct_priorizado (0.20)
│   └── acciones.json        ← catálogo: id, nombre, activa
├── src/                     ← proceso offline (existente)
├── salidas/                 ← salidas reales del modelo (ver sección 4)
├── backend/
│   ├── main.py              ← FastAPI + rutas + servir frontend/dist
│   ├── datos.py             ← carga de salidas y config
│   ├── priorizacion.py      ← corte del % y etiqueta «Ya en atraso»
│   └── agente.py            ← explicación y acción, con respuesta de respaldo
├── frontend/                ← Vite + React + TS
├── data_sintetica/          ← 30 contratos ficticios con las mismas columnas (src/generar_datos_sinteticos.py)
└── tests/                   ← pytest, un archivo por RF
```

## 4. Contrato de datos (salidas del modelo)
La aplicación solo lee estos archivos. El modelo real (`salidas/`) y los datos sintéticos (`data_sintetica/`,
generados con `python src/generar_datos_sinteticos.py`) tienen exactamente las mismas columnas. La aplicación usa
`salidas/` si existe y, si no, `data_sintetica/`. Cualquier cambio de columnas se registra primero aquí.

**`prediccion_1nov.csv`** (público; entregable oficial) — una fila por contrato.
| Columna | Tipo | Descripción |
| --- | --- | --- |
| codigo_cliente | texto | Código anonimizado del contrato (CLI + 5 dígitos) |
| fecha_corte | fecha ISO | Siempre 2026-11-01 |
| probabilidad | decimal 0–1 | Probabilidad de atraso de 7+ días o impago en el horizonte |

**`contratos_1nov.csv`** (público) — una fila por contrato.
| Columna | Tipo | Descripción |
| --- | --- | --- |
| codigo_cliente, fecha_corte, probabilidad | — | Igual que la predicción |
| ranking | entero | 1 = mayor riesgo |
| nivel | alto / medio / bajo | Por ranking, según `config/reglas.json` → `niveles` (alto: primer 20 %, medio: hasta 50 %) |
| ya_en_atraso | booleano | Debe al menos una cuota vencida e impaga al corte (refinanciadas no cuentan) |
| max_dias_vencida | entero | Días desde el vencimiento de la cuota impaga más antigua (0 si no debe) |
| cuotas_horizonte | entero | Cuotas que vencen dentro del horizonte |
| semanas_sin_senal | entero | Semanas sin reportes GPS en el periodo |
| senal_principal | texto | Texto de la razón con orden 1 |
| fuente_principal | Pagos / Vehículo | Fuente de la razón principal |

**`razones_1nov.csv`** (local, no se publica) — una fila por contrato, tal como la escribe el notebook (desde el 30 nov).
| Columna | Tipo | Descripción |
| --- | --- | --- |
| codigo_cliente | texto | Contrato |
| probabilidad | decimal | La misma de `prediccion_1nov.csv` |
| razon_1, razon_2 | texto | Nombre de las 2 variables que más suben el riesgo (`razon_2` puede venir vacía) |
| explicacion_1, explicacion_2 | texto | Frase para el asesor, armada con `config/explicaciones_variables.json`. **La app y el agente las usan tal cual**; describen el vehículo y el contrato, nunca a la persona |
| 6 variables del modelo | número o vacío | `cuotas_vencidas_sin_pagar`, `atraso_promedio`, `cuotas_con_7_dias_atraso`, `porcentaje_manejo_nocturno_ultima_semana`, `km_frente_a_semana_anterior`, `km_ultimas_2_semanas_frente_a_su_normal`. Vacío = sin GPS suficiente |

La fuente (Pagos o Vehículo) de cada razón sale de `config/explicaciones_variables.json`. Los archivos `contratos`, `historial_cuotas` y `uso_vehiculo` del modelo real los genera `src/generar_archivos_app.py` (T-04) desde `data/procesado/` y las salidas del notebook.

**`historial_cuotas_1nov.csv`** (local, no se publica) — una fila por cuota.
| Columna | Tipo | Descripción |
| --- | --- | --- |
| codigo_cliente | texto | Contrato |
| n_cuota | entero | Número de cuota en el contrato |
| fecha_esperada | fecha ISO | Vencimiento |
| dias_atraso | entero o vacío | Días hasta completar el pago (negativo = adelantado; vacío si no está pagada) |
| estado | pagada / vencida_impaga / refinanciada / fraccionada_en_curso / por_vencer | Situación al corte |

**`uso_vehiculo_1nov.csv`** (local, no se publica) — una fila por contrato y semana. Sin coordenadas ni direcciones.
| Columna | Tipo | Descripción |
| --- | --- | --- |
| codigo_cliente | texto | Contrato |
| semana_inicio | fecha ISO | Lunes de la semana |
| horas_movimiento | decimal o vacío | Horas en movimiento (vacío si no hubo señal) |
| km | decimal o vacío | Kilómetros recorridos |
| viajes | entero o vacío | Número de viajes |
| sin_senal | booleano | Semana sin reportes; se dibuja rayada y no significa que el vehículo estuvo detenido |

**Configuración:** `config/reglas.json` (fecha de corte, umbral, horizonte, % priorizado, niveles) y
`config/acciones.json` (catálogo: `id`, `nombre`, `activa`).

## 5. Contrato entre pantallas y servidor
Todas las rutas `/api/*` piden sesión (401). `PUT /api/reglas`, `POST /api/recalcular` y `PUT /api/acciones` solo las usa el rol `jefe` (403). Sesión: `POST /api/sesion` (usuario y clave), `GET /api/sesion`, `DELETE /api/sesion`. Ver REQ-004.

| Método y ruta | Pantalla | Entrada | Respuesta |
| --- | --- | --- | --- |
| `GET /api/contratos?pct=0.2` | Contratos por atender | % priorizado (opcional; por defecto el de `reglas.json`) | Lista ordenada: `codigo_cliente`, `probabilidad`, `nivel`, `priorizado`, `ya_en_atraso`, `max_dias_vencida`, `senal_principal`, `fuente_principal`, `proxima_cuota`, `accion_sugerida` {id, nombre, nombre_corto}, `estado_accion` (pendiente, aprobada, cambiada, sin_accion) y `resumen` para las tarjetas |
| `GET /api/contratos/{codigo}` | Detalle | — | `contrato` (con `cuota_vencida` y `cuotas_por_vencer`), `linea_de_tiempo` (3 cuotas), `explicacion` {texto, origen: agente o respaldo}, `razones`, `acciones` {sugerida, `aplican` [con `por_que`], `no_aplican` [con `motivo`]}, `contacto` {desde, horario}, `decision`, `historial_atraso`, `uso_vehiculo` |
| `POST /api/contratos/{codigo}/asistente` | Detalle | `accion_id` (opcional; por defecto la sugerida) | `explicacion`, `mensaje` (al titular o nota interna), `herramientas` consultadas y `origen` (agente o respaldo). Cada contrato y acción se consulta una sola vez (`estado/explicaciones.json`) |
| `POST /api/contratos/{codigo}/accion` | Detalle | `decision` (aprobada o descartada), `accion_id`, `nota` | `decision` registrada y `estado_accion`. Rechaza (422) una acción que no aplica o está desactivada |
| `GET /api/reglas` y `PUT /api/reglas` | Reglas | `umbral_dias_atraso`, `horizonte_dias`, `pct_priorizado` (con límites y pasos de `config/reglas.json`) | Reglas vigentes y `requiere_recalculo`. Cada cambio se registra en `estado/historial_reglas.json` |
| `POST /api/recalcular` | Reglas | — | `estado` (recalculado o requiere_modelo) y `mensaje`. Con datos de demostración regenera `data_sintetica/`; con el modelo real indica que hay que volver a ejecutar el notebook |
| `GET /api/acciones` y `PUT /api/acciones` | Reglas | lista de {id, activa} | Catálogo vigente. Rechaza dejar todas las acciones desactivadas |

**Acciones que aplican:** la lógica vive solo en `backend/sugerencias.py` (`motivo_no_aplica`, `por_que`, `evaluar_acciones`). El frontend no repite reglas: muestra lo que devuelve el servidor. Las decisiones se guardan en `estado/decisiones.json` (local, no se sube).

**Recálculo:** cambiar el % priorizado solo vuelve a cortar el ranking (inmediato). Cambiar umbral u horizonte redefine la
etiqueta, por lo que se reentrena el modelo con el proceso offline (regresión logística: segundos) y se regeneran las salidas.

## 6. Agente
Archivo único: `backend/agente.py`. Modelo `ANTHROPIC_MODEL` (por defecto `claude-haiku-5-5`), clave `ANTHROPIC_API_KEY` en `.env`.
- **Qué hace:** (1) explica el caso en 2 o 3 frases uniendo las señales; (2) redacta el mensaje para el titular, el guion de
  llamada o la nota interna de la acción que eligió el gestor. **No calcula el riesgo ni elige la acción**: eso lo hacen el
  modelo y las reglas (`backend/sugerencias.py`), y la persona aprueba.
- **Por qué es un agente:** decide qué consultar antes de escribir, con 4 herramientas (resumen del contrato, historial de pagos,
  uso del vehículo, reglas de contacto) y un máximo de 4 pasos. La pantalla muestra qué revisó.
- **Controles:** solo usa datos de las herramientas; se rechaza la respuesta si menciona términos judiciales, centrales de riesgo,
  terceros o medidas sobre el vehículo, o si excede el largo. En ese caso, o si no hay clave, saldo o conexión, se usa un texto
  de respaldo que siempre cumple las reglas.
- **Datos enviados:** solo códigos anonimizados y señales agregadas; nunca coordenadas, direcciones ni el Excel.
- **Costo estimado:** menos de USD 0,002 por contrato; cada combinación de contrato y acción se consulta una sola vez.

## 7. Cumplimiento de requisitos no funcionales
| RNF | Cómo se cumple |
| --- | --- |
| RNF-01 Rapidez | La lista de contratos lee CSV precalculados en memoria; el agente se llama solo al abrir el detalle |
| RNF-02 Privacidad | El backend no tiene acceso a `data/`; el hook bloquea `.env` y el Excel; no hay mapas ni posiciones |
| RNF-03 Explicación y supervisión | Cada contrato tiene razones; toda acción requiere aprobación |
| RNF-04 Entrega | El CSV de predicciones se publica; la app corre desde el repositorio con `data_sintetica/` y con los datos reales en local; `README.md` con 3 comandos |
| RNF-05 Sin fuga | Pruebas CP-01, CP-04, CP-05 sobre `features.py` |

## 8. Riesgos
| Riesgo | Mitigación |
| --- | --- |
| Errores de integración frontend–backend | Contratos de las secciones 4 y 5 fijos; si una integración falla 30 min, se simplifica |
| Agente lento o sin conexión durante la demo | Respuesta de respaldo y explicaciones precalculadas para los contratos del guion |
| Publicación de datos | Se publican predicción, contratos y razones. El historial por cuota y el uso semanal no se publican porque permiten reconstruir el Excel; el repositorio incluye `data_sintetica/` con la misma estructura para correr la app |
| Parámetros duplicados en `src/` (UMBRAL, VENTANA, PCT) | Resuelto: todo lee `config/reglas.json` (T-01, 29 nov) |
