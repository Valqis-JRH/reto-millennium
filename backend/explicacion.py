"""Explicación del caso para el asesor (REQ-008, RF-14).

Usa las frases que ya redactó el modelo (explicacion_1 y explicacion_2 de razones_1nov.csv) tal cual: describen
el vehículo y el contrato, nunca a la persona. En los contratos de riesgo bajo sin cuotas vencidas las razones son
débiles y se muestra un aviso en su lugar.
"""
AVISO_BAJO = "Riesgo bajo: no hay señales fuertes de atraso."
SIN_SENALES = "El modelo no encontró señales fuertes de atraso en este contrato."


def mostrar_porque(contrato: dict) -> bool:
    """El aviso va solo en contratos de riesgo bajo y sin cuotas vencidas: ahí las razones son débiles.
    Un contrato de nivel medio o alto, o con una cuota vencida, siempre muestra sus frases (corrección del 30 nov)."""
    return contrato.get("nivel") != "bajo" or bool(contrato.get("ya_en_atraso"))


def frases(razones: list[dict]) -> list[dict]:
    """Las frases del modelo, en su orden, sin cambiar el texto."""
    return [{"texto": r["texto"], "fuente": r.get("fuente") or "Pagos"}
            for r in sorted(razones, key=lambda r: r.get("orden") or 0) if r.get("texto")]


def aviso(contrato: dict) -> str:
    return AVISO_BAJO


def _con_punto(texto: str) -> str:
    texto = texto.strip()
    return texto if texto.endswith((".", "!", "?")) else f"{texto}."


def explicar(contrato: dict, razones: list[dict]) -> str:
    """Texto que reciben la pantalla y el agente: las frases del modelo unidas, o el aviso en riesgo bajo sin atraso."""
    if not mostrar_porque(contrato):
        return aviso(contrato)
    fs = frases(razones)
    return " ".join(_con_punto(f["texto"]) for f in fs) if fs else SIN_SENALES
