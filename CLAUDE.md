# Proyecto: Millennium — cobranza preventiva
Predecir qué contratos de leasing tendrán una cuota con 7+ días de atraso (o impaga) en las 2 semanas
siguientes al corte, priorizarlos para el equipo de cobranzas y explicar por qué, con una acción sugerida
que el gestor aprueba.

## Método de trabajo: Spec-Driven Development
La especificación manda. La IA no adivina el producto: primero intención, reglas y criterios de aceptación;
de ahí salen diseño, código, pruebas y documentación. Guía completa: docs/00-metodo-sdd.md.

## Fuente de verdad
Antes de cualquier tarea, lee docs/06-relevo.md. Luego lee solo lo que tu tarea necesita:
- Problema, persona e idea: docs/01-problema.md
- Reglas, requisitos y datos del producto: docs/02-analisis.md
- Columnas del Excel y del GPS: docs/diccionario_datos.md
- Archivos que consume la app (contrato de datos): docs/04-plan.md, sección 4. Datos de prueba: data_sintetica/
- Requerimientos en lenguaje de negocio: docs/requerimientos/
- Casos de prueba propios del reto: docs/pruebas/casos-prueba-reto.md
- Pantallas: docs/03-diseno.md (colores, tipografía y reglas de UX y UI; mandan sobre cualquier otro estilo) y prototipo/
No agregues funciones fuera del alcance «Dentro» de docs/02-analisis.md. Si algo no está definido, pregunta.

## Tecnología
Python (pandas, scikit-learn) para datos y modelo; scripts numerados en src/ y el notebook
Reto_Millennium_Modelo.ipynb. Salidas en salidas/. Pruebas con pytest en tests/.
Aplicación: FastAPI (backend/) + React con TypeScript y Vite (frontend/), servidos por un solo FastAPI.
Arquitectura, contrato de la API y agente: docs/04-plan.md. Tareas y orden: docs/05-tareas.md.

## Datos (no negociable)
- Nunca leas, copies, muestres ni subas data/excel/, archivos .xlsx ni .env. Un hook lo bloquea.
- Las pruebas usan solo datos sintéticos (códigos CLI99xxx), en tests/ o data_sintetica/.
- Ninguna variable usa información posterior a la fecha de corte. Refinanciada se conoce 7 días después
  de la fecha esperada; Fraccionada, desde la fecha del primer pago.
- No se usan coordenadas, direcciones ni posiciones del GPS (Ley 29733). Sin señal GPS ≠ cero km.
- Umbral de atraso (7 días), horizonte (14 días) y % priorizado (20 %) van en configuración, no en el código.

## Trazabilidad
RF-xx → CA-xx (Given/When/Then) → CP-xx → DP-xx → prueba.
Cada prueba lleva su CP-xx como comentario. Al cerrar una tarea, muestra la cadena completa.

## Reglas de trabajo
- Una tarea = un requisito (RF-xx) = un commit con sus pruebas pasando. El commit cita el RF y las RN.
- Toda tarea incluye su prueba. pytest normal; nombres en español «dado_..._cuando_..._entonces_...».
- Nombres de documentos en español; clases, funciones y variables con nombres técnicos claros.
- El agente de IA nunca inventa datos: solo explica las razones calculadas por el modelo y sugiere
  acciones activas del catálogo. Toda acción espera la aprobación del gestor.
- Respuestas cortas y claras.

## Si una prueba falla
1. No cambies el resultado esperado para que pase.
2. Di si el defecto está en el código, la prueba o la especificación.
3. Explica el diagnóstico y corrige solo con evidencia.
4. Vuelve a correr todas las pruebas.
No declares pruebas ejecutadas si no corriste pytest. Muestra la salida real.

## Supuestos
Si una regla no está en docs/, márcala como «Supuesto» y pregunta. No inventes reglas críticas.

## Al terminar una tarea
Informa: archivos creados y modificados, decisiones, comandos a ejecutar, riesgos y limitaciones.
Actualiza docs/06-relevo.md.

## Comandos del proyecto (.claude/commands/)
/pedir-requerimiento · /flujo-completo · /revisar-trazabilidad · /informe-pruebas

## Lecciones aprendidas
(Cada vez que Claude falle en algo, anota aquí la regla. Máximo 200 líneas en todo el archivo.)
- Todo cambio, aunque sea pequeño (pantalla, texto, acceso), pasa por el método: primero RF y REQ en docs/, luego HU, CA, CP y DP, y recién después código y prueba con su CP-xx. No se cambia el producto sin dejar la cadena escrita. (29 nov: login, lista paginada y aviso de carga se hicieron primero y se documentaron después.)
