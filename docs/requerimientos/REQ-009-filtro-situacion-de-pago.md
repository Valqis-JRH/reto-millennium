# REQ-009 · Filtro por situación de pago (requerimiento de usuario)

**Código:** REQ-009 · **Requisito:** RF-15 · **Reglas:** RN-03, RN-04 · **Tarea:** T-25 · **Historia:** HU-009

## Objetivo
Separar en la lista a los contratos con los que toca **cobrar** de aquellos con los que toca **prevenir**.

## Descripción (pedido de Joseph, 30 nov, 12:18 p. m.)
En «Contratos por riesgo» debe haber un filtro entre los que ya llevan atraso y no pagan, y los que aún no tienen atraso pero sí probabilidad. Con un nombre claro y sencillo.

## Nombres elegidos
**Todos** · **Ya deben** · **Al día**, cada uno con su cantidad. Son las mismas palabras de la tarjeta de resumen («ya deben una cuota», «están al día»).
- **Ya deben:** el contrato tiene al menos una cuota vencida sin pagar al corte (`ya_en_atraso`, la misma marca roja «días de atraso»).
- **Al día:** no tiene cuotas vencidas sin pagar; su riesgo es de las próximas cuotas.

## Actores
Asesor y jefe de cobranzas.

## Flujo funcional
1. La lista abre en «Todos».
2. Al elegir «Ya deben» o «Al día», la lista muestra solo esos contratos, en el mismo orden de riesgo y con su puesto original (#).
3. El filtro se combina con la búsqueda por código y con la paginación de 10 en 10; al cambiarlo se vuelve a la página 1.
4. La franja «Hasta aquí el 20 % a atender primero» solo se muestra en «Todos» y sin búsqueda, porque fuera de ese caso no marca el corte real.
5. Al volver del detalle, la lista recuerda el filtro elegido.

## Reglas de negocio
RN-03 y RN-04: una cuota refinanciada o fraccionada en curso, o que aún no vence, no cuenta como «ya deben».

## Validaciones
Las cantidades de cada opción salen de la lista completa del porcentaje elegido.

## Excepciones
Sin contratos en una opción: «No hay contratos en este filtro».

## Requisitos no funcionales
Botones con `aria-pressed`, dentro de un grupo con nombre; el cambio se anuncia al lector de pantalla.

## Fuera de alcance
Filtro por estado de la acción (pendiente, aprobada) y por nivel de riesgo.

## Criterios generales de aceptación
CA-33 en `docs/historias/HU-009.md`; caso CP-41; datos DP-041; pruebas en `frontend/src/filtros.test.ts`.
