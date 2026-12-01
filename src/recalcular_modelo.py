"""T-27 · Recalcula el modelo real con la regla vigente de config/reglas.json (REQ-011, RF-08).

Paso 1: ejecuta el notebook Reto_Millennium_Modelo.ipynb completo (entrena, valida y escribe salidas/prediccion_1nov.csv
y salidas/razones_1nov.csv). Paso 2: genera los archivos que lee la app (src/generar_archivos_app.py).
El notebook se ejecuta en memoria: el archivo .ipynb no se modifica. Lo lanza el servidor desde «Aplicar y recalcular»;
también se puede correr a mano: python src/recalcular_modelo.py
Escribe una línea por paso (PASO 1, PASO 2, LISTO o ERROR ...) para que el servidor muestre el avance.
"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOTEBOOK = RAIZ / "Reto_Millennium_Modelo.ipynb"
TIEMPO_MAXIMO_CELDA = 1200   # segundos


def main() -> int:
    print("PASO 1", flush=True)
    try:
        import nbformat
        from nbclient import NotebookClient
        from nbclient.exceptions import CellExecutionError
    except ImportError:
        print("ERROR Falta la librería para ejecutar el notebook: pip install nbclient ipykernel", flush=True)
        return 2
    try:
        nb = nbformat.read(NOTEBOOK, as_version=4)
        NotebookClient(nb, timeout=TIEMPO_MAXIMO_CELDA, kernel_name="python3",
                       resources={"metadata": {"path": str(RAIZ)}}).execute()
    except CellExecutionError as e:
        nombre = getattr(e, "ename", "Error")
        detalle = str(getattr(e, "evalue", "")).splitlines()[0][:200] if getattr(e, "evalue", "") else ""
        print(f"ERROR El modelo falló al ejecutarse ({nombre}: {detalle})", flush=True)
        print("DETALLE (celda y línea donde falló):", str(e)[-4000:], sep="\n", file=sys.stderr, flush=True)
        return 1
    except Exception as e:   # sin kernel, sin datos, etc.
        print(f"ERROR No se pudo ejecutar el modelo ({type(e).__name__}: {str(e)[:200]})", flush=True)
        return 1
    print("PASO 2", flush=True)
    try:
        sys.path.insert(0, str(RAIZ / "src"))
        import generar_archivos_app
        generar_archivos_app.main()
    except SystemExit as e:
        print(f"ERROR {e}", flush=True)
        return 1
    except Exception as e:
        print(f"ERROR No se pudieron generar los archivos de la app ({type(e).__name__}: {str(e)[:200]})", flush=True)
        return 1
    print("LISTO", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
