# Metodología de desarrollo: Spec-Driven Development (SDD)

## Principio
La especificación es la fuente de verdad. Antes de generar código se definen la intención, las reglas de negocio y
los criterios de aceptación; de ellos se derivan el diseño, el código, las pruebas y la documentación. Así cada cambio
posterior se hace sobre una base escrita, sin alterar lo ya construido.

Las etapas del ciclo de vida del software se mantienen (planificar, diseñar, desarrollar, probar, desplegar, operar).
La IA las acelera; la revisión y la aprobación son siempre humanas.

## Componentes del proyecto
| Componente | Archivo |
| --- | --- |
| Instrucciones para el agente de desarrollo | `CLAUDE.md` |
| Problema, persona e idea | `docs/01-problema.md` |
| Análisis: reglas, requisitos, datos | `docs/02-analisis.md` |
| Diseño: arquitectura, pantallas, sistema visual | `docs/03-diseno.md` |
| Plan técnico y contrato de la API | `docs/04-plan.md` |
| Tareas por requisito | `docs/05-tareas.md` |
| Requerimientos en lenguaje de negocio | `docs/requerimientos/REQ-xxx.md` |
| Casos de prueba | `docs/pruebas/` |
| Estado del trabajo | `docs/06-relevo.md` |
| Informe de pruebas | `docs/07-informe-pruebas.md` |

## Flujo por requerimiento
| Paso | Comando | Resultado |
| --- | --- | --- |
| 1. Recoger el requerimiento | `/pedir-requerimiento` | Resumen, información faltante, máximo 5 preguntas, supuestos declarados |
| 2. Análisis, desarrollo y pruebas | `/flujo-completo` | Requerimiento → historia (Given/When/Then) → casos de prueba → datos sintéticos → solución → pruebas → ejecución → informe, con aprobación en cada etapa |
| 3. Verificar trazabilidad | `/revisar-trazabilidad` | Tabla RF → CA → CP → DP → prueba, con huecos |
| 4. Informe | `/informe-pruebas` | `docs/07-informe-pruebas.md` con las pruebas ejecutadas |

## Trazabilidad
REQ requerimiento · HU historia de usuario · CA criterio de aceptación · CP caso de prueba · DP dato de prueba ·
RF / RN / RNF del análisis. Cada prueba automatizada cita su CP.

## Controles de calidad
- No se programa sin requisitos y diseño definidos.
- Ante una prueba fallida no se modifica el resultado esperado: se determina si el defecto está en el código, la prueba o
  la especificación, y se corrige con evidencia.
- No se reportan pruebas como ejecutadas si no se ejecutaron.
- Toda regla asumida se declara como supuesto.
- No se avanza de etapa sin aprobación y sin pruebas pasando.
- Entorno controlado: un hook impide al agente acceder al token y a los datos confidenciales.

## Evolución
El flujo puede distribuirse en agentes especializados (negocio, arquitectura, desarrollo, calidad, seguridad, operaciones)
coordinados por un orquestador, sobre un contexto compartido y con supervisión humana.
