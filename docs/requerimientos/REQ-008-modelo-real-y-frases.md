# REQ-008 · Modelo real en la app y frases del modelo para el asesor (requerimiento de usuario)

**Código:** REQ-008 · **Requisitos:** RF-14 (y RF-01 a RF-06 con el modelo real) · **Reglas:** RN-06, RN-08 · **Tareas:** T-04, T-24 · **Historia:** HU-008

## Objetivo
Que la app muestre el modelo final con sus 6 variables y explique cada caso con las frases que ya redactó el modelo, sin reescribirlas, y sin mostrar razones débiles como si fueran alarmas.

## Descripción (pedido de Joseph, 30 nov, 11:40 a. m.)
1. El modelo final usa 6 variables con nombres en español y ya regeneró `salidas/prediccion_1nov.csv` y `salidas/razones_1nov.csv` (con `razon_1`, `razon_2`, `explicacion_1`, `explicacion_2`).
2. Usar `explicacion_1` y `explicacion_2` tal cual en el detalle y como base del agente. `explicacion_2` puede venir vacía.
3. T-04: generar los archivos que lee la app desde las salidas reales y usar los nombres nuevos de las variables.
4. Mostrar el «por qué» solo donde las razones pesan; en los contratos de riesgo bajo, un aviso del tipo «Riesgo bajo: no hay señales fuertes de atraso» (regla corregida al final).
5. El agente sigue las reglas de Millennium: se apoya en las frases, sugiere acciones del catálogo y siempre decide el asesor.

## Actores
Asesor y jefe de cobranzas; modelo de riesgo; agente de IA.

## Flujo funcional
1. Tras correr el notebook, `python src/generar_archivos_app.py` crea en `salidas/` `contratos_1nov.csv`, `historial_cuotas_1nov.csv` y `uso_vehiculo_1nov.csv`. Con ellos la app deja de usar `data_sintetica/`.
2. En la lista, el «Motivo principal» es `explicacion_1`, salvo en los de nivel bajo sin cuotas vencidas: «Sin señales fuertes de atraso».
3. En el detalle (salvo nivel bajo sin cuotas vencidas), «¿Por qué aparece como riesgoso?» muestra `explicacion_1` y `explicacion_2` tal cual, cada una con su fuente (Pagos o Vehículo). En los de nivel bajo sin cuotas vencidas, el aviso.
4. El agente recibe las frases como explicación fija y redacta solo el mensaje de la acción elegida por el asesor; la insignia «Asistente de IA» o «Respaldo, sin IA» pasa al mensaje.

## Reglas de negocio
RN-06 (sin ubicaciones), RN-08 (catálogo activo y decisión del asesor), RN-05 (sin señal no es sin uso).

## Validaciones
- Semana sin señal: menos de 4 días con buena cobertura GPS (cobertura ≥ 0,5). Un vehículo sin GPS tiene todas sus semanas sin señal.
- Estado de cada cuota al corte: pagada, vencida_impaga, refinanciada (conocida 7 días después de vencer), fraccionada_en_curso (desde el primer pago) o por_vencer.
- Nivel por ranking: alto el 20 % de arriba, medio hasta el 50 % (`config/reglas.json`, `niveles`).

## Excepciones
Contrato sin razones en `razones_1nov.csv`: se trata como sin señales fuertes. Variable desconocida en `razon_k`: se muestra su frase con fuente «Pagos» por defecto.

## Requisitos no funcionales
El generador no imprime códigos ni datos individuales. `contratos`, `razones`, `historial` y `uso` del modelo real no se suben al repositorio (`.gitignore`, CP-26).

## Fuera de alcance
Reescribir las frases (si hay que mejorarlas, se cambia `config/explicaciones_variables.json` y se vuelve a correr el notebook).

## Supuestos
Ninguno.

## Corrección (30 nov, 12 m.)
La primera versión mostraba el «por qué» solo en los priorizados (20 % de arriba). Joseph detectó un contrato en el puesto 100 de 492, con 89 % de probabilidad y cuotas vencidas de hasta 16 días, que recibía «no hay señales fuertes de atraso»: era falso. **Regla corregida:** el aviso «Riesgo bajo: no hay señales fuertes de atraso» va solo en contratos de **nivel bajo sin cuotas vencidas**; todos los demás muestran las frases del modelo.

## Criterios generales de aceptación
CA-28 a CA-32 en `docs/historias/HU-008.md`; casos CP-36 a CP-40; datos DP-036; pruebas en `tests/test_t04_archivos_app.py` y `tests/test_t24_frases_modelo.py`.

## Corrección 2 (30 nov, 12:10 p. m.)
Joseph: el «por qué» debe estar en lenguaje natural para que lo entienda el asesor. **Regla corregida:** en «¿Por qué aparece como riesgoso?» el asistente escribe la explicación en lenguaje natural apoyándose solo en `explicacion_1` y `explicacion_2` (sin agregar causas) y, debajo, se muestran esas frases tal cual bajo «Motivos de alerta». Si el asistente no responde, se muestran las frases unidas. En los contratos de riesgo bajo sin cuotas vencidas se mantiene el aviso y el asistente no lo cambia. La insignia «Asistente de IA» o «Respaldo, sin IA» vuelve al recuadro del «por qué» (y sigue en el mensaje).

**Ajuste de texto (30 nov, 12:15):** el título de las frases del modelo en el detalle es «Motivos de alerta» (antes «Señales del modelo»), a pedido de Joseph.

## Corrección 3 (30 nov, 12:40 p. m.)
Joseph: el «por qué» solo explica los motivos en sencillo; no recomienda acciones (eso va en «Acción sugerida») ni copia y pega las frases (para eso no haría falta un agente).
- Instrucciones del asistente v6: la explicación interpreta qué significan los motivos para las próximas cuotas, sin acciones ni recomendaciones y sin repetir las frases al pie de la letra.
- Control nuevo en `revisar`: se rechaza la explicación si usa palabras de acción («preguntar», «conviene», «recomendamos», «llamar», «contactar», «ofrecer», «ayudar»…) o si copia una de las frases del modelo. El asistente la corrige una vez; si vuelve a fallar, se usa el respaldo.
- Se quita el texto gris de aclaración bajo la explicación.
- El texto de la acción (mensaje, guion o nota) crece con su contenido para leerse completo sin barra de desplazamiento.

## Corrección 4 (30 nov, 12:50 p. m.)
Caso de Joseph (puesto 115): la explicación decía que el vehículo trabajó menos de lo normal, pero los motivos de alerta eran solo de pagos (el modelo no marcó el vehículo: en las últimas 2 semanas recorrió su normal). **Regla:** la explicación habla solo de los motivos de alerta que se muestran debajo; el uso del vehículo y el historial sirven solo para redactar el mensaje. Instrucciones v7 y control nuevo: si la explicación menciona el vehículo (vehículo, km, GPS, manejo, recorrido…) y ningún motivo es de Vehículo, se rechaza y el asistente corrige una vez o se usa el respaldo.
