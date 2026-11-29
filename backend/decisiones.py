"""Registro de lo que decide el gestor sobre cada contrato (RF-07). Toda acción queda pendiente hasta su aprobación."""
import json
from datetime import datetime

from .config import carpeta_estado

ARCHIVO = "decisiones.json"


def leer() -> dict:
    ruta = carpeta_estado() / ARCHIVO
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def guardar(codigo: str, decision: str, accion_id: str | None, sugerida: str | None, nota: str, mensaje: str = "") -> dict:
    datos = leer()
    registro = {"decision": decision, "accion_id": accion_id, "sugerida": sugerida, "nota": nota.strip(), "mensaje": mensaje.strip(),
                "fecha": datetime.now().isoformat(timespec="seconds")}
    datos[codigo] = registro
    (carpeta_estado() / ARCHIVO).write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    return registro


def estado(registro: dict | None, sugerida_id: str | None) -> str:
    """pendiente (Por aprobar), aprobada, cambiada o sin_accion."""
    if registro:
        if registro["decision"] == "descartada":
            return "sin_accion"
        return "aprobada" if registro.get("accion_id") == registro.get("sugerida") else "cambiada"
    return "sin_accion" if sugerida_id in (None, "seguimiento_normal") else "pendiente"
