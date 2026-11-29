"""Cambio de regla de negocio sin tocar el código (RF-08, RF-09, RN-07).

Cambiar el % priorizado solo vuelve a cortar la lista: es inmediato.
Cambiar el umbral de atraso o el horizonte redefine qué contrato cuenta como atrasado, así que hay que recalcular:
con datos de demostración se regeneran al instante; con el modelo real hay que volver a ejecutar el notebook.
"""
import json
import subprocess
import sys
from datetime import datetime

from .config import RAIZ, carpeta_datos, carpeta_estado, escribir_json, leer_json

CAMPOS = ("umbral_dias_atraso", "horizonte_dias", "pct_priorizado")
HISTORIAL = "historial_reglas.json"


def validar(nuevas: dict, reglas: dict) -> dict:
    limpias = {}
    for campo in CAMPOS:
        if campo not in nuevas:
            continue
        minimo, maximo, paso = reglas["limites"][campo]
        valor = nuevas[campo]
        if not isinstance(valor, (int, float)) or not minimo - 1e-9 <= valor <= maximo + 1e-9:
            raise ValueError(f"{campo} debe estar entre {minimo} y {maximo}")
        if round((valor - minimo) / paso, 6) % 1:
            raise ValueError(f"{campo} debe avanzar de {paso} en {paso}")
        limpias[campo] = round(valor, 2) if campo == "pct_priorizado" else int(valor)
    return limpias


def registrar(antes: dict, despues: dict) -> None:
    ruta = carpeta_estado() / HISTORIAL
    historial = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    historial.append({"fecha": datetime.now().isoformat(timespec="seconds"),
                      "antes": {c: antes[c] for c in CAMPOS}, "despues": {c: despues[c] for c in CAMPOS}})
    ruta.write_text(json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8")


def guardar(nuevas: dict) -> dict:
    reglas = leer_json("reglas.json")
    cambios = validar(nuevas, reglas)
    antes = dict(reglas)
    reglas.update(cambios)
    if any(reglas[c] != antes[c] for c in CAMPOS):
        escribir_json("reglas.json", reglas)
        registrar(antes, reglas)
    requiere = any(reglas[c] != antes[c] for c in ("umbral_dias_atraso", "horizonte_dias"))
    return {"reglas": reglas, "requiere_recalculo": requiere}


def recalcular() -> dict:
    """Recalcula con la regla vigente. Devuelve qué se hizo, para mostrarlo tal cual al gestor."""
    sintetico = carpeta_datos().name == "data_sintetica"
    if not sintetico:
        return {"estado": "requiere_modelo",
                "mensaje": "La regla quedó guardada. Las probabilidades se recalculan al volver a ejecutar el modelo con esta regla."}
    proceso = subprocess.run([sys.executable, str(RAIZ / "src" / "generar_datos_sinteticos.py")],
                             capture_output=True, text=True, timeout=120, cwd=RAIZ)
    if proceso.returncode != 0:
        raise RuntimeError("No se pudieron regenerar los datos de demostración")
    return {"estado": "recalculado", "fecha": datetime.now().isoformat(timespec="seconds"),
            "mensaje": "Se regeneraron los datos de demostración con la regla vigente."}


def cambiar_acciones(cambios: list[dict]) -> list[dict]:
    catalogo = leer_json("acciones.json")
    por_id = {a["id"]: a for a in catalogo}
    for c in cambios:
        if c.get("id") not in por_id or not isinstance(c.get("activa"), bool):
            raise ValueError("Cada cambio necesita un id del catálogo y activa en true o false")
        por_id[c["id"]]["activa"] = c["activa"]
    if not any(a["activa"] for a in catalogo):
        raise ValueError("Debe quedar al menos una acción activa")
    escribir_json("acciones.json", catalogo)
    return catalogo
