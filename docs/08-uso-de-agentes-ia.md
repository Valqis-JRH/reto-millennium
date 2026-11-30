# Uso de agentes de IA

Este proyecto usa dos agentes de IA con roles distintos. Conviene no confundirlos.

| | Agente del equipo | Agente del producto |
| --- | --- | --- |
| Qué es | Claude, quinto miembro del equipo | Un agente con Claude Haiku dentro de la aplicación |
| Quién lo usa | El equipo, para construir la solución. Lo maneja Joseph | El asesor de cobranza, para entender cada contrato |
| Qué hace | Planifica, programa, prueba, diseña y documenta | Explica por qué un contrato aparece con riesgo y sugiere una acción del catálogo |
| Quién decide | Las personas del equipo definen y revisan cada resultado | El asesor aprueba o descarta. El agente sugiere, no ejecuta |

## 1. Agente del equipo (el que ayuda a construir)

**Método.** Trabajamos con Spec-Driven Development: la especificación escrita manda y de ella salen el diseño, el código, las pruebas y la documentación (`docs/00-metodo-sdd.md`). La IA acelera el trabajo; la revisión y la aprobación son siempre humanas.

**Instrucciones que sigue.** Están en `CLAUDE.md`:
- Antes de cualquier tarea lee `docs/06-relevo.md`, que dice en qué estado está el trabajo, y luego solo lo que esa tarea necesita.
- No agrega funciones fuera del alcance definido en `docs/02-analisis.md`. Si algo no está definido, pregunta.
- Ninguna variable usa información posterior a la fecha de corte.
- Nunca lee, copia ni sube los datos de Millennium ni el token. Un hook (`.claude/hooks/bloquear_secretos.py`) lo bloquea.
- Las pruebas usan solo datos sintéticos.

**Documentos que lee.** Problema (`01-problema.md`), análisis y reglas (`02-analisis.md`), diseño (`03-diseno.md`), plan (`04-plan.md`), tareas (`05-tareas.md`), relevo (`06-relevo.md`), guía de cambio de regla (`07-cambio-de-regla.md`), diccionario de datos, requerimientos (`docs/requerimientos/`) y casos de prueba del reto (`docs/pruebas/casos-prueba-reto.md`).

**Comandos preparados** (`.claude/commands/`), para que el agente siga siempre el mismo proceso:

| Comando | Qué hace |
| --- | --- |
| `/pedir-requerimiento` | Recoge qué se necesita antes de generar nada |
| `/flujo-completo` | Implementa un requerimiento por etapas y espera la aprobación humana al final de cada una |
| `/revisar-trazabilidad` | Revisa que cada requisito tenga caso de prueba y prueba automática |
| `/informe-pruebas` | Corre las pruebas y genera un informe |

El agente redactó estos comandos, el método (`docs/00-metodo-sdd.md`), `CLAUDE.md` y el bloqueo de datos sensibles como parte de la base del proyecto; el equipo los revisó y los aprobó.

**Qué hizo el agente y qué decidimos nosotros**

| El agente | Nosotros |
| --- | --- |
| Leyó los documentos del proyecto antes de cada tarea | Escribimos y aprobamos esos documentos |
| Propuso y ordenó las preguntas para Millennium | Decidimos qué preguntar y qué hacer con cada respuesta |
| Escribió y probó el código del modelo, el notebook y la aplicación, con pruebas automáticas | Definimos el atraso, las reglas y las variables, y revisamos los resultados |
| Verificó que no se usara información posterior al corte | Aceptamos los hallazgos, por ejemplo que el GPS aún no mejora el modelo |
| Diseñó el prototipo y redactó textos y documentación | Elegimos el flujo, los colores y los textos para cobranzas |
| Ensayó un cambio de regla y dejó una guía para aplicarlo | Decidimos cuándo y cómo aplicarlo |

**Por qué nos sirvió.** Redujo el tiempo de armar el modelo, la aplicación y la documentación, y mantuvo todo conectado a las mismas reglas (`config/reglas.json`). El riesgo de usar IA sin control lo cubrimos con la especificación escrita, el bloqueo de datos sensibles y la revisión humana de cada resultado.

## 2. Agente del producto (dentro de la aplicación)

El agente explica por qué un contrato aparece con riesgo y sugiere una acción del catálogo. Cumple estas condiciones:
- **Se apoya en datos.** Sus explicaciones salen de los datos del contrato y del vehículo (pagos y uso del vehículo), no de suposiciones sobre la persona.
- **No decide el riesgo.** La probabilidad la calcula el modelo; el agente solo la explica.
- **Respeta las reglas de acciones.** Solo sugiere acciones del catálogo, contacta únicamente al titular en el horario permitido, y cualquier medida sobre el vehículo la decide Millennium: el agente solo puede recomendar escalar el caso.
- **Siempre decide el asesor.** El agente sugiere, no ejecuta.
- **Tiene respaldo sin IA.** Si el agente no responde, la aplicación muestra una explicación generada por reglas.
