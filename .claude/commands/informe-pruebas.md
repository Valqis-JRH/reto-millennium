---
description: Ejecuta las pruebas y genera docs/07-informe-pruebas.md
---
Ejecuta python -m pytest -q y crea o reemplaza docs/07-informe-pruebas.md con:
fecha de ejecución, versión evaluada (commit si hay Git), alcance, ambiente, comandos usados,
total de pruebas, aprobadas, fallidas, omitidas, porcentaje de aprobación, resultado por CP,
defectos encontrados, evidencias (salida de pytest), riesgos, limitaciones, conclusión
y recomendación de liberación.

Incluye también la métrica del modelo (recall@20 % en los cortes de validación) desde salidas/,
sin recalcularla si no corriste el script que la genera.

No declares que las pruebas fueron ejecutadas si no pudiste ejecutar realmente pytest.
Al final, muestra la trazabilidad REQ → HU → CA → CP → DP → prueba.
