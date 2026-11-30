> **Desde el 30 nov (REQ-011):** en la pantalla «Reglas de negocio», el jefe cambia el atraso o el horizonte y presiona «Aplicar y recalcular». La app ejecuta el notebook y genera los archivos de la pantalla sola (cerca de 1 a 3 minutos) y avisa al terminar. No hace falta correr comandos ni reiniciar el servidor. Los pasos manuales de abajo quedan como respaldo (`python src/recalcular_modelo.py` hace lo mismo desde PowerShell).

# 07 · Cómo aplicar un cambio de regla de negocio

Millennium anuncia el cambio el **lunes 30 nov a las 8:00 p. m.** por el canal oficial de anuncios del track Fintech.
La entrega es una sola, el **miércoles 2 dic a las 4:00 p. m.**, y todo (CSV, repositorio, video y láminas) debe incluir la
regla nueva. El anuncio dirá si afecta las predicciones, las alertas, las acciones sugeridas o varias a la vez.

**Todas las reglas viven en un solo archivo: `config/reglas.json`.** Lo leen el notebook del modelo y la app.
El catálogo de acciones está en `config/acciones.json`.

## 1. Dónde está cada regla

| Regla | Dónde | ¿Hay que volver a correr el notebook? |
| --- | --- | --- |
| Atraso que cuenta como mora (hoy 7 días) | `reglas.json` → `umbral_dias_atraso` | Sí |
| Horizonte de predicción (hoy 14 días) | `reglas.json` → `horizonte_dias` | Sí |
| Fecha de corte (hoy 2026-11-01) | `reglas.json` → `fecha_corte` | Sí |
| Si las refinanciadas cuentan como atraso (hoy sí) | `reglas.json` → `modelo.refinanciadas_cuentan_como_atraso` | Sí |
| Días hasta conocer una refinanciación (hoy 7) | `reglas.json` → `modelo.dias_hasta_conocer_refinanciada` | Sí |
| Días de GPS que se usan (hoy 1 sep al 31 oct) | `reglas.json` → `modelo.primer_dia_gps`, `modelo.ultimo_dia_gps` | Sí |
| % de contratos a priorizar (hoy 20 %) | `reglas.json` → `pct_priorizado` | No: la lista se vuelve a cortar al instante. El CSV no cambia |
| Niveles alto, medio y bajo | `reglas.json` → `niveles` | No |
| Cuándo se sugiere o bloquea cada acción (caída de uso 30 %, 14 días para escalar, 2 semanas sin señal, 3 cuotas para plan de pagos) | `reglas.json` → `umbrales_acciones` | No |
| Horario de contacto, feriados, solo el titular | `reglas.json` → `contacto` | No |
| Acciones permitidas (activar, desactivar, agregar) | `config/acciones.json` | No |
| Lo que toda acción debe cumplir (se muestra en la pantalla de Reglas) | `reglas.json` → `reglas_de_toda_accion` | No |

`umbral_dias_atraso`, `horizonte_dias` y `pct_priorizado` también se cambian desde la pantalla **Reglas de negocio**
de la app: escribe en el mismo archivo y registra el cambio en `estado/historial_reglas.json`.

## 2. Pasos según lo que cambie

### A. Cambia qué cuenta como atraso (predicciones)
Ejemplos: «el atraso cuenta desde 5 días», «el horizonte es de 3 semanas», «las refinanciadas no cuentan».
1. Editar `config/reglas.json` (o la pantalla de Reglas para umbral y horizonte).
2. Volver a correr el notebook completo: en VS Code, **Run All** sobre `Reto_Millennium_Modelo.ipynb`, o en la terminal
   `jupyter nbconvert --to notebook --execute --inplace Reto_Millennium_Modelo.ipynb`. Tarda menos de 1 minuto.
3. Revisar en las salidas del notebook:
   - la línea «Reglas vigentes: …» muestra la regla nueva;
   - la prueba anti-fuga (sección 5) sigue en OK;
   - el control contra la plantilla de Millennium da OK (necesita `data/plantilla_predicciones.csv`).
4. `salidas/reglas_usadas.json` queda con la regla nueva: es la prueba de con qué regla se generó el CSV.
5. Generar los archivos que lee la app desde el modelo y reiniciar el servidor.
6. Correr `pytest` y actualizar `docs/06-relevo.md`.

### B. Cambia a cuántos contratos se atiende (alertas)
Ejemplo: «cobranzas puede atender 30 %».
1. Cambiar `pct_priorizado` en la pantalla de Reglas o en `config/reglas.json`.
2. La lista se vuelve a cortar sola. No hace falta correr el notebook: el CSV de probabilidades no cambia.

### C. Cambian las acciones
Ejemplos: «ya no se permite WhatsApp», «escalar desde 10 días», «no contactar después de las 6 p. m.», «nueva acción».
- Desactivar una acción: interruptor en la pantalla de Reglas, o `"activa": false` en `config/acciones.json`.
- Cambiar un umbral: `umbrales_acciones` en `config/reglas.json`.
- Cambiar horario o feriados: `contacto` en `config/reglas.json`.
- Acción nueva: agregarla en `config/acciones.json` (con `senal` y `por_que`) y su condición en
  `backend/sugerencias.py` (`candidatas`, `motivo_no_aplica`, `por_que`), con una prueba en `tests/test_sugerencias.py`.
- Correr `pytest`.

### D. Algo no previsto
Leer el anuncio, ubicar la regla en la tabla de la sección 1 y, si no está, agregarla a `config/reglas.json` antes de
tocar código. Así todo sigue en un solo lugar.

## 3. Antes de entregar
- [ ] `config/reglas.json` tiene la regla nueva y `salidas/reglas_usadas.json` coincide.
- [ ] El notebook corrió completo, sin errores, con la prueba anti-fuga y el control de la plantilla en OK.
- [ ] `salidas/prediccion_1nov.csv` tiene 492 filas.
- [ ] `pytest` en verde.
- [ ] El video o las láminas muestran el antes y el después: el archivo editado, la línea «Reglas vigentes» y el cambio
      en la lista de contratos por atender.

## 4. Ensayo del 29 nov
Se simuló «el atraso cuenta desde 5 días»: se cambió `umbral_dias_atraso` de 7 a 5 y se volvió a correr el notebook.
Tardó **35 segundos**. El control contra la plantilla dio OK, `reglas_usadas.json` quedó con 5, la probabilidad media
subió de 0,29 a 0,32 y 7 de los 98 contratos del top 20 % cambiaron. Después se restauró la regla del reto (7 días).
