# Millennium: prioridad de cobranza

Hoy cobranzas actúa cuando la cuota ya se atrasó. Esta aplicación anticipa qué contratos de leasing vehicular tienen más
riesgo de pagar con **7 días o más de atraso** (o de no pagar) en las **próximas 2 semanas**, los ordena según la capacidad
del equipo, explica por qué aparece cada uno y propone una acción del catálogo con el mensaje listo para revisar.
**Una persona aprueba cada acción antes de ejecutarla.**

## Cómo funciona

```
 Historial de pagos ─┐
                     ├─▶ Modelo de riesgo ─▶ Señales que explican ─▶ Reglas de negocio ─▶ Agente de IA ─▶ Gestor
 Uso del vehículo ───┘   (probabilidad)      cada contrato           (acciones que       (explica y       (aprueba,
 (GPS, sin ubicaciones)                                               aplican)            redacta)         cambia o descarta)
```

| Pieza | Qué hace | Qué no hace |
| --- | --- | --- |
| Modelo de riesgo | Calcula la probabilidad de atraso de cada contrato con información anterior a la fecha de los datos | No decide qué hacer |
| Reglas de negocio | Deciden qué acciones del catálogo aplican a cada contrato y cuál se sugiere | No inventan acciones fuera del catálogo |
| Agente de IA | Revisa el contrato, los pagos, el uso del vehículo y las reglas de contacto; explica el caso en 2 frases y redacta el mensaje, guion o nota interna | No calcula el riesgo ni elige la acción |
| Gestor de cobranzas | Revisa, ajusta el texto y aprueba o descarta | |

## Correr la aplicación en 5 minutos

Requisitos: **Python 3.10 o superior**. No hace falta Node.js: las pantallas ya vienen compiladas en `frontend/dist`.

```bash
pip install -r requirements.txt
python -m uvicorn backend.main:app --port 8000
```

Pruebas: `python -m pytest -q` (backend) y, con Node.js, `cd frontend && npm install && npm test` (funciones de las pantallas).

Abrir **http://localhost:8000**.

- **Usuarios (obligatorio):** crear `.env` a partir de `.env.example` y poner en `USUARIOS` al menos un asesor y un jefe (`usuario:clave:rol:Nombre`, separados por «;»). Sin esa variable nadie puede entrar. Solo el rol `jefe` cambia las reglas.
- Sin datos reales, la aplicación usa **datos de demostración** (`data_sintetica/`, 30 contratos ficticios con la misma
  estructura que los reales) y lo indica en pantalla.
- **Asistente (opcional):** para que el agente redacte con Claude, crear un archivo `.env` a partir de `.env.example` con
  `ANTHROPIC_API_KEY`. Sin clave, la aplicación funciona igual con textos de respaldo. Estado del asistente:
  `http://localhost:8000/api/asistente/estado` (no muestra la clave).

### Pruebas

```bash
python -m pytest -q
```

64 pruebas automáticas: priorización, acciones que aplican, aprobación, reglas configurables, privacidad (ninguna
respuesta trae ubicaciones), explicación de respaldo y agente (con un Claude simulado, sin gastar saldo).

## Pantallas

| Pantalla | Para qué sirve |
| --- | --- |
| **Cuotas por vencer** (primera pestaña) | Las cuotas que vencen del 2 al 15 nov de los contratos al día, ordenadas por riesgo: a quién contactar, cuándo y por cuál cuota. Cada fila muestra la fecha de vencimiento, el motivo, la acción sugerida con su plazo y su estado |
| **Detalle de la cuota** | Por qué esa cuota está en riesgo (el asistente, a la izquierda) y el mensaje para el titular de la acción elegida (a la derecha), con el plazo antes del vencimiento; «Aprobar» o «Descartar» |
| **Clientes en mora** | Los contratos que ya deben una cuota (los que no entran en «Cuotas por vencer»), ordenados por riesgo: a quién cobrar primero. Cada cliente aparece en una sola de las dos pantallas. Cada fila muestra los días de atraso, el motivo principal, la acción sugerida y su estado |
| **Detalle del contrato** | Línea de tiempo de cuotas, nivel de riesgo, explicación del asistente, señales que suben o bajan el riesgo, historial de pagos y uso del vehículo. Acción sugerida con su porqué, «Cambiar acción» (las que no aplican se ven bloqueadas con su motivo), mensaje editable y «Aprobar» |
| **Reglas de negocio** | Cambiar los días de atraso que cuentan como mora, el horizonte y el porcentaje a priorizar sin tocar el código; activar o desactivar acciones del catálogo |

## El agente de IA

- **Modelo:** Claude Haiku (`ANTHROPIC_MODEL`, configurable).
- **Herramientas:** resumen del contrato, historial de pagos, uso del vehículo y reglas de contacto. Decide cuáles consultar
  (máximo 6 pasos) y la pantalla muestra qué revisó.
- **Controles:** la explicación debe ser corta y sin términos técnicos; el mensaje no puede mencionar términos judiciales,
  centrales de riesgo, terceros ni medidas sobre el vehículo. Si un texto no pasa, el agente lo corrige una vez; si vuelve a
  fallar, o no hay conexión o saldo, se usa un texto de respaldo que siempre cumple las reglas.
- **Datos enviados:** solo códigos anonimizados y señales agregadas. Nunca el archivo de pagos, coordenadas ni direcciones.
- **Costo estimado:** menos de USD 0,002 por contrato. Cada contrato y acción se consulta una sola vez.
- **Quién decide:** el asesor. El agente sugiere una acción del catálogo, no la ejecuta, y cualquier medida sobre el vehículo
  la decide Millennium.

El proyecto usa dos agentes con roles distintos, el que ayudó a construirlo y este, que va dentro de la aplicación.
El detalle de cada uno está en [`docs/08-uso-de-agentes-ia.md`](docs/08-uso-de-agentes-ia.md).

## Modelo y resultados

- **Qué se predice:** para cada contrato, la probabilidad de que alguna cuota que vence entre el 2 y el 15 de noviembre de 2026
  se pague con 7 días o más de atraso o no se pague. Fecha de los datos: 1 de noviembre de 2026. 492 contratos.
- **Entregas** (carpeta `predicciones/`):
  - Entregable 1, por contrato: `predicciones/predicciones_contrato.csv` (492 filas: `codigo_cliente`, `fecha_corte`, `probabilidad`), regla original y datos al 1 nov.
  - Entregable 2, por cuota: `predicciones/predicciones_cuota.csv` (702 filas: `codigo_cliente`, `n_cuota`, `fecha_esperada`, `probabilidad`), regla del 30 nov y GPS hasta el 8 nov (semana adicional habilitada por Millennium).
- **Métrica:** de cada 100 atrasos reales, cuántos quedan dentro del 20 % marcado como más riesgoso.
- **Resultado por cuota (entregable 2):** en una fecha que el modelo no vio, encuentra **73 %** de los atrasos dentro del 20 % priorizado
  (70 % solo con pagos; 20 % esperado al azar). En validación de 10 partes: 67 %.
- **Resultado por contrato (entregable 1):** **64 %** en la fecha que el modelo no vio; 58 % en validación de 10 partes.
- **Uso del vehículo (GPS):** la semana adicional de GPS sube la detección por cuota de 70 % a 73 % en la fecha no vista; en la validación de
  10 partes la diferencia es pequeña. Además se usa para explicar cada caso y para acciones como consultar por el vehículo.

## Reproducir el modelo con los datos reales

Los datos de Millennium son **confidenciales** (Ley 29733) y no están en este repositorio. Con acceso autorizado:

1. Copiar el Excel de cuotas y pagos en `data/excel/` y el token de la API de GPS en `.env` (`MTK_API_KEY`).
2. Desde `src/`:
   ```bash
   python 01_preparar_datos.py        # Excel a cuotas.csv y códigos de unidad
   python 02_linea_base.py            # etiqueta y línea base solo con pagos
   python descargar_gps.py --simular  # cuenta las peticiones sin llamar a la API
   python descargar_gps.py            # descarga el GPS (retoma si se corta; el límite de la API es compartido)
   python gps_diario.py               # resume el GPS por vehículo y día
   ```
3. Ejecutar el notebook `Reto_Millennium_Modelo.ipynb`, que entrena, valida y genera las salidas en `salidas/`.
4. Generar los archivos que lee la app desde esas salidas: `python src/generar_archivos_app.py`. Desde ese momento la app muestra el modelo real en lugar de los datos de demostración (reinicia el servidor). Estos archivos no se suben al repositorio.

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| `backend/` | Servidor FastAPI: priorización, acciones que aplican, decisiones, reglas y agente |
| `frontend/` | Pantallas en React con TypeScript (`src/`) y su versión compilada (`dist/`) |
| `config/` | Reglas de negocio y catálogo de acciones: lo que cambia sin tocar el código |
| `src/` y notebook | Preparación de datos, descarga del GPS y modelo |
| `salidas/` | Predicción y resultados del modelo |
| `data_sintetica/` | Datos ficticios para la demostración y las pruebas |
| `tests/` | Pruebas automáticas |
| `docs/` | Problema, análisis, diseño, plan técnico, tareas, metodología y uso de agentes de IA |
| `prototipo/` | Capturas y código del prototipo de pantallas |

## Privacidad y reglas de negocio

- Solo se usa información anterior a la fecha de los datos.
- No se usan ni se muestran coordenadas, direcciones ni recorridos. El perfil es del vehículo, no de una persona.
- Sin señal GPS no significa que el vehículo estuvo parado.
- Contacto solo al titular, de lunes a viernes de 7:00 a 20:00, sin feriados.
- Medidas sobre el vehículo (inmovilización, custodia, recuperación) las decide Millennium.
- El archivo de pagos, el token y el historial detallado por cuota nunca se suben al repositorio.

## Limitaciones

- «Aplicar y recalcular» regenera al instante los datos de demostración; con el modelo real, un cambio en los días de atraso
  o en el horizonte requiere volver a ejecutar el notebook.
- El uso del vehículo se muestra por semana.
- Las decisiones de los gestores se guardan en archivos locales (`estado/`), no en una base de datos.
- El acceso es por usuario y rol definidos en `.env` (`USUARIOS`); no hay cambio de clave desde la pantalla ni conexión a un directorio de la empresa. Ver `docs/requerimientos/REQ-004-acceso-y-trazabilidad.md`.

## Desarrollo de las pantallas

```bash
cd frontend
npm install
npm run dev     # pantallas en http://localhost:5173 contra el servidor en el puerto 8000
npm run build   # actualiza frontend/dist
```

La metodología de trabajo (desarrollo guiado por especificaciones, trazabilidad de requisitos a pruebas) está en
`docs/00-metodo-sdd.md`. El uso de agentes de IA, tanto en la construcción como dentro del producto, está en
`docs/08-uso-de-agentes-ia.md`.

## Licencia

MIT. Ver `LICENSE`.
