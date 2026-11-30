"""Recálculo del modelo real en segundo plano (REQ-011, RF-08). Uno a la vez; la pantalla consulta el avance.

Lanza src/recalcular_modelo.py y lee sus líneas: PASO 1 (modelo), PASO 2 (archivos de la app), LISTO o ERROR.
El detalle completo queda en estado/recalculo.log, que no se sube al repositorio.
"""
import os
import subprocess
import sys
import threading
from datetime import datetime

from .config import RAIZ, carpeta_estado

COMANDO = [sys.executable, str(RAIZ / "src" / "recalcular_modelo.py")]
PASOS = {1: "Entrenando el modelo y calculando las probabilidades", 2: "Preparando los datos de la pantalla"}
TOTAL_PASOS = 2
_candado = threading.Lock()
_estado = {"estado": "inactivo", "paso": 0, "total_pasos": TOTAL_PASOS, "mensaje": "", "inicio": None, "fin": None, "gestor": None}


class Ocupado(Exception):
    pass


def _ahora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def estado() -> dict:
    with _candado:
        return dict(_estado)


def iniciar(gestor: dict | None = None) -> dict:
    with _candado:
        if _estado["estado"] == "en_curso":
            raise Ocupado("Ya hay un recálculo en curso. Espera a que termine.")
        _estado.update(estado="en_curso", paso=1, mensaje=PASOS[1], inicio=_ahora(), fin=None,
                       gestor=(gestor or {}).get("nombre"))
    threading.Thread(target=_correr, daemon=True).start()
    return estado()


def _terminar(ok: bool, mensaje: str) -> None:
    with _candado:
        _estado.update(estado="listo" if ok else "error", mensaje=mensaje, fin=_ahora())


def _correr() -> None:
    log = carpeta_estado() / "recalculo.log"
    error, listo = "", False
    try:
        entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        with log.open("w", encoding="utf-8") as registro, subprocess.Popen(
                COMANDO, cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                encoding="utf-8", errors="replace", env=entorno) as proceso:
            for linea in proceso.stdout:
                registro.write(linea)
                texto = linea.strip()
                if texto.startswith("PASO "):
                    n = int(texto.split()[1])
                    with _candado:
                        _estado.update(paso=n, mensaje=PASOS.get(n, ""))
                elif texto.startswith("ERROR"):
                    error = texto[5:].strip()
                elif texto == "LISTO":
                    listo = True
            codigo = proceso.wait()
    except Exception as e:   # no se pudo lanzar el proceso
        _terminar(False, f"No se pudo iniciar el recálculo ({type(e).__name__}).")
        return
    if codigo == 0 and listo:
        _terminar(True, "El modelo se recalculó con la regla vigente. La lista ya usa las probabilidades nuevas.")
    else:
        _terminar(False, error or "El recálculo terminó con un error. El detalle está en estado/recalculo.log.")


def reiniciar() -> None:
    """Solo para las pruebas."""
    with _candado:
        _estado.update(estado="inactivo", paso=0, mensaje="", inicio=None, fin=None, gestor=None)
