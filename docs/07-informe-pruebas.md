# 07 · Informe de pruebas

**Fecha de ejecución:** martes 1 dic 2026, 10:00 p. m. (hora de Lima) · **Versión evaluada:** rama `main` más los cambios del 1 dic aún sin commit (predicción por cuota en la app, REQ-012, T-29 y T-30) ·
**Alcance:** modelo (funciones del notebook con datos sintéticos), CSV de entrega, generador de archivos de la app (T-04), aplicación (backend y funciones de las pantallas). La app se probó con `data_sintetica/`; el generador también se corrió sobre los datos reales (492 contratos).

## Ambiente y comandos
Python 3.10.12, pytest 9.2.0, Node con Vitest 2.1.9. Datos de demostración (`data_sintetica/`) y cuotas sintéticas (DP-001), asistente apagado, sin Internet y sin `data/`.
- `python -m pytest -q` (la tabla por CP sale de `python -m pytest -v`)
- `npm test` en `frontend/`

## Resultado
| | Total | Aprobadas | Fallidas | Omitidas | % aprobación |
| --- | --- | --- | --- | --- | --- |
| pytest (modelo, CSV, generador y backend) | 201 | 201 | 0 | 0 | 100 % |
| Vitest (paginación, origen, rutas, roles, textos y filtro) | 58 | 58 | 0 | 0 | 100 % |
| **Total** | **259** | **259** | **0** | **0** | **100 %** |

## Resultado por CP (pruebas que lo citan)
| CP | Pruebas | Aprobadas | Archivos |
| --- | --- | --- | --- |
| CP-01 | 4 | 4 | test_t02_modelo_notebook.py |
| CP-02 | 4 | 4 | test_t03_csv_entrega.py |
| CP-03 | 10 | 10 | test_t08_contratos_por_atender.py, test_t14_reglas.py |
| CP-04 | 5 | 5 | test_t02_modelo_notebook.py |
| CP-05 | 5 | 5 | test_t02_modelo_notebook.py |
| CP-06 | 1 | 1 | test_t09_detalle.py |
| CP-07 | 37 | 37 | test_acciones_aplicables.py, test_sugerencias.py, test_t10_agente.py |
| CP-08 | 1 | 1 | test_t09_detalle.py |
| CP-10 | 13 | 13 | test_t19_acceso.py |
| CP-11 | 3 | 3 | test_t19_acceso.py |
| CP-12 | 5 | 5 | test_t19_acceso.py |
| CP-13 | 2 | 2 | test_t19_acceso.py |
| CP-14 | 3 | 3 | test_t19_acceso.py |
| CP-15 | 4 | 4 | test_t19_acceso.py |
| CP-16 | 3 | 3 | test_t19_acceso.py |
| CP-17 | 2 | 2 | test_t19_acceso.py |
| CP-24 | 4 | 4 | test_t21_transparencia.py |
| CP-25 | 3 | 3 | test_t21_transparencia.py |
| CP-26 | 2 | 2 | test_t22_datos_reales_ignorados.py |
| CP-33 | 4 | 4 | test_t23_pantallas_sin_compilar.py |
| CP-34 | 6 | 6 | test_explicacion_respaldo.py |
| CP-35 | 2 | 2 | test_t06_servidor.py |
| CP-36 | 11 | 11 | test_t04_archivos_app.py |
| CP-37 | 3 | 3 | test_t09_detalle.py, test_t24_frases_modelo.py |
| CP-38 | 2 | 2 | test_t24_frases_modelo.py |
| CP-39 | 3 | 3 | test_t24_frases_modelo.py |
| CP-40 | 5 | 5 | test_sugerencias.py, test_t24_frases_modelo.py |
| CP-18, CP-19, CP-20, CP-22 (parte) | 11 | 11 | frontend/src/paginacion.test.ts |
| CP-23 | 3 | 3 | frontend/src/origen.test.ts |
| CP-27 | 12 | 12 | frontend/src/rutas.test.ts |
| CP-47 | 8 | 8 | frontend/src/rutas.test.ts |
| CP-28, CP-30, CP-31, CP-32 | 13 | 13 | frontend/src/texto.test.ts |
| CP-41 | 7 | 7 | frontend/src/filtros.test.ts |
| CP-48 | 7 | 7 | test_t29_cuotas.py |
| CP-49 | 1 | 1 | test_t29_cuotas.py (más el caso sin archivo, contado en CP-48) |
| CP-50 | 6 | 6 | test_t29_cuotas.py |
| CP-51 | 5 | 5 | test_t29_cuotas.py |
| CP-52 | 9 | 9 | test_t29_cuotas.py |
| CP-53 | 4 | 4 | frontend/src/rutas.test.ts, frontend/src/texto.test.ts (las 4 direcciones nuevas cuentan en CP-27 y CP-47) |

**Verificados a mano con Playwright y capturas (29 y 30 nov):** CP-21 (aviso de carga), CP-29 (la lista recuerda capacidad y página), y la parte visual de CP-22, CP-23, CP-27, CP-28, CP-31 y CP-32 (foco, «Saltar al contenido», aviso con «Reintentar», «Copiar mensaje», insignias, límites en Reglas). Ningún CP documentado queda sin verificar. **1 dic:** capturas de «Cuotas por vencer», del detalle de una cuota y de «Ya en gestión» con los datos de demostración (CP-48 a CP-50, CP-53); con los datos reales, la API devuelve 702 cuotas, 140 a atender primero, 351 contratos al día y 141 «Ya en gestión», como pide REQ-012.

**Prueba de las pruebas del modelo:** se metieron a propósito tres errores en una copia del notebook (usar pagos posteriores al corte, reconocer la refinanciada antes de tiempo y contar el atraso desde 8 días) y las pruebas fallaron en los tres casos.

## Defectos y hallazgos
1. **Numeración de tareas (corregido):** las pruebas de acceso pasaron de `test_t15_acceso.py` a `test_t19_acceso.py`; se registraron T-19 a T-23.
2. **Hallazgos del evaluador (29 y 30 nov):** se corrigió lo cierto (RF-12, T-21; RF-13, T-23; `.gitignore`, T-22). Eran falsos: `frontend/dist` sin versionar, Poppins pedida a Google (ya resuelto), modelo `claude-haiku-5-5` inválido y que la explicación se calcula dentro del detalle.
3. **Regla RN-03 desactualizada (corregido en documentos):** decía que una refinanciada no es impaga; Millennium respondió el 29 nov que para la etiqueta cuenta igual que las demás. El código ya lo hacía; se alinearon `docs/02-analisis.md` y REQ-001.
4. **Cambio de especificación (REQ-008, 30 nov):** 10 pruebas dejaron de pasar porque cambió lo que se pide, no por defectos: la explicación ahora es la del modelo tal cual (5 de `test_explicacion_respaldo.py`, 2 de `test_t10_agente.py`), los nombres de variables cambiaron (2 de `test_sugerencias.py`) y el «por qué» solo va en los priorizados (1 de `test_t09_detalle.py`). Se actualizaron con la nueva especificación y quedó anotado en CP-34.
5. **Defecto encontrado por Joseph (30 nov, 12 m.):** el aviso «no hay señales fuertes de atraso» salía en contratos con cuotas vencidas fuera del 20 %. Defecto en la especificación (regla por priorizado); se corrigió a «solo nivel bajo sin cuotas vencidas» (CA-30, CP-38) con 2 pruebas nuevas.
6. **Cambio de especificación (30 nov, 12:10):** el «por qué» vuelve a escribirlo el asistente en lenguaje natural, apoyado en las frases del modelo, que se muestran debajo. Se actualizaron CA-29, CA-31 y CP-39 y sus pruebas.
7. **Defecto encontrado por Joseph (30 nov, 12:24):** un contrato con 2 cuotas pagadas solo en parte aparecía en «Al día» mientras el detalle decía «vencida hace 13 días», y la línea de tiempo no mostraba su segunda cuota vencida. Defecto de código (no se contaba `fraccionada_en_curso` como deuda) y de especificación (la línea mostraba solo la primera vencida). Corregido en REQ-010, CP-42 y CP-43.
8. **Cambio de especificación (REQ-012, 1 dic):** desde la regla del 30 nov, `#/` abre «Cuotas por vencer» y la lista de contratos pasa a `#/contratos`; el menú suma «Cuotas por vencer» primero. Se actualizaron DP-027 y DP-047 (CP-27, CP-47), no por defectos.
9. **Sin otros defectos de código** en esta ejecución.

## Evidencia
```
pytest: 201 passed
frontend: Test Files 5 passed (5) · Tests 58 passed (58)
```

## Métrica del modelo (leída de `salidas/`, sin recalcular)
Recall del 20 % priorizado en los tres cortes de validación (`salidas/evaluacion_pagos.csv`): 0.496 (27 sep), 0.577 (4 oct) y 0.599 (11 oct) con regresión logística de pagos. En `salidas/comparacion_pagos_vs_gps.csv`: 0.54 solo con pagos y 0.55 con pagos más GPS (regresión logística); 0.58 y 0.57 con boosting. Los intervalos al 95 % se superponen: el GPS aún no mejora el resultado de forma clara. **Métricas del modelo final de 6 variables (relevo del 30 nov):** validación de 10 partes 0.584 (gini 0.736); fuera de tiempo (11 oct) 0.643.

## Riesgos y limitaciones
- T-04 hecho: `src/generar_archivos_app.py` crea los archivos de la app desde el modelo real; esos archivos no se suben al repositorio. Las pruebas de la app siguen usando `data_sintetica/`.
- `test_t03_csv_entrega.py` revisa el CSV de entrega real, con códigos anonimizados que el reto pide publicar; solo valida su forma y no imprime códigos. Es la única prueba que lee un archivo derivado de datos reales.
- No hay pruebas automáticas de clics en pantalla (T-18); la parte visual se verificó a mano.
- Los archivos de estado son seguros para un solo proceso del servidor.

## Conclusión y recomendación de liberación
Todo lo automatizado pasa y la cadena de trazabilidad está completa para RF-01 a RF-16. **Se recomienda liberar para la demostración.** Antes de la entrega final, repetir este informe con el modelo real (T-04) y con la regla nueva del 30 nov a las 8 p. m.

## Trazabilidad REQ → HU → CA → CP → DP → prueba
| RF | REQ | HU | CA | CP | DP | Prueba | ¿Pasa? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RF-01, RF-02 | REQ-001 | HU-001 | CA-01, CA-02 | CP-01, CP-02, CP-04, CP-05 | DP-001 y CSV de entrega | test_t02_modelo_notebook.py, test_t03_csv_entrega.py | Sí |
| RF-03, RF-04 | REQ-002 | HU-002 | CA-03, CA-04 | CP-03, CP-35 | `data_sintetica/` | test_t08_contratos_por_atender.py, test_t06_servidor.py | Sí |
| RF-05 | REQ-002 | HU-002 | CA-05 | CP-06, CP-08 | `data_sintetica/` | test_t09_detalle.py | Sí |
| RF-06, RF-07 | REQ-002 | HU-002 | CA-06, CA-07 | CP-07, CP-34 | `data_sintetica/` | test_acciones_aplicables.py, test_sugerencias.py, test_t10_agente.py, test_explicacion_respaldo.py | Sí |
| RF-08, RF-09 | REQ-003, REQ-011 | HU-003 | CA-08, CA-09 | CP-03, CP-07, CP-46 | `data_sintetica/` | test_t14_reglas.py, test_t27_recalculo.py | Sí |
| RF-10 | REQ-004 | HU-004 | CA-10..CA-14 | CP-10..CP-17, CP-47 | DP-010, DP-047 | test_t19_acceso.py, rutas.test.ts | Sí |
| RF-11 | REQ-005 | HU-005 | CA-15..CA-17 | CP-18..CP-22 | DP-018 | paginacion.test.ts (+ manual CP-21, CP-22) | Sí |
| RF-12 | REQ-006 | HU-006 | CA-18..CA-20 | CP-23..CP-25 | DP-023 | test_t21_transparencia.py, origen.test.ts | Sí |
| RF-13 | REQ-007 | HU-007 | CA-21..CA-27 | CP-27..CP-33 | DP-027 | rutas.test.ts, texto.test.ts, test_t23_pantallas_sin_compilar.py (+ manual CP-29) | Sí |
| RF-14 | REQ-008 | HU-008 | CA-28..CA-32 | CP-34, CP-36..CP-40, CP-44, CP-45 | DP-036 y `data_sintetica/` | test_t04_archivos_app.py, test_t24_frases_modelo.py, test_explicacion_respaldo.py, test_sugerencias.py (+ capturas) | Sí |
| RF-04, RF-05 (corrección) | REQ-010 | HU-002 | CA-04, CA-05 | CP-42, CP-43 | DP-036 y cuotas en la prueba | test_t04_archivos_app.py, test_t26_linea_de_tiempo.py (+ captura) | Sí |
| RF-15 | REQ-009 | HU-009 | CA-33 | CP-41 | DP-041 | filtros.test.ts (+ captura) | Sí |
| RN-09 (T-22) | — | — | — | CP-26 | — | test_t22_datos_reales_ignorados.py | Sí |

**Huecos que quedan:** RF-03 a RF-09 usan `data_sintetica/` como datos de prueba en lugar de un DP propio (es el mismo juego de datos sintéticos que usa la app). T-22 es una tarea de seguridad sin RF propio: responde a RN-09.
| RF-16 | REQ-012 | HU-010 | CA-34..CA-38 | CP-48..CP-53 | DP-048 y `data_sintetica/` (cuotas sintéticas) | test_t29_cuotas.py, rutas.test.ts, texto.test.ts (+ capturas) | Sí |
