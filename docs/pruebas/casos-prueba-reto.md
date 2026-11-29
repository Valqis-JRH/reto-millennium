# Casos de prueba propios del reto (mínimos)

Se completan con el formato del método (historia, criterio, datos, pasos, prioridad, tipo) al correr
/flujo-completo. Todos se prueban con datos sintéticos.

| CP | Qué comprueba | Resultado esperado | Requisito | Tipo |
| --- | --- | --- | --- | --- |
| CP-01 | Fuga de información | Ninguna variable usa datos posteriores al corte. Refinanciada cuenta desde 7 días después del vencimiento; Fraccionada desde el primer pago | RF-01, RNF-05 | Fuga |
| CP-02 | Formato del CSV | 492 filas, columnas codigo_cliente, fecha_corte (2026-11-01) y probabilidad entre 0 y 1, sin duplicados | RF-02 | Validación |
| CP-03 | Recálculo | Al cambiar umbral, horizonte o % priorizado, la bandeja cambia sin tocar código | RF-08 | Positiva |
| CP-04 | Refinanciada | Cuenta como vencida e impaga solo hasta 7 días después del vencimiento; después no | RF-01, RF-04 | Frontera |
| CP-05 | Cuota aún no vencida | «No completada al 1 nov» con fecha esperada posterior al corte no cuenta como impaga | RF-01, RF-04 | Negativa |
| CP-06 | Sin señal GPS | Se trata como variable aparte, no como cero km ni inactividad | RF-01, RF-05 | Frontera |
| CP-07 | Agente | Solo cita razones del modelo, solo sugiere acciones activas y la acción queda pendiente hasta la aprobación | RF-06, RF-07, RF-09 | Seguridad funcional |
| CP-08 | Privacidad | Ninguna salida ni pantalla contiene coordenadas, direcciones ni posiciones | RNF-02 | Privacidad |
