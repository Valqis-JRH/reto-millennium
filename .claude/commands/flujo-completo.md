---
description: Implementa el flujo completo de análisis, desarrollo y pruebas para un requerimiento
---
Implementa el flujo completo de análisis, desarrollo y pruebas para el requerimiento: $ARGUMENTS
Trabaja por etapas y conserva la trazabilidad entre todos los entregables. Detente al final de cada etapa,
muestra lo que hiciste y espera mi aprobación antes de seguir (revisión humana).

## Etapa 1: requerimiento
Crea o completa docs/requerimientos/REQ-xxx.md con: código, nombre, objetivo, descripción, actores,
precondiciones, flujo funcional, reglas de negocio (RN-xx de docs/02-analisis.md), validaciones,
excepciones, requisitos no funcionales, fuera de alcance, supuestos y criterios generales de aceptación.

## Etapa 2: historia de usuario
Crea docs/historias/HU-xxx.md con: código, título, formato «Como… quiero… para…», descripción funcional,
precondiciones, criterios de aceptación CA-xx en formato Given/When/Then, reglas relacionadas,
dependencias y Definition of Done.

## Etapa 3: casos de prueba
Agrega a docs/pruebas/casos-prueba.md casos positivos, negativos, de validación, de fuga de información,
de privacidad y de frontera. Cada caso: código CP-xx, historia y criterio relacionados, nombre, objetivo,
precondiciones, datos de entrada, pasos, resultado esperado, prioridad, tipo y si se puede automatizar.
Incluye los casos de docs/pruebas/casos-prueba-reto.md que apliquen.

## Etapa 4: datos de prueba
Crea tests/datos/DP-xxx.json (o .csv) con datos 100 % sintéticos que imiten las columnas de
docs/diccionario_datos.md: código del dato, caso relacionado, contrato CLI99xxx, cuotas, pagos,
comentario, fecha de corte y resultado esperado. Nunca copies filas del Excel real.

## Etapa 5: solución
Implementa en src/ (o en la carpeta de la app, según docs/06-relevo.md) solo lo que pide el requerimiento.
Parámetros en configuración. Sin datos posteriores al corte. Sin coordenadas ni direcciones.

## Etapa 6: pruebas automatizadas
Implementa en tests/ las pruebas de los casos documentados: pytest, Arrange-Act-Assert,
@pytest.mark.parametrize cuando corresponda, nombres «dado_..._cuando_..._entonces_...»,
el CP-xx como comentario, sin depender de Internet ni de data/, sin compartir estado entre pruebas.

## Etapa 7: ejecución
Ejecuta: python -m pytest -q
Si una prueba falla:
1. No cambies automáticamente el resultado esperado.
2. Determina si el defecto está en el código, la prueba o la especificación.
3. Explica el diagnóstico.
4. Corrige únicamente cuando exista evidencia suficiente.
5. Vuelve a ejecutar todas las pruebas.

## Etapa 8: informe
Actualiza docs/07-informe-pruebas.md (ver /informe-pruebas).
No declares que las pruebas fueron ejecutadas si no pudiste ejecutar realmente pytest.

Al final, muestra los archivos creados y la trazabilidad completa:
REQ → HU → CA → CP → DP → prueba automatizada.
