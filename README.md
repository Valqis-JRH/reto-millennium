# Reto Millennium — Del volante a la cuota (HACK[CIS] UNI 2026)

Predecir qué contratos de leasing llegarán a **7 o más días de atraso** en las dos semanas siguientes a cada corte,
priorizarlos (recall@20 %) y proponer una acción de cobranza. Todo el flujo vive en esta carpeta.

## Estructura
| Ruta | Qué hay |
| --- | --- |
| `data/excel/` | Excel de Millennium (cuotas y pagos al 1 nov). **Confidencial, no se sube.** |
| `data/procesado/` | Datos limpios generados por los scripts |
| `data/gps/` | Recorrido GPS descargado de la API, una carpeta por unidad |
| `data/codigos.txt` | Códigos de unidad para la API (los genera el paso 1) |
| `src/` | Scripts numerados, se corren en orden |
| `salidas/` | CSV de predicciones y entregables |
| `docs/` | Notas del equipo |
| `.env` | Token de la API (`MTK_API_KEY=...`). **Nunca se sube ni se comparte.** |

## Cómo correr (desde la carpeta `src/`)
```
pip install -r ../requirements.txt
python 01_preparar_datos.py        # Excel -> cuotas.csv + codigos.txt
python 02_linea_base.py            # etiqueta + línea base solo pagos (recall@20 %)
python descargar_gps.py --simular  # cuenta peticiones sin llamar a la API
python descargar_gps.py            # descarga GPS 31 ago - 1 nov (retoma si se corta)
```
El token se copia desde hackcis.lat/tracks/fintech («Data del reto») a un archivo `.env` (ver `.env.example`).
El límite de la API (240/min) es **compartido** entre equipos: el script usa 60/min por defecto y guarda todo lo descargado.

## Reglas
- Solo se usa información anterior a cada fecha de corte. El estado de contratos terminados no es entrada del modelo.
- Sin señal GPS no es inactividad. El perfil es el vehículo, no una persona.
- Datos anonimizados (Ley 29733): no intentar identificar clientes ni reconstruir domicilios o rutinas.
- Umbral (7 días), ventana (14 días) y porcentaje priorizado son parámetros: la regla cambiará durante el evento.

## Línea base actual (solo pagos)
recall@20 % ≈ 0.61 evaluado en los cortes del 4 y 11 oct (azar 0.20, techo 0.69). El GPS debe superar esto.
