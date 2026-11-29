# 03 · Diseño

## 1. Arquitectura en palabras
| Pieza | Qué hace | Habla con |
| --- | --- | --- |
| Pipeline de datos y modelo (src/, notebook) | Prepara cuotas y GPS, entrena, genera `salidas/prediccion_1nov.csv` y `salidas/razones_1nov.csv` | Datos locales |
| Servidor | Entrega la lista de contratos por atender y el detalle, aplica reglas configurables, llama al agente | Pantallas, agente, salidas |
| Agente de IA (Claude) | Explica el riesgo con las razones del modelo y sugiere una acción del catálogo activo. No decide el riesgo | Servidor |
| Pantallas | Contratos por atender, detalle y reglas para el gestor de cobranzas | Servidor |
| Configuración | Umbral de atraso, horizonte, % priorizado, catálogo de acciones | Servidor, pipeline |

Pila: FastAPI + React con TypeScript (Vite). Detalle en `docs/04-plan.md`.
Nunca se usan coordenadas, direcciones ni posiciones del GPS.

## 2. Lista de pantallas
Referencia visual: `prototipo/prototipo_1_bandeja.png` (pantalla «Contratos por atender»), `prototipo_2_detalle.png`,
`prototipo_3_reglas.png`. Código fuente del prototipo: `prototipo/fuente/*.dc.html` (datos ficticios).
Prototipo interactivo: https://claude.ai/artifact/F1uSvr3tTWtC4dkHFUaTxG

| Pantalla | Qué muestra | Requisitos |
| --- | --- | --- |
| 1 · Contratos por atender | Título «¿A quién atiendo primero?». Selector «Priorizar (capacidad del equipo)» 10 / 20 / 30 %. Cuatro indicadores: contratos con cuotas del 2 al 15 nov, a atender primero, cuántos ya deben una cuota y cuántos están al día, vehículos que trabajan 30 % menos de lo normal. Tabla: contrato y «Cuota N vence el D nov», distintivo rojo «N días de atraso» si ya debe, probabilidad con barra y nivel, motivo principal (Pagos o Vehículo), acción sugerida (nombre corto), estado (Por aprobar, Aprobada, Sin acción) y botón «Ver detalle». Una franja marca «Hasta aquí el 20 % a atender primero» | RF-03, RF-04 |
| 2 · Detalle del contrato | Cabecera: código, prioridad y vehículo; línea de tiempo de 3 cuotas (vencida en rojo, por vencer en gris); riesgo a la derecha. «¿Por qué aparece como riesgoso?»: explicación corta del asistente y 2 a 4 señales con «Sube el riesgo» o «Baja el riesgo». «¿Qué puedo hacer?»: tarjeta con la acción sugerida y su «Por qué»; botón chico «Cambiar acción» que abre las acciones que aplican y, aparte y bloqueadas, las que «No aplican a este contrato» con su motivo; aviso de horario de contacto; nota opcional; botón principal «Aprobar [acción]» y secundario «Descartar: no hacer nada con este contrato». Gráficos: historial de pagos (cuota vencida rayada en rojo) y uso del vehículo por día con la línea de «lo normal» | RF-05, RF-06, RF-07 |
| 3 · Reglas de negocio | Atraso que cuenta como mora, horizonte y % a priorizar, con «Aplicar y recalcular». Catálogo de 9 acciones (6 de Millennium y 3 propuestas, columna Origen) que se activan o desactivan. «Reglas que cumple toda acción»: solo el titular, horario, tono, vehículo, redacción | RF-08, RF-09 |

## 3. Sistema visual
Pocos colores: cada color tiene un solo significado.

| Color | Uso (y nada más) |
| --- | --- |
| Rojo `#B42318` (fondo suave `#FEF3F2`) | Riesgo alto, cuota vencida, días de atraso, «Sube el riesgo» |
| Ámbar `#8A5A00` (fondo `#FFF4D6`) | Riesgo medio |
| Azul Millennium `#0868A8` | Solo lo que se toca: botones, enlaces, selección, acción sugerida |
| Azul marino `#111C46` | Títulos, texto y la tarjeta destacada de «A atender primero» |
| Grises (`#4A5B70`, `#9AA7B8`, `#EDF1F6`) | Etiquetas Pagos y Vehículo, estados, riesgo bajo, gráficos |
| Fondo | `#F4F6FA` |

Tipografía: Poppins. El nivel de riesgo siempre va escrito (Alto, Medio, Bajo), nunca solo por color. No se usa verde.
Prohibido: degradados morados, tarjetas de vidrio, iconos genéricos, «Bienvenido a tu panel», ventanas emergentes, banners,
falsa urgencia.

## 4. Reglas de UX, UI y textos
**Plataforma:** web para **computadora primero** (el usuario es el equipo de cobranzas).

- El gestor no debe adivinar nada: cada número dice de qué es y cada etiqueta, qué significa.
- Poco texto. Lo visual primero (línea de tiempo, barras, colores con significado).
- Un solo botón principal por pantalla. Lo demás, con divulgación progresiva («Ver detalle», «Cambiar acción»).
- Motivos específicos y pocos: entre 2 y 4 señales por contrato.
- Lenguaje de cobranzas, no técnico: «lo normal» (no «su propio promedio»), «horas de manejo» (no «en movimiento»),
  «Contratos por atender» (no «bandeja»), «Datos hasta el…» (no «corte»), «días» completo (no «d»).
- Frases normales: sin separadores «·», guiones largos ni símbolos «=».
- Se describe el vehículo y el contrato, nunca la conducta de la persona («el vehículo trabajó 46 % menos de lo normal»,
  no «el conductor dejó de trabajar»).
- El gestor no puede elegir acciones incoherentes: las que no aplican se ven bloqueadas con su motivo
  (las reglas salen de `backend/sugerencias.py` y `config/acciones.json`).
- Contacto: solo el titular, lunes a viernes de 7:00 a 20:00, sin feriados (`config/reglas.json`, `proximo_contacto`).
- Supervisión humana (Ley 31814): toda acción queda pendiente hasta que el gestor la aprueba o la cambia.
- Privacidad (Ley 29733): sin mapas, ubicaciones ni recorridos.
- Estados completos: cargando, error y vacío.

## 5. Guion del demo (1 minuto)
Propuesta (Supuesto, pendiente de confirmación):

| Segundo | Qué se ve | Qué se dice |
| --- | --- | --- |
| 0–10 | Contratos por atender | Hoy cobranzas llama cuando el cliente ya se atrasó |
| 10–40 | Lista al 20 % → abrir un contrato de riesgo alto → explicación y señales | Ordenamos por riesgo y cada alerta explica por qué |
| 40–50 | El asistente sugiere una acción; el gestor la aprueba | El agente explica y propone; la persona decide |
| 50–60 | Pantalla de reglas: cambiar 20 % → 30 % y recalcular | Si Millennium cambia la regla, se ajusta sin tocar código |

## 6. Pendientes
- Validar el prototipo con 2 usuarios fuera del equipo.
- Lista de componentes y datos por pantalla (docs/04-plan.md).
