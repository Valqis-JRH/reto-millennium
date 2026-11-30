# REQ-002 · Bandeja priorizada, detalle y agente explicador (requerimiento de usuario)

**Código:** REQ-002 · **Requisitos:** RF-03 a RF-07 · **Reglas:** RN-03 a RN-08 · **Tareas:** T-08 a T-13 · **Historia:** HU-002

## Descripción (palabras del usuario)
Necesito una pantalla de computadora para el equipo de cobranzas con los contratos ordenados de mayor a
menor riesgo y una línea que marque el fin del grupo priorizado según la capacidad del equipo
(10 %, 20 % o 30 %). Cada contrato muestra su señal principal (Pagos o Vehículo) y una acción sugerida.
Los que ya deben una cuota vencida al corte llevan la etiqueta «Ya en atraso».

Al abrir un contrato veo por qué aparece como riesgoso, en lenguaje simple, con las señales que suben o
bajan su riesgo, y gráficos de días de atraso por cuota y de uso del vehículo. Los días sin señal GPS se
dibujan rayados y no significan que el vehículo estuvo parado. No se muestran ubicaciones ni recorridos.

Un asistente de IA explica el riesgo usando solo las razones calculadas por el modelo, sin inventar datos,
y sugiere una acción del catálogo activo. La acción queda pendiente hasta que el gestor la aprueba o la cambia.

## Actores
Gestor de cobranzas; agente de IA (interno).

## Fuera de alcance
Envío real de recordatorios o llamadas; integración con el sistema de cobranzas de Millennium.

## Criterios de aceptación y trazabilidad
CA-03 a CA-07 en `docs/historias/HU-002.md`. Casos CP-03, CP-06, CP-07, CP-08 y CP-34, CP-35. Datos: `data_sintetica/` (30 contratos CLI99xxx). Pruebas: `test_t08_contratos_por_atender.py`, `test_t09_detalle.py`, `test_t10_agente.py`, `test_acciones_aplicables.py`, `test_sugerencias.py`, `test_explicacion_respaldo.py`, `test_t06_servidor.py`.
