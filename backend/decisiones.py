"""Registro de lo que decide el gestor sobre cada contrato (RF-07). Toda acción queda pendiente hasta su aprobación."""
from datetime import datetime

from . import archivos
from .config import carpeta_estado

ARCHIVO = "decisiones.json"             # la decisión vigente de cada contrato
HISTORIAL = "decisiones_historial.jsonl"  # todas las decisiones, una tras otra; nunca se borra ni se modifica


def leer() -> dict:
    return archivos.leer_json(carpeta_estado() / ARCHIVO, {})


def guardar(codigo: str, decision: str, accion_id: str | None, sugerida: str | None, nota: str, mensaje: str = "",
            gestor: dict | None = None) -> dict:
    """Guarda la decisión vigente y la anota, con quién la tomó, en el historial."""
    registro = {"decision": decision, "accion_id": accion_id, "sugerida": sugerida, "nota": nota.strip(), "mensaje": mensaje.strip(),
                "fecha": datetime.now().isoformat(timespec="seconds"),
                "gestor": (gestor or {}).get("usuario"), "gestor_nombre": (gestor or {}).get("nombre")}
    with archivos.BLOQUEO:
        datos = leer()
        datos[codigo] = registro
        archivos.escribir_json(carpeta_estado() / ARCHIVO, datos)
        archivos.agregar_linea(carpeta_estado() / HISTORIAL, {"codigo_cliente": codigo, **registro})
    return registro


def estado(registro: dict | None, sugerida_id: str | None) -> str:
    """pendiente (Por aprobar), aprobada, cambiada o sin_accion."""
    if registro:
        if registro["decision"] == "descartada":
            return "sin_accion"
        return "aprobada" if registro.get("accion_id") == registro.get("sugerida") else "cambiada"
    return "sin_accion" if sugerida_id in (None, "seguimiento_normal") else "pendiente"
