# REQ-011 · Recalcular el modelo real desde la pantalla de Reglas (requerimiento de usuario)

**Código:** REQ-011 · **Requisito:** RF-08 · **Regla:** RN-07 · **Tarea:** T-27 · **Historia:** HU-003 (CA-08)

## Objetivo
Que un cambio de atraso u horizonte se aplique de punta a punta sin entrar al código ni correr comandos.

## Descripción (pedido de Joseph, 30 nov, 12:56 p. m.)
Hoy, con el modelo real, cambiar el atraso o el horizonte solo guardaba la regla y pedía volver a ejecutar el notebook y `src/generar_archivos_app.py`. Ahora «Aplicar y recalcular» lo hace solo.

## Actores
Jefe de cobranzas (solo él cambia reglas y recalcula, REQ-004).

## Flujo funcional
1. El jefe cambia el atraso o el horizonte y presiona «Aplicar y recalcular».
2. La regla se guarda en `config/reglas.json` y el servidor inicia el recálculo en segundo plano (`src/recalcular_modelo.py`): **paso 1 de 2**, ejecutar el notebook completo (entrena, valida y escribe `salidas/prediccion_1nov.csv` y `salidas/razones_1nov.csv`); **paso 2 de 2**, generar los archivos de la app.
3. La pantalla muestra «Recalculando…» con el paso en curso; el botón queda bloqueado. Si se recarga la página, el aviso sigue.
4. Al terminar: «Listo: el modelo se recalculó con…». La lista ya usa las probabilidades nuevas, sin reiniciar el servidor.
5. Si falla: un aviso con el motivo, y las salidas anteriores siguen sirviendo.
6. Con datos de demostración sigue como antes: regenera `data_sintetica/` al instante.

## Reglas de negocio
RN-07 (umbral, horizonte y % son configurables). El cambio de porcentaje no recalcula: se aplica al instante.

## Validaciones
Un solo recálculo a la vez (un segundo pedido responde 409). Tiempo máximo: 20 minutos.

## Excepciones
Faltan los datos del modelo (`data/procesado/`) o una librería (`nbclient`, `ipykernel`): error con el motivo y sin tocar las salidas de la app.

## Requisitos no funcionales
El detalle del proceso se guarda en `estado/recalculo.log` (no se sube al repositorio); la pantalla no muestra códigos de contrato.

## Fuera de alcance
Recalcular en un servidor desplegado sin los datos reales.

## Criterios generales de aceptación
CA-08 actualizado en `docs/historias/HU-003.md`; caso CP-46; pruebas en `tests/test_t27_recalculo.py` (con un proceso simulado, sin correr el notebook).
