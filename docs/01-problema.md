# 01 · Problema

## 1. El reto
Anticipar qué contratos de leasing vehicular tendrán una cuota con 7 o más días de atraso, o impaga, en las dos semanas
siguientes a la fecha de corte, y proponer qué debería hacer cobranzas con cada caso.

1. **Predecir:** probabilidad por contrato.
2. **Priorizar:** quiénes merecen atención primero.
3. **Proponer:** una acción de cobranza para cada caso.

| Aspecto | Definición |
| --- | --- |
| Fecha de corte | 1 de noviembre de 2026 |
| Periodo a predecir | Cuotas con vencimiento del 2 al 15 de noviembre de 2026 |
| Contratos | 492 activos al corte |
| Datos | Historial de cuotas y pagos (anonimizado) y uso del vehículo vía GPS, unidos por código de unidad (1 a 1) |
| Entrega del modelo | CSV con `codigo_cliente`, `fecha_corte`, `probabilidad` |
| Métrica | Atrasos reales capturados dentro del 20 % de contratos marcados como más riesgosos, frente a una línea base que solo usa pagos |
| Utilidad | Cada alerta debe tener motivo y acción sugerida |

**Reglas:** solo información anterior al corte; la ausencia de señal GPS no equivale a inactividad; el perfil es del
vehículo, no de una persona; la solución debe adaptarse a un cambio de regla de negocio sin modificar el código.

## 2. Persona
Integrante del equipo de cobranzas que revisa contratos y decide a quién contactar y qué acción tomar.

| Dimensión | Descripción |
| --- | --- |
| Dice | «Necesito saber a quién llamar primero, por qué, y qué le ofrezco.» |
| Piensa y siente | Quiere actuar a tiempo; teme molestar a quien iba a pagar o no ver a quien se atrasará. Necesita confiar en la alerta. |
| Hace | Revisa el historial de pagos y contacta a quienes ya se atrasaron. Prioriza, registra gestiones y da seguimiento. |
| Ve | Fechas de pago, atrasos y contratos. El uso del vehículo existe, pero no está combinado en una alerta. |
| Dolores | La gestión empieza cuando el atraso ya ocurrió. Hay más casos que tiempo. Una alerta sin motivo no se puede usar ni defender. |
| Ganancias | Detectar riesgos antes, dedicar el tiempo a los casos correctos, entender cada alerta y aprobar una acción sugerida. |

## 3. Situación actual
1. Cobranzas revisa el historial de pagos.
2. Se contacta a quien ya se atrasó: la intervención ocurre después del atraso.
3. La lista no distingue a quien pagaría solo, por lo que se invierte tiempo en casos que no lo necesitan.
4. El uso del vehículo no se combina con los pagos.

Costo: cuotas que no ingresan a tiempo, contactos innecesarios y alertas sin motivo.

## 4. Causas
1. La gestión parte del historial de pagos, un indicador rezagado.
2. El historial indica si se pagó, no por qué.
3. El GPS es ruidoso, describe al vehículo y no está integrado con los pagos.
4. Una alerta sin motivo ni acción no genera confianza.
5. Oportunidad: una lista priorizada con probabilidad, motivos legibles y una acción sugerida que una persona revisa.

## 5. Problema definido
**Necesidad:** cobranzas necesita saber, antes del atraso, qué contratos tienen mayor riesgo en las próximas dos semanas,
para usar su capacidad limitada en los casos correctos y con la acción adecuada.

**Insight:** el valor está en separar a quien se atrasará de quien se pondrá al día solo, y en explicarlo. Con una capacidad
del 20 %, cada contacto mal dirigido es un atraso real que no se atiende.

## 6. Solución: mesa de priorización para cobranzas
Ordena los contratos por riesgo, muestra las señales que explican cada alerta (pagos y uso del vehículo) y sugiere una acción
de un catálogo permitido, que una persona revisa antes de ejecutar. Los parámetros (% priorizado, umbral de atraso, horizonte)
se configuran sin tocar el código.

| Rol | Responsabilidad |
| --- | --- |
| Modelo predictivo | Calcula la probabilidad de atraso por contrato |
| Agente de IA | Explica en lenguaje simple por qué aparece cada contrato y propone una acción del catálogo. No decide el riesgo |
| Gestor de cobranzas | Revisa y aprueba la acción antes de ejecutarla |

**Hallazgo del análisis:** en una muestra de 80 vehículos, las señales de GPS no mejoraron de forma detectable la captura
frente al historial de pagos (margen ±12 puntos). El historial de pagos es la señal principal; el GPS se mantiene como
contexto explicativo.

**En 30 segundos:** hoy cobranzas actúa cuando el cliente ya se atrasó. La mesa de priorización ordena los contratos por
riesgo, explica por qué aparece cada uno y sugiere una acción que una persona aprueba. Se mide por los atrasos reales
capturados dentro del 20 % priorizado y se ajusta sin tocar código si cambia la regla.

## 7. Temas por confirmar con Millennium
Proceso real de cobranzas y canales de contacto, acciones permitidas y aprobaciones, costo relativo de cada tipo de error y
naturaleza del cambio de regla previsto. Mientras tanto se aplican los supuestos de `docs/02-analisis.md`.

## Referencias del sector
- Sutherland, *AI and the New Science of Collections*: https://www.sutherlandglobal.com/insights/blog/ai-and-the-new-science-of-collections
- McKinsey, *The analytics-enabled collections model*: https://www.mckinsey.com/industries/financial-services/our-insights/the-analytics-enabled-collections-model
- Experian, *Optimizing portfolio growth in debt collections*: https://www.experian.com/blogs/global-insights/optimizing-portfolio-growth-in-debt-collections/
- FIS, *Beyond the dashboard*: https://www.fisglobal.com/engagement/landing/general/beyond_the_dashboard_creating_the_next_gen_of_auto_finance
- Transportation Research Part E (2024), predicción de impago con trayectorias GPS: https://ideas.repec.org/a/eee/transe/v183y2024ics1366554524000358.html
- CGAP, *Putting Gig Data to Work*: https://www.cgap.org/sites/default/files/publications/Putting%20Gig%20Data%20To%20Work.pdf
