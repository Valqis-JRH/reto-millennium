# 03 · Diseño

## 1. Arquitectura en palabras
| Pieza | Qué hace | Habla con |
| --- | --- | --- |
| Pipeline de datos y modelo (src/, notebook) | Prepara cuotas y GPS, entrena, genera `salidas/prediccion_1nov.csv` y `salidas/razones_1nov.csv` | Datos locales |
| Servidor | Entrega la bandeja y el detalle, aplica reglas configurables, llama al agente | Pantallas, agente, salidas |
| Agente de IA (Claude) | Explica el riesgo con las razones del modelo y sugiere una acción del catálogo activo. No decide el riesgo | Servidor |
| Pantallas | Bandeja, detalle y reglas para el gestor de cobranzas | Servidor |
| Configuración | Umbral de atraso, horizonte, % priorizado, catálogo de acciones | Servidor, pipeline |

Pila: FastAPI + React con TypeScript (Vite). Detalle en `docs/04-plan.md`.
Nunca se usan coordenadas, direcciones ni posiciones del GPS.

## 2. Lista de pantallas
Referencia visual: `prototipo/prototipo_1_bandeja.png`, `prototipo_2_detalle.png`, `prototipo_3_reglas.png` (datos ficticios).

| Pantalla | Paso de la secuencia | Qué muestra | Requisitos |
| --- | --- | --- | --- |
| 1 · Bandeja priorizada | Gestor abre la bandeja | Contratos ordenados por probabilidad; botones 10 / 20 / 30 % que mueven la línea «fin del priorizado»; señal principal (Pagos o Vehículo); acción sugerida; etiqueta «Ya en atraso» (ahí toca cobrar lo vencido, no prevenir) | RF-03, RF-04 |
| 2 · Detalle del contrato | Gestor abre un contrato; agente explica | «¿Por qué aparece como riesgoso?»: explicación del asistente en lenguaje simple y señales que suben o bajan el riesgo. «¿Qué puedo hacer?»: acción sugerida del catálogo, que el gestor puede cambiar y **aprueba antes de ejecutar**. Gráficos de días de atraso por cuota y horas de uso del vehículo; días sin señal GPS rayados. Sin ubicaciones ni recorridos | RF-05, RF-06, RF-07 |
| 3 · Reglas de negocio | Variante: cambio de regla | Días de atraso que cuentan como mora, horizonte y % a priorizar, con botón «Aplicar y recalcular». Catálogo de acciones permitidas (activar o desactivar) | RF-08, RF-09 |

## 3. Sistema visual
| Elemento | Valor |
| --- | --- |
| Azul marino (títulos y texto) | `#111C46` |
| Azul Millennium (acentos y botones) | `#0868A8` |
| Fondo | `#F4F6FA` |
| Tipografía | Poppins |
| Riesgo alto / medio / bajo | Naranja / ámbar / azul; se distinguen también por luminosidad, no solo por color |

Colores tomados de la identidad visual de Millennium.

Tono: directo, cercano, en español peruano. Logo: usar el oficial de Millennium.
Prohibido: degradados morados, tarjetas de vidrio, iconos genéricos, «Bienvenido a tu panel», ventanas emergentes, banners,
falsa urgencia.

## 4. Reglas de UX y UI (las que aplican a cobranzas)
**Plataforma:** web para **computadora primero** (el usuario es el equipo de cobranzas); la vista de detalle también debe
leerse en celular.

- Una tarea y un solo botón principal por pantalla. Lo demás, con divulgación progresiva («ver detalle»).
- Motivos específicos y pocos: entre 2 y 4 señales por contrato, sin categorías vagas.
- Lenguaje sencillo, en las palabras del gestor; botones con acción concreta («Aprobar acción», no «Enviar»).
- El color significa algo: acento solo en lo que se toca; rojo solo para errores; el riesgo nunca solo por color.
- Texto de al menos 16 px y buen contraste; íconos siempre con palabra.
- Estados completos: cargando, error y vacío.
- Supervisión humana visible (Ley 31814): toda acción queda pendiente hasta que el gestor la aprueba o la cambia.
- Privacidad visible (Ley 29733): sin mapas, ubicaciones ni recorridos; una línea que diga que los datos del demo son de prueba.
- Sin trampas de diseño: nada de falsa urgencia ni opciones escondidas.

## 5. Guion del demo (1 minuto)
Propuesta (Supuesto, pendiente de confirmación):

| Segundo | Qué se ve | Qué se dice |
| --- | --- | --- |
| 0–10 | Bandeja priorizada | Hoy cobranzas llama cuando el cliente ya se atrasó |
| 10–40 | Bandeja al 20 % → abrir un contrato de riesgo alto → explicación y señales | Ordenamos por riesgo y cada alerta explica por qué |
| 40–50 | El asistente sugiere una acción; el gestor la aprueba | El agente explica y propone; la persona decide |
| 50–60 | Pantalla de reglas: cambiar 20 % → 30 % y recalcular | Si Millennium cambia la regla, se ajusta sin tocar código |

## 6. Pendientes
- Validar el prototipo con 2 usuarios fuera del equipo.
- Lista de componentes y datos por pantalla (docs/04-plan.md).
