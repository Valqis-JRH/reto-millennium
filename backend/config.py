"""Rutas y configuración de la aplicación. Los parámetros de negocio viven en config/, no en el código."""
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"
ESTADO = RAIZ / "estado"
FRONTEND_DIST = RAIZ / "frontend" / "dist"
ARCHIVO_CLAVE = "contratos_1nov.csv"


def carpeta_datos() -> Path:
    """Usa salidas/ si tiene los archivos del modelo real; si no, data_sintetica/.
    La variable DATOS_DIR fuerza una carpeta (se usa en las pruebas)."""
    forzada = os.environ.get("DATOS_DIR")
    if forzada:
        return Path(forzada)
    reales = RAIZ / "salidas"
    return reales if (reales / ARCHIVO_CLAVE).exists() else RAIZ / "data_sintetica"


def carpeta_estado() -> Path:
    """Decisiones de los gestores (acciones aprobadas o descartadas). ESTADO_DIR la cambia en las pruebas."""
    carpeta = Path(os.environ.get("ESTADO_DIR") or ESTADO)
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def leer_json(nombre: str):
    return json.loads((CONFIG / nombre).read_text(encoding="utf-8"))


def escribir_json(nombre: str, datos) -> None:
    (CONFIG / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
