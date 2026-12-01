# 02 · Análisis

> Lo marcado como **Supuesto** está pendiente de confirmación. Todo cambio de alcance se registra primero en este archivo.

## 1. Alcance
**El producto en una frase:** un sistema para que el equipo de cobranzas de Millennium pase de cobrar
cuando la cuota ya está vencida a anticipar qué contratos se atrasarán en las próximas 2 semanas y actuar
antes, usado por los gestores de cobranza, dentro de datos anonimizados (Ley 29733), sin mostrar
ubicaciones y con aprobación humana de cada acción.

| Dentro del prototipo | Fuera (siguiente paso) |
| --- | --- |
| Probabilidad de atraso 7+ días por contrato al corte del 1 nov (492 contratos) | Cortes semanales automáticos en producción |
| Lista de contratos por atender con 10 / 20 / 30 % | Integración con el sistema de cobranzas de Millennium |
| Detalle con explicación del agente y acción sugerida | Envío real de recordatorios o llamadas |
| Reglas configurables y recálculo | Sensores del GPS (batería, señal, odómetro) |
| CSV de entrega en formato oficial | Catálogo de acciones oficial de Millennium |
| Acceso por usuario y rol, con autor en cada decisión (ampliación del 29 nov) | Inicio de sesión corporativo (SSO) y cambio de clave desde la pantalla |
| Lista de contratos de 10 en 10 y aviso de carga (ampliación del 29 nov) | |
| Transparencia del asistente: insignia de origen y modo efectivo (ampliación del 30 nov, hallazgo del evaluador) | |
| Modelo real en la app con las frases del modelo; «por qué» solo en los priorizados (30 nov) | |
| Filtro de la lista por situación de pago: Ya deben / Al día (30 nov) | |
| Pulido de UX y accesibilidad de las 3 pantallas (ampliación del 30 nov, evaluación de UX/UI) | Filtro por estado y contador de avance; vista previa del impacto antes de guardar; deshacer decisiones |

## 2. Actores y reglas del negocio
| Actor | Externo o interno | Qué quiere lograr |
| --- | --- | --- |
| Gestor de cobranzas | Externo | Saber a quién atender primero, por qué y qué hacer |
| Jefe de cobranzas (**Supuesto**) | Externo | Ajustar reglas y % a priorizar según la capacidad del equipo |
| Modelo de riesgo | Interno | Calcular la probabilidad de atraso por contrato |
| Agente de IA | Interno | Explicar el riesgo en lenguaje simple y sugerir una acción del catálogo |
| API Millennium Tracker | Externo | Entregar recorrido y eventos del vehículo |

| Código | Regla |
| --- | --- |
| RN-01 | Un contrato es positivo si alguna cuota que vence en las 2 semanas siguientes al corte termina con 7+ días de atraso, o no se paga. |
| RN-02 | Solo se usa información anterior a la fecha de corte (1 nov 2026). |
| RN-03 | Para las variables, una refinanciada cuenta como impaga hasta 7 días después de su fecha esperada, cuando se conoce la refinanciación; una fraccionada se conoce desde la fecha del primer pago. Para la etiqueta, refinanciadas y fraccionadas cuentan igual que las demás (respuesta de Millennium del 29 nov; `config/reglas.json`). |
| RN-04 | Una cuota que vence después del corte y dice «No completada al 1 nov» aún no vence: no es impaga. |
| RN-05 | Sin señal GPS no equivale a inactividad ni a cero km. |
| RN-06 | No se usan ni muestran coordenadas, direcciones ni recorridos (Ley 29733). El perfil es del vehículo. |
| RN-07 | Umbral (7 días), horizonte (14 días) y % priorizado (20 %) son configurables. |
| RN-08 | El agente solo sugiere acciones activas del catálogo y no inventa datos; el gestor aprueba antes de ejecutar. |
| RN-09 | El Excel y el token son confidenciales: no van al repositorio, capturas ni chats. |
| RN-10 | Solo el jefe de cobranzas ve la pantalla de Reglas y cambia reglas, catálogo y recálculo; el asesor ve los contratos y aprueba acciones. Cada decisión y cada cambio queda con el nombre de quien lo hizo y no se borra. |
| RN-11 | Predicción por cuota (regla del 30 nov): se predice cada cuota que vence del 2 al 15 nov solo de los contratos al día. Un contrato está en mora, y por eso «ya en gestión», si al 1 nov tenía alguna cuota con fecha esperada hasta el 25 oct sin completar, incluidas las refinanciadas. Una cuota ya pagada al corte lleva probabilidad 0,001. El plazo para actuar es el último momento permitido de contacto antes del vencimiento (lunes a viernes, 7:00 a 20:00, sin feriados). |

## 3. Requisitos funcionales
| Código | Requisito | Regla | Criterio de aceptación |
| --- | --- | --- | --- |
| RF-01 | Calcular la probabilidad de atraso de cada contrato al corte del 1 nov | RN-01..04 | CA-01: dado el historial al corte, cuando corre el modelo, entonces cada uno de los 492 contratos tiene una probabilidad entre 0 y 1 |
| RF-02 | Generar el CSV de entrega en formato oficial | RN-01 | CA-02: 492 filas; columnas codigo_cliente, fecha_corte (2026-11-01), probabilidad |
| RF-03 | Mostrar los contratos por atender ordenados por riesgo con línea de fin del priorizado (10/20/30 %) | RN-07 | CA-03: dado 20 %, cuando abro la lista, entonces los de mayor riesgo están arriba y la línea en el puesto correcto |
| RF-04 | Marcar «Ya en atraso» a contratos con cuota vencida al corte | RN-03, RN-04 | CA-04: cuota vencida sin pago o pagada solo en parte (fraccionada en curso), no refinanciada, muestra la etiqueta (corregido el 30 nov, REQ-010) |
| RF-05 | Mostrar detalle con señales que suben o bajan el riesgo y gráficos de atraso y uso | RN-05, RN-06 | CA-05: días sin señal GPS rayados; ninguna ubicación visible |
| RF-06 | Explicar el riesgo en lenguaje simple y sugerir una acción del catálogo | RN-08 | CA-06: solo cita razones del modelo; la acción pertenece al catálogo activo |
| RF-07 | Registrar aprobación o cambio de la acción por el gestor | RN-08 | CA-07: la acción queda «Pendiente» hasta que el gestor la aprueba |
| RF-08 | Cambiar umbral, horizonte y % priorizado y recalcular | RN-07 | CA-08: al pasar de 20 % a 30 %, la línea se mueve sin tocar código; al cambiar atraso u horizonte, «Aplicar y recalcular» vuelve a correr el modelo real desde la pantalla (REQ-011) |
| RF-09 | Activar o desactivar acciones del catálogo | RN-08 | CA-09: una acción desactivada deja de sugerirse |
| RF-10 | Iniciar sesión con usuario y rol; solo el jefe cambia reglas; cada decisión y cambio queda con su autor | RN-10 | CA-10..CA-14 (HU-004): sin sesión no se ve nada; el asesor recibe 403 al cambiar reglas; el historial dice quién |
| RF-11 | Mostrar la lista de contratos de 10 en 10 y avisar mientras el asistente prepara la explicación | — | CA-15..CA-17 (HU-005): páginas de 10 con contador; la explicación no cambia de texto sin aviso |
| RF-12 | Decir con claridad si la explicación viene del asistente de IA o del respaldo, mostrar el modo efectivo del asistente y no reutilizar mensajes guardados cuando cambian las reglas que los afectan | RN-08 | CA-18..CA-20 (HU-006): insignia visible; `/api/asistente/estado` dice el modo; un cambio de reglas de contacto vuelve a generar el mensaje |
| RF-13 | Navegar con teclado y lector de pantalla, ver el estado del sistema y textos correctos en las 3 pantallas; aviso claro si faltan las pantallas compiladas | RNF-03 | CA-21..CA-27 (HU-007): título y foco por pantalla; errores visibles con «Reintentar»; un enlace por fila; «del 2 al 15»; «20 %»; aprobar dice que no se envía nada; límites visibles en Reglas |
| RF-14 | Mostrar en la app las salidas del modelo real con sus frases para el asesor tal cual, y el «por qué» solo en los contratos priorizados | RN-06, RN-08 | CA-28..CA-32 (HU-008): archivos de la app desde salidas reales; frases sin reescribir; aviso de riesgo bajo; acciones con los nombres nuevos de variables |
| RF-15 | Filtrar la lista de contratos por situación de pago: «Ya deben» (cuota vencida sin pagar: toca cobrar) y «Al día» (sin deuda vencida: toca prevenir) | RN-03, RN-04 | CA-33 (HU-009): cada opción muestra su cantidad; el filtro se combina con la búsqueda y la paginación |
| RF-16 | Ver las cuotas por vencer de los contratos al día, ordenadas por riesgo, con su fecha, motivo, acción con plazo y detalle por cuota (motivo del agente a la izquierda, mensaje para el titular a la derecha); marcar «Ya en gestión» a los contratos en mora en «Contratos por atender» | RN-08, RN-11 | CA-34..CA-38 (HU-010): 702 cuotas con fecha y el 20 % resaltado; «Ya en gestión»; detalle con motivo y mensaje; plazo antes del vencimiento; ningún texto habla de la persona ni menciona el GPS al titular |

## 4. Requisitos no funcionales
| Código | Tipo | Requisito |
| --- | --- | --- |
| RNF-01 | Rapidez | La lista de contratos por atender carga en menos de 3 s con 492 contratos (**Supuesto**) |
| RNF-02 | Privacidad (Ley 29733) | Sin coordenadas, direcciones, Excel ni token en repositorio ni pantalla |
| RNF-03 | Explicación y supervisión humana (Ley 31814) | Cada alerta explicada en lenguaje simple; toda acción requiere aprobación del gestor |
| RNF-04 | Entrega | Repositorio público MIT con el CSV de predicciones; la app corre con el README usando datos sintéticos si no están los reales |
| RNF-05 | Sin fuga de información | Ninguna variable usa datos posteriores al corte (CP-01) |

## 5. Modelo de datos
- **Contrato:** codigo_cliente (CLI10027), codigo_unidad (ABCDEF1234), probabilidad, ya_en_atraso.
- **Cuota:** n_cuota, fecha_esperada, n_pagos, fecha_primer_pago, fecha_completada, comentario.
- **Señal GPS semanal** (7 días hasta el corte): km, viajes, duración de viajes y paradas, velocidad máxima, eventos por tipo, días sin señal.
- **Razón:** señal que sube o baja el riesgo (fuente: Pagos o Vehículo).
- **Acción:** nombre, activa, estado. **Regla:** umbral, horizonte, % a priorizar.

Relaciones: un contrato tiene muchas cuotas; un contrato tiene un solo vehículo (1 a 1) y muchas señales
GPS semanales; un contrato tiene muchas razones y una acción sugerida.

## 6. Secuencia del flujo principal
Gestor abre los contratos por atender → servidor entrega contratos ordenados por probabilidad y % configurado → gestor
abre un contrato → servidor envía al agente las razones del modelo → agente devuelve explicación y acción
del catálogo → gestor aprueba o cambia la acción.

Variantes: el jefe cambia la regla → recálculo → nueva línea de priorizado. Contrato sin señal GPS →
rayado en el detalle; el agente no lo interpreta como inactividad.

## 7. Estados de la acción
Sugerida por el agente → Pendiente de revisión → Aprobada / Cambiada por el gestor.

## 8. Supuestos abiertos
Catálogo de acciones (propuesta inicial, a validar con Millennium), actor «Jefe de cobranzas», número de RNF-01, si la aprobación se
guarda o solo se muestra.

## 9. Revisión cruzada
| RF | Paso | Entidades | Estado | Pantalla |
| --- | --- | --- | --- | --- |
| RF-01 | Modelo calcula | Contrato, Cuota, Señal GPS | — | — |
| RF-02 | Modelo calcula | Contrato | — | archivo |
| RF-03 | Abrir la lista | Contrato, Regla | — | 1 · Contratos por atender |
| RF-04 | Abrir la lista | Contrato, Cuota | — | 1 · Contratos por atender |
| RF-05 | Abrir contrato | Contrato, Cuota, Señal GPS, Razón | — | 2 · Detalle |
| RF-06 | Agente explica | Razón, Acción | Sugerida | 2 · Detalle |
| RF-07 | Gestor aprueba | Acción | Pendiente → Aprobada / Cambiada | 2 · Detalle |
| RF-08 | Cambio de regla | Regla, Contrato | — | 3 · Reglas |
| RF-09 | Catálogo | Acción | — | 3 · Reglas |
