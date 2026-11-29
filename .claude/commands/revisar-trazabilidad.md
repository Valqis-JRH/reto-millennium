---
description: Revisa que cada requisito tenga historia, criterio, caso, dato y prueba
---
Revisa la trazabilidad del proyecto. No escribas código ni cambies archivos.

1. Lee docs/02-analisis.md, docs/requerimientos/, docs/historias/, docs/pruebas/ y tests/.
2. Arma una tabla: RF | REQ | HU | CA | CP | DP | prueba (archivo y función) | ¿pasa?
3. Marca los huecos: requisitos sin prueba, pruebas sin CP, CP sin requisito, IDs repetidos o rotos.
4. Corre python -m pytest -q para la columna «¿pasa?». Si no pudiste correrlo, escribe «No ejecutado».
5. Termina con la lista de acciones para cerrar cada hueco, en orden de prioridad para el demo.
