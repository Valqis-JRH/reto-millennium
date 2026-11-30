# 07 · Informe de pruebas

**Fecha de ejecución:** lunes 30 nov 2026, 01:15 (hora de Lima) · **Versión evaluada:** rama `main` más los cambios de la madrugada del 30 nov aún sin commit (pruebas del modelo y del CSV, historias HU-001 a HU-003) ·
**Alcance:** modelo (funciones del notebook oficial con datos sintéticos), CSV de entrega, aplicación (backend y funciones de las pantallas). La descarga del GPS y el modelo real (T-04) aún no terminan.

## Ambiente y comandos
Python 3.10.12, pytest 9.2.0, Node con Vitest 2.1.9. Datos de demostración (`data_sintetica/`) y cuotas sintéticas (DP-001), asistente apagado, sin Internet y sin `data/`.
- `python -m pytest -q` (la tabla por CP sale de `python -m pytest -v`)
- `npm test` en `frontend/`

## Resultado
| | Total | Aprobadas | Fallidas | Omitidas | % aprobación |
| --- | --- | --- | --- | --- | --- |
| pytest (modelo, CSV y backend) | 131 | 131 | 0 | 0 | 100 % |
| Vitest (paginación, origen, rutas y textos) | 35 | 35 | 0 | 0 | 100 % |
| **Total** | **166** | **166** | **0** | **0** | **100 %** |

## Resultado por CP (pruebas que lo citan)
| CP | Pruebas | Aprobadas | Archivos |
| --- | --- | --- | --- |
| CP-01 | 4 | 4 | test_t02_modelo_notebook.py |
| CP-02 | 4 | 4 | test_t03_csv_entrega.py |
| CP-03 | 10 | 10 | test_t08_contratos_por_atender.py, test_t14_reglas.py |
| CP-04 | 5 | 5 | test_t02_modelo_notebook.py |
| CP-05 | 5 | 5 | test_t02_modelo_notebook.py |
| CP-06 | 1 | 1 | test_t09_detalle.py |
| CP-07 | 40 | 40 | test_acciones_aplicables.py, test_sugerencias.py, test_t10_agente.py |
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
| CP-18, CP-19, CP-20, CP-22 (parte) | 11 | 11 | frontend/src/paginacion.test.ts |
| CP-23 | 3 | 3 | frontend/src/origen.test.ts |
| CP-27 | 8 | 8 | frontend/src/rutas.test.ts |
| CP-28, CP-30, CP-31, CP-32 | 13 | 13 | frontend/src/texto.test.ts |

**Verificados a mano con Playwright y capturas (29 y 30 nov):** CP-21 (aviso de carga), CP-29 (la lista recuerda capacidad y página), y la parte visual de CP-22, CP-23, CP-27, CP-28, CP-31 y CP-32 (foco, «Saltar al contenido», aviso con «Reintentar», «Copiar mensaje», insignias, límites en Reglas). Ningún CP documentado queda sin verificar.

**Prueba de las pruebas del modelo:** se metieron a propósito tres errores en una copia del notebook (usar pagos posteriores al corte, reconocer la refinanciada antes de tiempo y contar el atraso desde 8 días) y las pruebas fallaron en los tres casos.

## Defectos y hallazgos
1. **Numeración de tareas (corregido):** las pruebas de acceso pasaron de `test_t15_acceso.py` a `test_t19_acceso.py`; se registraron T-19 a T-23.
2. **Hallazgos del evaluador (29 y 30 nov):** se corrigió lo cierto (RF-12, T-21; RF-13, T-23; `.gitignore`, T-22). Eran falsos: `frontend/dist` sin versionar, Poppins pedida a Google (ya resuelto), modelo `claude-haiku-5-5` inválido y que la explicación se calcula dentro del detalle.
3. **Regla RN-03 desactualizada (corregido en documentos):** decía que una refinanciada no es impaga; Millennium respondió el 29 nov que para la etiqueta cuenta igual que las demás. El código ya lo hacía; se alinearon `docs/02-analisis.md` y REQ-001.
4. **Sin defectos de código** encontrados en esta ejecución.

## Evidencia
```
pytest: ============================= 131 passed in 14.70s =============================
frontend: Test Files 4 passed (4) · Tests 35 passed (35)
```

## Métrica del modelo (leída de `salidas/`, sin recalcular)
Recall del 20 % priorizado en los tres cortes de validación (`salidas/evaluacion_pagos.csv`): 0.496 (27 sep), 0.577 (4 oct) y 0.599 (11 oct) con regresión logística de pagos. En `salidas/comparacion_pagos_vs_gps.csv`: 0.54 solo con pagos y 0.55 con pagos más GPS (regresión logística); 0.58 y 0.57 con boosting. Los intervalos al 95 % se superponen: el GPS aún no mejora el resultado de forma clara. **Se debe recalcular cuando termine la descarga del GPS.**

## Riesgos y limitaciones
- El modelo real (T-04) aún no alimenta la app; la descarga del GPS no terminó (450 de 498 la última vez).
- `test_t03_csv_entrega.py` revisa el CSV de entrega real, con códigos anonimizados que el reto pide publicar; solo valida su forma y no imprime códigos. Es la única prueba que lee un archivo derivado de datos reales.
- No hay pruebas automáticas de clics en pantalla (T-18); la parte visual se verificó a mano.
- Los archivos de estado son seguros para un solo proceso del servidor.

## Conclusión y recomendación de liberación
Todo lo automatizado pasa y la cadena de trazabilidad está completa para RF-01 a RF-13. **Se recomienda liberar para la demostración.** Antes de la entrega final, repetir este informe con el modelo real (T-04) y con la regla nueva del 30 nov a las 8 p. m.

## Trazabilidad REQ → HU → CA → CP → DP → prueba
| RF | REQ | HU | CA | CP | DP | Prueba | ¿Pasa? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RF-01, RF-02 | REQ-001 | HU-001 | CA-01, CA-02 | CP-01, CP-02, CP-04, CP-05 | DP-001 y CSV de entrega | test_t02_modelo_notebook.py, test_t03_csv_entrega.py | Sí |
| RF-03, RF-04 | REQ-002 | HU-002 | CA-03, CA-04 | CP-03, CP-35 | `data_sintetica/` | test_t08_contratos_por_atender.py, test_t06_servidor.py | Sí |
| RF-05 | REQ-002 | HU-002 | CA-05 | CP-06, CP-08 | `data_sintetica/` | test_t09_detalle.py | Sí |
| RF-06, RF-07 | REQ-002 | HU-002 | CA-06, CA-07 | CP-07, CP-34 | `data_sintetica/` | test_acciones_aplicables.py, test_sugerencias.py, test_t10_agente.py, test_explicacion_respaldo.py | Sí |
| RF-08, RF-09 | REQ-003 | HU-003 | CA-08, CA-09 | CP-03, CP-07 | `data_sintetica/` | test_t14_reglas.py | Sí |
| RF-10 | REQ-004 | HU-004 | CA-10..CA-14 | CP-10..CP-17 | DP-010 | test_t19_acceso.py | Sí |
| RF-11 | REQ-005 | HU-005 | CA-15..CA-17 | CP-18..CP-22 | DP-018 | paginacion.test.ts (+ manual CP-21, CP-22) | Sí |
| RF-12 | REQ-006 | HU-006 | CA-18..CA-20 | CP-23..CP-25 | DP-023 | test_t21_transparencia.py, origen.test.ts | Sí |
| RF-13 | REQ-007 | HU-007 | CA-21..CA-27 | CP-27..CP-33 | DP-027 | rutas.test.ts, texto.test.ts, test_t23_pantallas_sin_compilar.py (+ manual CP-29) | Sí |
| RN-09 (T-22) | — | — | — | CP-26 | — | test_t22_datos_reales_ignorados.py | Sí |

**Huecos que quedan:** RF-03 a RF-09 usan `data_sintetica/` como datos de prueba en lugar de un DP propio (es el mismo juego de datos sintéticos que usa la app). T-22 es una tarea de seguridad sin RF propio: responde a RN-09.
