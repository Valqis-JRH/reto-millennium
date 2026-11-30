# 07 · Informe de pruebas

**Fecha de ejecución:** lunes 30 nov 2026, 00:50 (hora de Lima) · **Versión evaluada:** commit `043ab23` más los cambios de la noche del 29 nov aún sin commit (acceso por rol, lista de 10 en 10, aviso de carga, pruebas y documentos) ·
**Alcance:** aplicación (backend FastAPI y utilidades del frontend) con datos sintéticos `CLI99xxx`. No incluye el modelo real ni el CSV de entrega (T-02, T-03, T-04 pendientes).

## Ambiente y comandos
Python 3.10.12, pytest 9.2.0, Node con Vitest 2.1.9. Datos de demostración (`data_sintetica/`), asistente apagado (`ASISTENTE_APAGADO=1`), sin Internet y sin `data/`.
- `python -m pytest -q` (la salida completa de `-v` se revisó para armar la tabla por CP; CP-24 y CP-25 se agregaron después con la T-21)
- `npm test` en `frontend/` (Vitest)

## Resultado
| | Total | Aprobadas | Fallidas | Omitidas | % aprobación |
| --- | --- | --- | --- | --- | --- |
| pytest (backend) | 113 | 113 | 0 | 0 | 100 % |
| Vitest (paginación DP-018, origen DP-023, rutas y textos DP-027) | 35 | 35 | 0 | 0 | 100 % |
| **Total** | **148** | **148** | **0** | **0** | **100 %** |

## Resultado por CP (pruebas que lo citan)
| CP | Pruebas | Aprobadas | Archivos |
| --- | --- | --- | --- |
| CP-03 | 10 | 10 | test_t08_contratos_por_atender.py, test_t14_reglas.py |
| CP-06 | 1 | 1 | test_t09_detalle.py |
| CP-07 | 40 | 40 | test_acciones_aplicables.py, test_sugerencias.py, test_t10_agente.py |
| CP-08 | 1 | 1 | test_t09_detalle.py |
| CP-10 | 2 | 2 | test_t19_acceso.py |
| CP-11 | 3 | 3 | test_t19_acceso.py |
| CP-12 | 2 | 2 | test_t19_acceso.py |
| CP-13 | 2 | 2 | test_t19_acceso.py |
| CP-14 | 3 | 3 | test_t19_acceso.py |
| CP-15 | 4 | 4 | test_t19_acceso.py |
| CP-16 | 3 | 3 | test_t19_acceso.py |
| CP-17 | 2 | 2 | test_t19_acceso.py |
| CP-18, CP-19, CP-20 | 11 | 11 | frontend/src/paginacion.test.ts (Vitest) |
| CP-23 | 3 | 3 | frontend/src/origen.test.ts (Vitest) |
| CP-24, CP-25 | 7 | 7 | test_t21_transparencia.py |
| CP-26 | 2 | 2 | test_t22_datos_reales_ignorados.py |
| CP-27 | 8 | 8 | frontend/src/rutas.test.ts (Vitest) |
| CP-28, CP-30, CP-31, CP-32 | 13 | 13 | frontend/src/texto.test.ts (Vitest) |
| CP-33 | 4 | 4 | test_t23_pantallas_sin_compilar.py |

Verificados a mano con Playwright y capturas (30 nov): foco al título, «Saltar al contenido», aviso de error con «Reintentar», un enlace por fila, la lista recuerda 30 % y página 2 al volver, «Copiar mensaje» (CP-27, CP-28, CP-29, CP-31). Sin prueba automática: **CP-29** (memoria de la lista), **CP-21** (aviso de carga, manual con captura del 29 nov), **CP-22** (la cuenta es automática; el texto «Sin resultados» se verificó a mano) y **CP-01, CP-02, CP-04, CP-05** (modelo y CSV, T-02 y T-03 pendientes). CP-07 agrupa las pruebas del agente, las sugerencias y las decisiones, porque su descripción citada cubre esos archivos.

## Defectos y hallazgos
1. **Numeración repetida (corregido):** mi archivo de acceso se había llamado `test_t15_acceso.py`, pero T-15 es la pantalla de reglas. Pasó a `test_t19_acceso.py` y se agregaron T-19 y T-20 a `docs/05-tareas.md`.
2. **Pruebas sin su CP-xx (corregido):** las 21 pruebas de acceso no llevaban el comentario; ya lo llevan.
3. **Hallazgo del evaluador sobre el asistente (30 nov):** en su mayor parte ya estaba resuelto (tiempo máximo de 25 s, un reintento, caché y último error). Se agregó lo que faltaba (RF-12, T-21): insignia de origen, modo efectivo en `/api/asistente/estado` y huella de reglas en la caché.
4. **Evaluación de UX/UI (7,4 / 10) y sus hallazgos (30 nov):** se corrigió todo lo que era cierto (RF-13, T-23). Eran falsos: «`frontend/dist` no está en el repositorio» (sí está, 11 archivos) y «Poppins se pide a Google» (ya resuelto el 29 nov).
5. **Sin defectos de código** encontrados en esta ejecución.

## Evidencia
```
platform linux -- Python 3.10.12, pytest-9.2.0, pluggy-1.7.0 -- /usr/bin/python3
rootdir: /sessions/rcw-01r4gyqzcqxgmrj97yxztya3/mnt/Reto-Millennium
============================= 100 passed in 13.39s =============================
frontend: Test Files 4 passed (4) · Tests 35 passed (35)
```

## Métrica del modelo (leída de `salidas/`, sin recalcular)
Recall del 20 % priorizado en los tres cortes de validación (`salidas/evaluacion_pagos.csv`): 0.496 (27 sep), 0.577 (4 oct) y 0.599 (11 oct) con regresión logística de pagos. En `salidas/comparacion_pagos_vs_gps.csv`: 0.54 solo con pagos y 0.55 con pagos más GPS (regresión logística); 0.58 y 0.57 con boosting. Los intervalos al 95 % se superponen, así que el GPS aún no mejora el resultado de forma clara.

## Riesgos y limitaciones
- No hay pruebas automáticas de pantalla (clics y texto): la verificación visual fue manual con Playwright. T-18 queda pendiente.
- Los archivos de estado son seguros para **un** proceso del servidor; con varios procesos habría que usar una base de datos.
- Las 100 pruebas del backend usan datos de demostración; el modelo real (T-04) aún no se conecta.
- Faltan pruebas automáticas de los CP del modelo (CP-01, CP-02, CP-04, CP-05).
- Las claves de acceso viven en `.env`; para producción corresponde un proveedor de identidad.

## Conclusión y recomendación de liberación
La aplicación pasa todo lo que hoy está automatizado. **Se recomienda liberarla para la demostración** con datos sintéticos. **No se recomienda declarar el producto completo** hasta cerrar T-04 (modelo real) y las pruebas de T-02 y T-03.

## Trazabilidad REQ → HU → CA → CP → DP → prueba
| RF | REQ | HU | CA | CP | DP | Prueba (archivo) | ¿Pasa? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RF-01, RF-02 | REQ-001 | — | CA-01, CA-02 | CP-01, CP-02, CP-04, CP-05 | — | **Sin prueba automática (T-02, T-03)** | No ejecutado |
| RF-03, RF-04 | REQ-002 | — | CA-03, CA-04 | CP-03 | `data_sintetica/` | test_t08_contratos_por_atender.py | Sí |
| RF-05 | REQ-002 | — | CA-05 | CP-06, CP-08 | `data_sintetica/` | test_t09_detalle.py | Sí |
| RF-06, RF-07 | REQ-002 | — | CA-06, CA-07 | CP-07 | `data_sintetica/` | test_acciones_aplicables.py, test_sugerencias.py, test_t10_agente.py, test_explicacion_respaldo.py | Sí |
| RF-08, RF-09 | REQ-003 | — | CA-08, CA-09 | CP-03, CP-07 | `data_sintetica/` | test_t14_reglas.py | Sí |
| RF-10 | REQ-004 | HU-004 | CA-10..CA-14 | CP-10..CP-17 | DP-010 | test_t19_acceso.py | Sí |
| RF-11 | REQ-005 | HU-005 | CA-15..CA-17 | CP-18..CP-22 | DP-018 | paginacion.test.ts (+ manual CP-21, CP-22) | Sí (parcial) |
| RF-12 | REQ-006 | HU-006 | CA-18..CA-20 | CP-23..CP-25 | DP-023 | test_t21_transparencia.py, origen.test.ts (+ captura de la insignia) | Sí |
| RF-13 | REQ-007 | HU-007 | CA-21..CA-27 | CP-27..CP-33 | DP-027 | rutas.test.ts, texto.test.ts, test_t23_pantallas_sin_compilar.py (+ capturas) | Sí (CP-29 manual) |

**Huecos conocidos:** REQ-001 a REQ-003 no tienen historia de usuario (`docs/historias/` solo tiene HU-004 y HU-005); solo RF-10 a RF-13 tienen datos DP propios; hay pruebas sin CP (`test_t06_servidor.py`, `test_explicacion_respaldo.py`).
