# 05 · Tareas

Una tarea = un requisito = un commit con sus pruebas pasando. `[P]` = se puede hacer en paralelo.
**Prioridad A** = imprescindible para la demo; **B** = si hay tiempo.

| ID | Tarea | RF / RNF | Casos | Depende de | Área | Prioridad | Responsable |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ✅ T-00 | Inicializar Git, LICENSE MIT, comprobar que `data/`, `.env` y `*.xlsx` no se suben | RNF-02, RNF-04 | — | — | Base | A | |
| T-01 | Centralizar umbral, horizonte y % en `config/reglas.json` y leerlos desde `src/` | RF-08 | CP-03 | T-00 | Modelo | A | |
| ✅ T-02 | Pruebas del modelo con datos sintéticos: sin fuga, refinanciada, cuota no vencida | RF-01, RNF-05 | CP-01, CP-04, CP-05 | T-01 | Modelo | A | |
| ✅ T-03 | Validar el CSV de entrega (492 filas, columnas, rango, sin duplicados) | RF-02 | CP-02 | T-01 | Modelo | A | |
| ✅ T-04 | Generar desde el modelo real los 5 archivos de `docs/04-plan.md` sección 4, con las mismas columnas que `data_sintetica/` | RF-04, RF-05 | CP-06, CP-08 | T-02 | Modelo | A | |
| T-05 | ✅ Hecho: `data_sintetica/` (30 contratos). Pendiente en el backend: usar `salidas/` si existe y, si no, `data_sintetica/` | RNF-04 | CP-08 | T-04 | Modelo | A | |
| ✅ T-06 [P] | Esqueleto FastAPI: carga de salidas y config, servir `frontend/dist` | — | — | T-05 | Backend | A | |
| ✅ T-07 [P] | Esqueleto Vite + React + TS con el sistema visual de `docs/03-diseno.md` | — | — | T-00 | Frontend | A | |
| ✅ T-08 | `GET /api/contratos`: orden, % priorizado, «Ya en atraso» | RF-03, RF-04 | CP-03 | T-06 | Backend | A | |
| ✅ T-09 | `GET /api/contratos/{codigo}`: razones, historial, uso con días sin señal | RF-05 | CP-06, CP-08 | T-06 | Backend | A | |
| ✅ T-10 [P] | Agente: consulta herramientas (contrato, pagos, uso del vehículo, reglas de contacto), explica el caso y redacta el mensaje o nota de la acción elegida; controles de texto y respaldo | RF-06 | CP-07 | T-09 | Agente | A | |
| ✅ T-11 | `POST /api/contratos/{codigo}/accion`: aprobar o descartar; estados pendiente, aprobada, cambiada, sin acción | RF-07 | CP-07 | T-10 | Backend | A | |
| ✅ T-12 | Pantalla 1: Contratos por atender (10/20/30 %, motivo principal, acción, «Ver detalle») | RF-03, RF-04 | CP-03 | T-07, T-08 | Frontend | A | |
| ✅ T-13 | Pantalla 2: Detalle (línea de tiempo, riesgo, señales, gráficos, «Aprobar [acción]», «Cambiar acción» con bloqueadas). La explicación usa el respaldo hasta que esté T-10 | RF-05, RF-06, RF-07 | CP-06, CP-07, CP-08 | T-07, T-09, T-11 | Frontend | A | |
| ✅ T-14 | `GET/PUT /api/reglas`, `POST /api/recalcular`, `GET/PUT /api/acciones` | RF-08, RF-09 | CP-03, CP-07 | T-01, T-06 | Backend | A | |
| ✅ T-15 | Pantalla 3 · Reglas (parámetros, «Aplicar y recalcular», catálogo) | RF-08, RF-09 | CP-03 | T-12, T-14 | Frontend | B | |
| ✅ T-16 | README (instalar, correr, probar), guion de demo precargado | RNF-04 | — | T-13 | Calidad | A | |
| T-17 | ✅ (29 nov, a repetir al cerrar el modelo real) `/revisar-trazabilidad` e `/informe-pruebas` → `docs/07-informe-pruebas.md` | Todos | Todos | T-16 | Calidad | A | |
| T-18 | Validación del flujo con Playwright (`/validar-demo`) | — | — | T-15 | Calidad | B | |
| ✅ T-19 | Acceso por usuario y rol: `/api/sesion`, permisos por rol, autor en decisiones y cambios, escritura segura, pantalla de ingreso | RF-10 | CP-10..CP-17 | T-14, T-15 | Backend y Frontend | A | |
| ✅ T-20 | Lista de 10 en 10 y aviso de carga de la explicación | RF-11 | CP-18..CP-22 | T-12, T-13 | Frontend | B | |
| ✅ T-21 | Transparencia del asistente: insignia «Asistente de IA» / «Respaldo, sin IA», modo efectivo en `/api/asistente/estado`, caché con huella de reglas | RF-12 | CP-23..CP-25 | T-10, T-13 | Backend y Frontend | B | |
| ✅ T-22 | Ignorar en Git los archivos del modelo real con datos de contratos (`contratos_1nov.csv`, `razones_1nov.csv`) | RN-09, RNF-02 | CP-26 | T-04 | Calidad | A | |
| ✅ T-23 | Pulido de UX y accesibilidad: título y foco por pantalla, «Saltar al contenido», ruta inexistente, errores visibles, insignias en la cabecera, un enlace por fila, la lista recuerda capacidad y página, textos y porcentajes, confirmación honesta y «Copiar mensaje», límites en Reglas, aviso sin pantallas compiladas | RF-13 | CP-27..CP-33 | T-12, T-13, T-15 | Frontend y Backend | A | |
| ✅ T-24 | Frases del modelo tal cual en el detalle y el agente, «por qué» solo en priorizados, acciones con los nombres nuevos de variables, datos sintéticos con el formato nuevo | RF-14 | CP-36..CP-40 | T-04 | Backend y Frontend | A | |
| ✅ T-25 | Filtro «Todos / Ya deben / Al día» en la lista de contratos | RF-15 | CP-41 | T-12, T-20 | Frontend | B | |
| ✅ T-26 | Cuotas pagadas en parte como deuda («Ya deben», días de atraso) y línea de tiempo con todas las cuotas vencidas | RF-04, RF-05 | CP-42, CP-43 | T-04, T-13 | Backend y Frontend | A | |
| ✅ T-27 | «Aplicar y recalcular» ejecuta el notebook y genera los archivos de la app en segundo plano, con avance en pantalla | RF-08 | CP-46 | T-04, T-14, T-15 | Backend y Frontend | A | |
| ✅ T-28 | La pantalla de Reglas solo para el jefe: sin enlace en el menú del asesor y aviso si abre la dirección | RF-10 | CP-47 | T-19 | Frontend | A | |
| ✅ T-29 | Predicción por cuota en el servidor: `/api/cuotas`, detalle, asistente y decisión por cuota, plazo de contacto, «Ya en gestión» y datos de demostración por cuota | RF-16 | CP-48..CP-52 | T-04, T-10, T-11 | Backend | A | |
| ✅ T-30 | Pantallas: «Cuotas por vencer» como primera pestaña, detalle de cuota (motivo a la izquierda, mensaje a la derecha) y etiqueta «Ya en gestión» | RF-16 | CP-53 | T-29 | Frontend | A | |

## Ruta crítica para la demo
T-00 → T-06 (sobre datos sintéticos) → T-08 / T-09 → T-10 → T-11 → T-12 / T-13 → T-16 → T-17.
En paralelo desde el inicio: T-07 (frontend) y, del lado del modelo, T-01 → T-02 → T-04, que reemplaza los datos sintéticos por los reales sin cambiar la app. Reglas en pantalla (T-15) entra si hay tiempo; el recálculo ya queda
disponible por API en T-14.

## Cobertura de requisitos
| Requisito | Tareas |
| --- | --- |
| RF-01 | T-02 |
| RF-02 | T-03 |
| RF-03 | T-08, T-12 |
| RF-04 | T-04, T-08, T-12 |
| RF-05 | T-04, T-09, T-13 |
| RF-06 | T-10, T-13 |
| RF-07 | T-11, T-13 |
| RF-08 | T-01, T-14, T-15 |
| RF-09 | T-14, T-15 |
| RF-16 | T-29, T-30 |
| RNF-01 a RNF-05 | T-00, T-02, T-04, T-05, T-16 |
