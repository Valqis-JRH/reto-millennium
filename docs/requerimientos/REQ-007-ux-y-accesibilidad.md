# REQ-007 · Pulido de UX y accesibilidad de las pantallas (requerimiento de usuario)

**Código:** REQ-007 · **Requisito:** RF-13 · **Regla:** RNF-03 (explicación y supervisión humana) · **Tarea:** T-23 · **Historia:** HU-007

## Objetivo
Que la demo en vivo no falle en silencio, que se pueda usar con teclado y lector de pantalla y que la interfaz no prometa más de lo que hace.

## Descripción
La evaluación de UX/UI del 30 nov (7,4 / 10) y sus hallazgos señalaron puntos de bajo costo y alto efecto. Se corrigen todos los que eran ciertos:
1. **Navegación:** título de la pestaña por pantalla, foco en el título al cambiar de pantalla, `aria-current` en el menú, enlace «Saltar al contenido» y pantalla «No encontramos esa página» para direcciones que no existen.
2. **Cabecera:** si falla la carga de la fecha de corte se muestra un aviso con «Reintentar»; insignias con texto «Datos: demostración / modelo» y «Asistente: IA / respaldo, sin IA».
3. **Lista:** un solo enlace por fila («Ver detalle»); aviso para lector de pantalla con el resultado; al volver del detalle se conservan la capacidad elegida, la página y la búsqueda (si el jefe cambió el porcentaje en Reglas, se usa el nuevo).
4. **Textos:** «Cada contrato tiene cuotas que vencen del 2 al 15 de noviembre» (antes «entre el 2 al 15»); porcentajes con espacio, «20 %» (norma de la RAE y de `CLAUDE.md`).
5. **Detalle:** la confirmación dice fecha y hora y que aprobar no envía nada al titular; botón «Copiar mensaje»; «Reintentar» si falla la carga.
6. **Reglas:** se muestran los límites permitidos de cada valor, asociados a sus botones; el texto ya no promete que el modelo real recalcula solo; los controles se agrupan con `fieldset`; aviso de cambios sin aplicar.
7. **Sin pantallas compiladas:** si falta `frontend/dist`, la raíz responde una página que explica cómo compilarlas, en lugar de un error. Además, el servidor no entrega archivos fuera de `frontend/dist`.

## Actores
Asesor y jefe de cobranzas; evaluador de la demo; administrador técnico.

## Precondiciones
Sesión iniciada (REQ-004), salvo el punto 7.

## Reglas de negocio
RNF-03; RN-08 (toda acción espera la aprobación del gestor y el envío no es automático).

## Validaciones
Código de contrato en la dirección: letras, números o guion, hasta 20 caracteres; si no, «No encontramos esa página».

## Excepciones
Sin acceso al portapapeles: «No se pudo copiar, selecciona el texto».

## Requisitos no funcionales
Las insignias y estados usan texto, no solo color. El foco no se pierde al cambiar de pantalla.

## Fuera de alcance
Contador de avance y filtro por estado, vista previa del impacto antes de guardar, deshacer decisiones (el registro de decisiones solo agrega, por trazabilidad), aviso al salir con un mensaje sin aprobar.

## Supuestos
Ninguno nuevo.

## Criterios generales de aceptación
CA-21 a CA-27 en `docs/historias/HU-007.md`; casos CP-27 a CP-33; pruebas en `frontend/src/rutas.test.ts`, `frontend/src/texto.test.ts` y `tests/test_t23_pantallas_sin_compilar.py`; datos DP-027.
