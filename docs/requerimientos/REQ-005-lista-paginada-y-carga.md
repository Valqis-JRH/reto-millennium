# REQ-005 · Lista de 10 en 10 y aviso de carga (requerimiento de usuario)

**Código:** REQ-005 · **Requisito:** RF-11 · **Tarea:** T-20 · **Historia:** HU-005

## Objetivo
Que la lista de contratos sea fácil de recorrer y que la explicación del asistente no «cambie sola» ante los ojos de la persona.

## Descripción
Con 492 contratos, mostrar todos a la vez es excesivo: la lista se muestra de 10 en 10 con «Anterior» y «Siguiente».
Y en el detalle, mientras el asistente prepara su explicación, se muestra un aviso de carga en lugar del texto de respaldo que luego se reemplazaba.

## Actores
Asesor de cobranza y jefe de cobranzas.

## Precondiciones
Haber iniciado sesión (REQ-004) y tener la lista de contratos cargada.

## Flujo funcional
1. La lista muestra los primeros 10 contratos y «Mostrando 1 a 10 de N».
2. «Siguiente» y «Anterior» recorren las páginas; el pie dice «Página X de Y».
3. Al buscar un código o cambiar 10 / 20 / 30 %, la lista vuelve a la página 1.
4. Al abrir un contrato, el recuadro «¿Por qué aparece como riesgoso?» muestra un ícono girando y «El asistente está revisando el contrato…» hasta tener la explicación (del asistente o, si no responde, el respaldo).

## Reglas de negocio
Ninguna nueva. La franja «Hasta aquí el 20 % a atender primero» se conserva y aparece en la página donde cae.

## Validaciones
Página pedida fuera de rango se ajusta a la primera o última. Con 10 contratos o menos no se muestran los botones.

## Excepciones
Búsqueda sin resultados: «Sin resultados» y sin botones. Si el asistente falla, tras la espera se muestra la explicación de respaldo.

## Requisitos no funcionales
RNF-01 (rapidez): la paginación es del lado de la pantalla y no agrega consultas. El aviso respeta la preferencia de movimiento reducido.

## Fuera de alcance
Paginación en el servidor, ordenar por columnas, recordar la página al volver del detalle.

## Supuestos
**Supuesto:** 10 por página, a pedido de Joseph.

## Criterios generales de aceptación
CA-15 a CA-17 en `docs/historias/HU-005.md`; casos CP-18 a CP-22; pruebas en `frontend/src/paginacion.test.ts` (datos DP-018) y casos manuales.

## Actualización (30 nov, REQ-008)
La explicación del recuadro «¿Por qué aparece como riesgoso?» ya llega con el detalle (frases del modelo), así que ese recuadro ya no espera al asistente. El aviso «El asistente está revisando el contrato…» sigue en el mensaje de la acción.

**Corrección 2 (30 nov, 12:10, REQ-008):** el asistente vuelve a escribir la explicación del «por qué» (apoyado en las frases del modelo), así que el aviso de carga y la insignia de origen vuelven a ese recuadro.
