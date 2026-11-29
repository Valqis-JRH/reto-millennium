"""Asistente de cobranzas (agente con herramientas).

Hace dos cosas para el gestor:
  1. Explica el caso en pocas frases, uniendo las señales del modelo en una sola historia.
  2. Redacta el mensaje para el titular (o la nota interna) de la acción elegida, cumpliendo las reglas de contacto.

No calcula el riesgo ni elige la acción: eso lo hacen el modelo y las reglas, y la persona aprueba.
Es un agente porque decide qué consultar (pagos, uso del vehículo, reglas) antes de escribir, con un máximo de pasos.
Si no hay clave, la API falla o la respuesta no pasa los controles, se usa un texto de respaldo.
"""
import json
import re
from datetime import datetime

from .config import carpeta_estado, variable

MAX_PASOS = 4
MODELO_POR_DEFECTO = "claude-haiku-5-5"
CACHE = "explicaciones.json"
NO_CONTACTA = {"seguimiento_normal", "escalar_supervisor", "revisar_equipo_gps"}
PROHIBIDAS = ["juicio", "judicial", "demanda", "embargo", "denuncia", "abogado", "policía", "infocorp", "central de riesgo",
              "último aviso", "ultimo aviso", "consecuencias legales", "recuperación del vehículo", "inmoviliz", "familia",
              "vecino", "irresponsable", "moroso", "deudor"]

SISTEMA = """Eres el asistente del equipo de cobranzas de Millennium, empresa peruana de leasing de vehículos de trabajo.
Tu trabajo, para un contrato y una acción ya elegida por el gestor:
1. "explicacion": 2 o 3 frases que unan las señales en una sola historia clara: qué pasa con el contrato y el vehículo, y por qué eso anticipa riesgo en las próximas cuotas.
2. "mensaje": el texto listo para revisar de la acción elegida.
   - Si la acción contacta al titular (WhatsApp o teléfono): mensaje para el titular, o guion breve de llamada si el canal es teléfono.
   - Si no contacta al titular: nota interna breve para el supervisor o el área técnica.

Antes de escribir, consulta con las herramientas lo que necesites. No consultes lo que no aporte.

Reglas que no se pueden romper:
- Usa solo datos de las herramientas. No inventes montos, fechas, nombres ni causas.
- Describe el vehículo y el contrato, nunca la conducta de la persona ("el vehículo trabajó menos", no "dejó de trabajar").
- El mensaje es solo para el titular. Nada de amenazas, avisos que parezcan judiciales, menciones a centrales de riesgo, familiares ni terceros.
- Tono cordial, respetuoso y breve, en español de Perú, tratando de usted. Sin emojis.
- No prometas refinanciamientos ni planes de pago: se ofrecen como posibilidad a conversar. El refinanciamiento lo aprueba Millennium.
- Medidas sobre el vehículo (inmovilización, custodia, recuperación) las decide Millennium: nunca las menciones al titular.
- No uses el signo "·" ni listas en el mensaje.

Responde al final solo con JSON: {"explicacion": "...", "mensaje": "..."}"""

HERRAMIENTAS = [
    {"name": "ver_contrato", "description": "Resumen del contrato: riesgo, cuota vencida si la hay, próximas cuotas y señales del modelo.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "ver_historial_pagos", "description": "Días de atraso de las últimas cuotas del contrato.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "ver_uso_vehiculo", "description": "Horas de manejo por semana y semanas sin señal GPS. Sin señal no significa que el vehículo estuvo parado.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "ver_reglas_contacto", "description": "Horario permitido, primer momento de contacto y prohibiciones de Millennium.",
     "input_schema": {"type": "object", "properties": {}}},
]
NOMBRES_HERRAMIENTA = {"ver_contrato": "Resumen del contrato", "ver_historial_pagos": "Historial de pagos",
                       "ver_uso_vehiculo": "Uso del vehículo", "ver_reglas_contacto": "Reglas de contacto"}


def _datos_herramientas(detalle: dict) -> dict:
    c = detalle["contrato"]
    return {
        "ver_contrato": {
            "codigo": c["codigo_cliente"], "probabilidad_atraso": round(c["probabilidad"], 2), "nivel": c["nivel"],
            "cuota_vencida": c.get("cuota_vencida"), "cuotas_por_vencer": c.get("cuotas_por_vencer"),
            "senales": [{"texto": r["texto"], "efecto": r["sentido"]} for r in detalle["razones"]],
        },
        "ver_historial_pagos": [{"cuota": q["n_cuota"], "vence": q["fecha_esperada"], "estado": q["estado"], "dias_atraso": q["dias_atraso"]}
                                for q in detalle["historial_atraso"] if q["estado"] != "por_vencer"][-9:],
        "ver_uso_vehiculo": [{"semana": s["semana_inicio"], "horas_manejo": s["horas_movimiento"], "sin_senal": s["sin_senal"]}
                             for s in detalle["uso_vehiculo"]],
        "ver_reglas_contacto": {"primer_contacto_permitido": detalle["contacto"]["desde"],
                                "horario": f'lunes a viernes de {detalle["contacto"].get("hora_inicio")} a {detalle["contacto"].get("hora_fin")}, sin feriados',
                                "prohibido": detalle["contacto"].get("prohibido", [])},
    }


def respaldo(detalle: dict, accion: dict, explicacion_base: str) -> dict:
    """Textos de plantilla: no agregan datos y siempre cumplen las reglas."""
    c = detalle["contrato"]
    proxima = c.get("proxima_cuota") or {}
    vence = f' que vence el {proxima["fecha_esperada"][8:10].lstrip("0")}/{proxima["fecha_esperada"][5:7]}' if proxima else ""
    vencida = c.get("cuota_vencida")
    if accion["id"] in NO_CONTACTA:
        mensaje = (f'Contrato {c["codigo_cliente"]} con riesgo {c["nivel"]} ({round(c["probabilidad"] * 100)} %). '
                   f'{explicacion_base} Acción propuesta: {accion["nombre"]}.')
    elif vencida and accion.get("canal") == "Teléfono":
        mensaje = (f'Buenos días, le llamamos de Millennium por la cuota {vencida["n_cuota"]} de su contrato, que figura pendiente. '
                   f'¿Hay algo con el vehículo o con el pago en lo que podamos ayudarle? Si le parece, revisamos juntos una forma de ponerse al día.')
    elif vencida:
        mensaje = (f'Buenos días, le saludamos de Millennium. Le escribimos por la cuota {vencida["n_cuota"]} de su contrato, '
                   f'que figura pendiente. ¿Podemos ayudarle a regularizarla? Quedamos atentos a su respuesta.')
    elif accion.get("canal") == "Teléfono":
        mensaje = (f'Buenos días, le llamamos de Millennium por su próxima cuota{vence}. '
                   f'¿Todo bien con el vehículo? Si tiene alguna dificultad con el pago, conversemos cómo ayudarle.')
    else:
        mensaje = (f'Buenos días, le saludamos de Millennium. Le recordamos su próxima cuota{vence}. '
                   f'Si tiene alguna dificultad con el vehículo o con el pago, cuéntenos y vemos cómo ayudarle.')
    return {"explicacion": explicacion_base, "mensaje": mensaje, "herramientas": [], "origen": "respaldo"}


def validar(texto: dict) -> dict | None:
    """Controles sobre lo que devuelve el modelo. Si algo falla, se usa el respaldo."""
    if not isinstance(texto, dict):
        return None
    exp, msj = str(texto.get("explicacion", "")).strip(), str(texto.get("mensaje", "")).strip()
    if not exp or not msj or len(exp) > 700 or len(msj) > 900:
        return None
    unido = f"{exp} {msj}".lower()
    if any(p in unido for p in PROHIBIDAS):
        return None
    return {"explicacion": exp.replace("·", ","), "mensaje": msj.replace("·", ",")}


def _json_final(texto: str):
    m = re.search(r"\{.*\}", texto, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def _cliente():
    import anthropic   # se importa solo si hay clave
    return anthropic.Anthropic(api_key=variable("ANTHROPIC_API_KEY"), timeout=25, max_retries=1)


def _consultar(cliente, detalle: dict, accion: dict) -> dict | None:
    datos = _datos_herramientas(detalle)
    pedido = (f'Contrato {detalle["contrato"]["codigo_cliente"]}. Acción elegida: {accion["nombre"]} '
              f'(canal: {accion.get("canal")}, contacta al titular: {"sí" if accion.get("contacta_cliente") else "no"}). '
              f'Por qué se eligió: {accion.get("por_que", "")}')
    mensajes = [{"role": "user", "content": pedido}]
    usadas = []
    for _ in range(MAX_PASOS):
        r = cliente.messages.create(model=variable("ANTHROPIC_MODEL", MODELO_POR_DEFECTO), max_tokens=700,
                                    system=SISTEMA, tools=HERRAMIENTAS, messages=mensajes)
        llamadas = [b for b in r.content if getattr(b, "type", "") == "tool_use"]
        if not llamadas:
            texto = "".join(getattr(b, "text", "") for b in r.content)
            final = validar(_json_final(texto))
            return {**final, "herramientas": usadas, "origen": "agente"} if final else None
        mensajes.append({"role": "assistant", "content": r.content})
        resultados = []
        for b in llamadas:
            usadas.append(NOMBRES_HERRAMIENTA.get(b.name, b.name))
            resultados.append({"type": "tool_result", "tool_use_id": b.id,
                               "content": json.dumps(datos.get(b.name, {"error": "herramienta desconocida"}), ensure_ascii=False)})
        mensajes.append({"role": "user", "content": resultados})
    return None


def _leer_cache() -> dict:
    ruta = carpeta_estado() / CACHE
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def _guardar_cache(clave: str, valor: dict) -> None:
    datos = _leer_cache()
    datos[clave] = valor
    (carpeta_estado() / CACHE).write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def asistir(detalle: dict, accion: dict, explicacion_base: str, cliente=None) -> dict:
    """Explicación y mensaje para un contrato y una acción. Cada combinación se consulta una sola vez."""
    clave = f'{detalle["contrato"]["codigo_cliente"]}|{accion["id"]}|{detalle["contrato"]["probabilidad"]}'
    if clave in (cache := _leer_cache()):
        return cache[clave]
    apagado = variable("ASISTENTE_APAGADO") == "1" or not variable("ANTHROPIC_API_KEY")
    resultado = None
    if not apagado or cliente is not None:
        try:
            resultado = _consultar(cliente or _cliente(), detalle, accion)
        except Exception:      # sin conexión, sin saldo o error de la API: la pantalla sigue funcionando
            resultado = None
    if resultado is None:
        return respaldo(detalle, accion, explicacion_base)
    resultado["fecha"] = datetime.now().isoformat(timespec="seconds")
    _guardar_cache(clave, resultado)
    return resultado
