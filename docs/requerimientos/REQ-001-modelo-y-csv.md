# REQ-001 · Modelo de riesgo y CSV de entrega (requerimiento de usuario)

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
