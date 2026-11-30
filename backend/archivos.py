"""Lectura y escritura segura de los archivos de estado (decisiones, historial, caché, reglas).

- Un candado evita que dos peticiones simultáneas se pisen (lee, modifica y guarda como una sola operación).
- La escritura es atómica: se guarda en un archivo temporal y luego se reemplaza, así un corte a mitad de camino
  nunca deja un archivo roto.
- El candado protege un solo proceso del servidor (el uso normal de esta aplicación).
"""
import json
import os
import tempfile
import threading
from pathlib import Path

BLOQUEO = threading.RLock()


def leer_json(ruta, defecto=None):
    ruta = Path(ruta)
    with BLOQUEO:
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def escribir_json(ruta, datos, sangria: int = 2, salto_final: bool = False) -> None:
    ruta = Path(ruta)
    texto = json.dumps(datos, ensure_ascii=False, indent=sangria) + ("\n" if salto_final else "")
    with BLOQUEO:
        fd, temporal = tempfile.mkstemp(dir=ruta.parent, prefix=ruta.name + ".", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(texto)
            os.replace(temporal, ruta)
        except BaseException:
            Path(temporal).unlink(missing_ok=True)
            raise


def agregar_linea(ruta, registro: dict) -> None:
    """Agrega un registro al final de un archivo .jsonl. Nunca borra ni modifica lo anterior."""
    with BLOQUEO, open(ruta, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
