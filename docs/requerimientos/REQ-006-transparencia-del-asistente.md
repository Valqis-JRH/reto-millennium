# REQ-006 · Transparencia del asistente (requerimiento de usuario)

**Código:** REQ-006 · **Requisito:** RF-12 · **Regla:** RN-08 · **Tarea:** T-21 · **Historia:** HU-006

## Objetivo
Que nadie crea que habla con la IA cuando recibe un texto de respaldo, y que un mensaje guardado no se reutilice cuando cambiaron las reglas que lo afectan.

## Descripción
Un hallazgo del evaluador (30 nov) pidió que el equipo vea el modo real del asistente y que el origen del texto sea claro. Parte del hallazgo ya estaba resuelto (tiempo máximo de 25 s con un reintento, caché por contrato y acción, último error en `/api/asistente/estado`); queda por hacer lo siguiente:
1. Una insignia visible en el recuadro «¿Por qué aparece como riesgoso?»: «Asistente de IA» o «Respaldo, sin IA».
2. `/api/asistente/estado` dice el **modo efectivo**: `agente` o `respaldo`, con el motivo (apagado, sin clave, sin librería).
3. La caché del asistente incluye una huella de las reglas que cambian lo que dice un mensaje (reglas de contacto, umbrales de acciones, umbral y horizonte, y los datos de la acción elegida).

## Actores
Asesor y jefe de cobranzas (ven la insignia); administrador técnico (revisa el modo).

## Precondiciones
Sesión iniciada (REQ-004).

## Flujo funcional
1. El asesor abre un contrato. Mientras el asistente prepara el texto ve el aviso de carga (REQ-005).
2. Al terminar ve la insignia que dice quién escribió el texto.
3. Si el jefe cambia, por ejemplo, el horario de contacto, el siguiente pedido de ese contrato vuelve a generar el mensaje en lugar de mostrar el guardado.

## Reglas de negocio
RN-08: el asistente no inventa datos y toda acción espera la aprobación del gestor.

## Validaciones
El modo efectivo es `agente` solo si hay clave, está instalada la librería y el asistente no está apagado; en cualquier otro caso es `respaldo`.

## Excepciones
Si la API falla en una consulta puntual, el texto es de respaldo, lleva la insignia «Respaldo, sin IA» y no se guarda en la caché (se vuelve a intentar la próxima vez).

## Requisitos no funcionales
La insignia no usa solo color: lleva texto. El diagnóstico no muestra la clave.

## Fuera de alcance
Guardar un registro de uso de tokens; cambiar de modelo desde la pantalla.

## Supuestos
**Supuesto:** el identificador `claude-haiku-5-5` es el vigente (se probó con la clave real el 29 nov).

## Criterios generales de aceptación
CA-18 a CA-20 en `docs/historias/HU-006.md`; casos CP-23 a CP-25; pruebas en `tests/test_t21_transparencia.py` y `frontend/src/origen.test.ts`; datos DP-023.

## Actualización (30 nov, REQ-008)
La explicación ahora es la del modelo, tal cual. La insignia «Asistente de IA» o «Respaldo, sin IA» pasa al texto de la acción (mensaje, guion o nota), que es lo que sí escribe el asistente.

**Corrección 2 (30 nov, 12:10, REQ-008):** el asistente vuelve a escribir la explicación del «por qué» (apoyado en las frases del modelo), así que el aviso de carga y la insignia de origen vuelven a ese recuadro.
