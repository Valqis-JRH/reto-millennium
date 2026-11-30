# REQ-010 · Cuotas pagadas en parte como deuda y línea de tiempo completa (corrección)

**Código:** REQ-010 · **Requisitos:** RF-04, RF-05 · **Reglas:** RN-03, RN-04 · **Tarea:** T-26 · **Historia:** HU-002 (CA-04, CA-05)

## Objetivo
Que la lista y el detalle digan lo mismo sobre la deuda de un contrato, y que la línea de tiempo no esconda cuotas vencidas.

## Descripción (Joseph, 30 nov, 12:24 p. m.)
Un contrato (puesto 146 de 492) debía las cuotas 38 y 39, pagadas solo en parte (fraccionadas en curso). El detalle decía «Cuota 38 vencida hace 13 días», pero la lista lo ponía en «Al día» y sin la marca roja, y la línea de tiempo no mostraba la cuota 39.
1. **Pagos parciales:** según Millennium (29 nov), una cuota fraccionada que sigue pendiente cuenta igual que las demás. Una cuota en estado `fraccionada_en_curso` cuenta como deuda: marca «días de atraso», filtro «Ya deben», `ya_en_atraso` y `max_dias_vencida`.
2. **Línea de tiempo:** muestra todas las cuotas vencidas y luego las 2 próximas por vencer. Si hay más de 3 vencidas: la más antigua, «y N cuotas vencidas más» y la más reciente. Una cuota pagada en parte dice «Pago parcial, vencida hace N días». Sin cuotas vencidas: la última pagada y las 2 próximas, como antes.

## Reglas de negocio
RN-03 (refinanciada conocida a los 7 días no es deuda), RN-04 (cuota que aún no vence no es deuda).

## Fuera de alcance
La variable `cuotas_vencidas_sin_pagar` y su frase las calcula el notebook; separar «pagada en parte» de «impaga» ahí es decisión del modelo.

## Criterios de aceptación y trazabilidad
CA-04 y CA-05 actualizados en `docs/historias/HU-002.md`; casos CP-42 y CP-43; datos DP-036 (contrato CLI99704) y cuotas sintéticas en la prueba; pruebas en `tests/test_t04_archivos_app.py` y `tests/test_t26_linea_de_tiempo.py`.
