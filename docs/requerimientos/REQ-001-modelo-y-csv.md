# REQ-001 · Modelo de riesgo y CSV de entrega (requerimiento de usuario)

**Código:** REQ-001 · **Requisitos:** RF-01, RF-02 · **Reglas:** RN-01 a RN-04, RN-07, RNF-05 · **Tareas:** T-01 a T-04 · **Historia:** HU-001

## Descripción (palabras del usuario)
Necesito, para cada uno de los 492 contratos activos al corte del domingo 1 de noviembre de 2026, la
probabilidad de que alguna de sus cuotas que vencen del 2 al 15 de noviembre se pague con 7 días o más
de atraso, o no se pague.

El modelo solo puede usar información conocida antes del corte. Una cuota Refinanciada no es impaga y
se conoce 7 días después de su fecha esperada; Fraccionada se conoce desde su primer pago. El GPS es
opcional: solo se usa si mejora la captura frente a usar solo pagos.

La entrega es un CSV con una fila por contrato y tres columnas: codigo_cliente, fecha_corte
(2026-11-01) y probabilidad (entre 0 y 1). Además, por contrato, las razones principales que explican
su riesgo, marcadas como «Pagos» o «Vehículo».

El umbral de atraso (7 días), el horizonte (14 días) y el porcentaje a priorizar (20 %) deben ser
configurables, porque Millennium cambiará la regla durante el evento.

## Actualización (29 nov, respuesta de Millennium)
Para la **etiqueta**, las cuotas refinanciadas y fraccionadas cuentan igual que las demás (atrasada si se completó con 7+ días o sigue pendiente; `refinanciadas_cuentan_como_atraso` en `config/reglas.json`). Para las **variables**, la refinanciación se conoce 7 días después del vencimiento: hasta entonces la cuota cuenta como impaga.

## Actores
Modelo de riesgo (interno); Millennium (recibe el CSV).

## Fuera de alcance
Cortes semanales automáticos en producción.

## Criterios de aceptación y trazabilidad
CA-01 y CA-02 en `docs/historias/HU-001.md`. Casos CP-01, CP-02, CP-04 y CP-05 (`docs/pruebas/casos-prueba-reto.md`). Datos DP-001. Pruebas: `tests/test_t02_modelo_notebook.py` (funciones del notebook oficial) y `tests/test_t03_csv_entrega.py` (formato del CSV).
