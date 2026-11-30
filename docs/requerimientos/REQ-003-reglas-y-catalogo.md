# REQ-003 · Reglas de negocio y catálogo de acciones (requerimiento de usuario)

**Código:** REQ-003 · **Requisitos:** RF-08, RF-09 · **Reglas:** RN-07, RN-08 · **Tareas:** T-01, T-14, T-15 · **Historia:** HU-003

## Descripción (palabras del usuario)
Necesito una pantalla donde cambiar los días de atraso que cuentan como mora, el horizonte de predicción
y el porcentaje de contratos a priorizar, con un botón «Aplicar y recalcular» que actualice la bandeja sin
tocar el código.

En la misma pantalla quiero activar o desactivar las acciones del catálogo (recordatorio, llamada, acuerdo
de pago, revisar GPS, monitorear). El asistente solo puede sugerir acciones activas.
Supuesto: catálogo inicial propuesto, a validar con Millennium.

## Actualización
El catálogo final tiene 6 acciones base de Millennium y 3 propuestas del equipo (respuesta de Millennium del 29 nov). Desde REQ-004, solo el jefe de cobranzas cambia reglas y catálogo.

## Actores
Jefe de cobranzas.

## Criterios de aceptación y trazabilidad
CA-08 y CA-09 en `docs/historias/HU-003.md`. Casos CP-03 y CP-07. Pruebas: `test_t14_reglas.py` y, para el catálogo, `test_sugerencias.py`.
