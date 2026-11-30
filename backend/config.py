"""Rutas y configuración de la aplicación. Los parámetros de negocio viven en config/, no en el código."""
import json
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "config"
ESTADO = RAIZ / "estado"
FRONTEND_DIST = RAIZ / "frontend" / "dist"
ARCHIVO_CLAVE = "contratos_1nov.csv"


def variable(nombre: str, defecto: str = "") -> str:
    """Lee una variable del entorno o del archivo .env del proyecto. Nunca se imprime ni se registra."""
    if os.environ.get(nombre):
        return os.environ[nombre]
    ruta = RAIZ / ".env"
    if ruta.exists():
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            clave, _, valor = linea.partition("=")
            if clave.strip() == nombre and valor.strip():
                return valor.strip().strip('"').strip("'")
    return defecto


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


def carpeta_config() -> Path:
    """config/ del proyecto. CONFIG_DIR la cambia en las pruebas para no tocar la configuración real."""
    return Path(os.environ.get("CONFIG_DIR") or CONFIG)


def leer_json(nombre: str):
    return json.loads((carpeta_config() / nombre).read_text(encoding="utf-8"))


def escribir_json(nombre: str, datos) -> None:
    from .archivos import escribir_json as guardar_seguro
    guardar_seguro(carpeta_config() / nombre, datos, salto_final=True)
