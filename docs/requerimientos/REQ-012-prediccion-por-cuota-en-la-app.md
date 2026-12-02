# REQ-012 · Predicción por cuota en la app (cambio de regla del 30 nov)

**Código:** REQ-012 · **Origen:** cambio de regla de Millennium (30 nov, 8 p. m.) y sus respuestas del 30 nov (10:13 a 10:17 p. m.) · **Datos:** sección 12 del notebook

## Objetivo
Que el asesor sepa **a quién contactar, cuándo y por cuál cuota**, enfocado en los clientes que hoy pagan bien, sin perder de vista a los que ya están en mora.

## Lo que dijo Millennium
- Entregable 2: probabilidad de atraso de **cada cuota** del 2 al 15 nov, solo contratos **al día** al 1 nov (702 cuotas de 351 contratos). Los contratos en mora ya están en gestión.
- Demo (respuesta del 30 nov, 10:15 p. m.): «el asesor gestiona clientes, pero cada gestión se organiza en torno a cuotas con fecha de vencimiento: a quién contactar, cuándo y por cuál cuota. También sigue gestionando a los clientes que ya están en mora». Cómo presentar ambas predicciones lo decide el equipo, explicando por qué.
- GPS hasta el 8 nov permitido para todas las cuotas; pagos con corte al 1 nov.

## Decisión de diseño: dos vistas
| Vista | Qué muestra | Fuente | Para qué |
| --- | --- | --- | --- |
| **1. Cuotas por vencer** (nueva, principal, primera pestaña) | Las 702 cuotas de contratos al día, ordenadas por probabilidad. Se resalta el 20 % a atender primero (140 cuotas) | `salidas/predicciones_cuota.csv` y `salidas/razones_cuota_1nov.csv` (entregable 2) | Prevenir: actuar antes del vencimiento |
| **2. Contratos por atender** (la actual, sin cambios de fondo) | Los 492 contratos, incluidos los que están en mora | Entregable 1 (como hoy) | Ver la cartera completa y seguir gestionando a los que están en mora |

Por qué así (va en las láminas): el asesor previene en los que hoy pagan bien sin perder de vista a los que ya están en mora; se muestran los dos entregables.

### Vista 1: columnas de la lista
Contrato · Cuota (n.º) · **Vence** (ej. «mié 4 nov») · Riesgo de atraso (%) · Motivo principal (`explicacion_1`) · Acción sugerida · Estado · «Ver detalle».
- Orden: probabilidad de mayor a menor.
- Las dos cuotas de un contrato suelen tener la misma probabilidad (el modelo no distingue la semana: la segunda cuota se atrasa casi igual que la primera). Lo que cambia por cuota es la fecha: **cuándo** actuar.
- Cuota ya pagada al 1 nov: probabilidad 0.001 y motivo «Esta cuota ya estaba pagada al 1 de noviembre».
- Indicar «Datos del vehículo hasta el 8 nov».

### Vista 2: Contratos por atender
Queda como está. Agregar una etiqueta «Ya en gestión» a los contratos en mora (no aparecen en la vista 1). Definición de mora (Millennium): al 1 nov tenían alguna cuota con fecha esperada hasta el 25 oct sin completar, incluidas las refinanciadas.

### Detalle de una cuota
- Cabecera: contrato, cuota, fecha de vencimiento y riesgo; línea de tiempo con las 2 cuotas, cada una con su riesgo y su fecha.
- **Izquierda, el agente explica por qué está en riesgo:** una sola frase, máximo dos motivos, basada en `explicacion_1` y `explicacion_2`. No repite lo que ya está en pantalla (cuota, fecha, porcentaje). Describe el vehículo y el contrato, nunca a la persona. Riesgo bajo: «Sin señales fuertes de atraso».
- **Derecha, el agente redacta qué decirle al titular** para la acción aprobada: 2 o 3 frases, amables, solo al titular, sin amenazas ni tono judicial; puede mencionar la fecha de vencimiento. El tono depende de la vista (ver «Tono del mensaje al titular»).
- **Acción sugerida:** sale del catálogo y de las reglas (`backend/sugerencias.py`), con un plazo antes del vencimiento que respete el horario de contacto (lun a vie, 7:00 a 20:00, sin feriados). Ej.: «antes del miércoles 4».
- Siempre decide el asesor (Aprobar / Descartar). Si la IA no responde: se muestran las frases ya redactadas.

## Tono del mensaje al titular (ajuste del 1 dic)
**Problema:** con clientes al día (vista «Cuotas por vencer»), el mensaje podía preguntar «¿Cómo va con el pago?» antes del vencimiento. Suena a desconfianza o presión hacia alguien que todavía no debe nada.

| Situación | Tono | Qué puede decir | Qué no |
| --- | --- | --- | --- |
| **Cuotas por vencer** (cliente al día) | Cobranza **preventiva**: corto y cordial | Recordar la cuota y su fecha, y ofrecer ayuda | Suponer que habrá un problema o preguntar por el pago |
| **Cliente en mora** (vista «Contratos por atender», etiqueta «Ya en gestión») | Respetuoso | Hablar del pago pendiente y ofrecer alternativas del catálogo (por ejemplo, plan de pagos) | Amenazas, tono judicial o exponer al cliente |

Ejemplo preventivo: «Buenos días, le saluda Millennium. Le recordamos que su cuota 143 vence el miércoles 4 de noviembre. Si tiene alguna consulta, estamos para ayudarle.»

Reglas que se mantienen:
- **Coherencia:** la acción sugerida coincide con el mensaje. Si el mensaje es un recordatorio, el botón dice «Aprobar recordatorio», no «Aprobar plan de pagos».
- No mencionar el GPS ni cifras internas (probabilidad, variables del modelo).
- Solo acciones del catálogo de Millennium; el mensaje pasa por la revisión automática.
- Si la IA falla, el texto fijo de respaldo sigue este mismo tono.

## Archivos de datos
| Archivo | Columnas clave |
| --- | --- |
| `salidas/predicciones_cuota.csv` | `codigo_cliente`, `n_cuota`, `fecha_esperada`, `probabilidad` |
| `salidas/razones_cuota_1nov.csv` | lo anterior + `razon_1`, `razon_2`, `explicacion_1`, `explicacion_2` y las 5 variables del modelo |
| `config/explicaciones_variables.json` | plantilla de frase de cada variable (incluidas las de la semana nueva) |

Variables del modelo por cuota: `atraso_promedio`, `dias_vencida_cuota_mas_antigua`, `cuotas_con_7_dias_atraso`, `km_semana_siguiente_frente_a_su_normal`, `porcentaje_manejo_nocturno_semana_siguiente`.

## Criterios de aceptación
1. La vista 1 lista 702 cuotas con su fecha de vencimiento y resalta las 140 primeras.
2. La vista 2 sigue funcionando y marca a los contratos en mora como «Ya en gestión».
3. El detalle de una cuota muestra el motivo (izquierda) y el mensaje para el titular (derecha) con las reglas de arriba.
4. La acción sugerida trae un plazo antes del vencimiento dentro del horario permitido.
5. Con clientes al día el mensaje solo recuerda la cuota y su fecha y ofrece ayuda (no pregunta por el pago); con clientes en mora puede hablar del pago pendiente; la acción del botón coincide con el mensaje; el texto de respaldo sigue el mismo tono. Ningún texto habla de la persona; ninguno menciona el GPS al titular salvo para consultar si el vehículo tiene algún problema.
6. `pytest` en verde y `docs/06-relevo.md` actualizado.

## Fuera de alcance
Cambiar el modelo o las salidas: los entregables ya están cerrados (copia en `versiones/2026-12-01_1400_entregables_definitivos/`).

## Trazabilidad
RF-16 y RN-11 en `docs/02-analisis.md` · HU-010 (CA-34 a CA-38) · casos CP-48 a CP-54 en `docs/pruebas/casos-prueba.md` · datos DP-048 · tareas T-29 (backend) y T-30 (pantallas) · pruebas `tests/test_t29_cuotas.py`, `frontend/src/rutas.test.ts` y `frontend/src/texto.test.ts`.

## Decisiones de implementación
- Datos de demostración: `src/generar_cuotas_sinteticas.py` crea `data_sintetica/predicciones_cuota.csv` y `razones_cuota_1nov.csv` (contratos ficticios al día, una cuota ya pagada) para que la vista funcione sin datos reales y para las pruebas.
- «Ya en gestión» = contrato que no está en el archivo de cuotas (la sección 12 del notebook ya aplicó la definición de mora de Millennium). Con los datos reales: 141 contratos.
- La decisión de una cuota se guarda con la clave `código#cuota`: no se mezcla con la del contrato ni con la otra cuota.
- El detalle de cuota reutiliza la pantalla de detalle del contrato (mismo diseño de dos columnas) con su propia ruta `#/cuota/<código>/<n.º>`.
