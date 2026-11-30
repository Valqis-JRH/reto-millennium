"""Asistente de cobranzas (agente con herramientas).

Hace dos cosas para el gestor:
  1. Explica el caso en pocas frases, uniendo las señales del modelo en una sola historia.
  2. Redacta el mensaje para el titular (o la nota interna) de la acción elegida, cumpliendo las reglas de contacto.

No calcula el riesgo ni elige la acción: eso lo hacen el modelo y las reglas, y la persona aprueba.
Es un agente porque decide qué consultar (pagos, uso del vehículo, reglas) antes de escribir, con un máximo de pasos.
Si no hay clave, la API falla o la respuesta no pasa los controles, se usa un texto de respaldo.
"""
import hashlib
import json
import re
from datetime import datetime

from . import archivos
from .config import carpeta_estado, leer_json, variable

import sys

MAX_PASOS = 6          # consultas a herramientas; en el último paso se le pide responder sí o sí
ULTIMO_ERROR = {"error": None, "fecha": None}
MODELO_POR_DEFECTO = "claude-haiku-5-5"
CACHE = "explicaciones.json"
NO_CONTACTA = {"seguimiento_normal", "escalar_supervisor", "revisar_equipo_gps"}
PROHIBIDAS = ["juicio", "judicial", "demanda", "embargo", "denuncia", "abogado", "policía", "infocorp", "central de riesgo",
              "último aviso", "ultimo aviso", "consecuencias legales", "recuperación del vehículo", "inmoviliz", "familia",
              "vecino", "irresponsable", "moroso", "deudor"]

VERSION_INSTRUCCIONES = "v3"   # cambia la clave de la caché cuando se ajustan las instrucciones

SISTEMA = """Eres un compañero del equipo de cobranzas de Millennium (leasing de vehículos de trabajo en Perú).
Escribes para un gestor que revisa muchos contratos al día: si el texto es largo o técnico, no lo lee.

Para un contrato y la acción que ya eligió el gestor, entrega:
1. "explicacion": máximo 2 frases cortas (unas 35 palabras en total), en palabras de cobranzas, que digan qué está pasando
   con los pagos y con el vehículo, y por qué eso pone en riesgo las próximas cuotas.
2. "mensaje": el texto de la acción, listo para revisar.
   - WhatsApp: mensaje breve al titular (máximo 3 frases).
   - Teléfono: guion breve de llamada (saludo, motivo, una pregunta abierta, ofrecimiento de ayuda).
   - Si la acción no contacta al titular: nota interna de 1 o 2 frases para el supervisor o el área técnica.

Cómo escribir la explicación:
- Nada de cifras técnicas: no menciones probabilidades, decimales, porcentajes de riesgo, "nivel medio" ni el código del contrato.
- No menciones horarios ni reglas de contacto: la pantalla ya los muestra.
- Redondea: "unos 7 días de atraso", "trabaja casi la mitad de lo normal".
- Di "lo normal", no "su promedio" ni "lo habitual".
- Ejemplo del tono: "Venía pagando con algunos días de atraso y en las últimas dos semanas el vehículo trabajó casi la mitad de lo normal. Con menos trabajo, es probable que le cueste pagar las cuotas 49 y 50."

Antes de escribir, consulta con las herramientas lo que necesites; puedes pedir varias a la vez. No consultes lo que no aporte.

Reglas que no se pueden romper:
- Usa solo datos de las herramientas. No inventes montos, fechas, nombres ni causas.
- Describe el vehículo y el contrato, nunca la conducta de la persona ("el vehículo trabajó menos", no "dejó de trabajar").
- El mensaje es solo para el titular. Nada de amenazas, avisos que parezcan judiciales, menciones a centrales de riesgo, familiares ni terceros.
- Tono cordial y respetuoso, en español de Perú, tratando de usted. Sin emojis.
- No prometas refinanciamientos ni planes de pago: se ofrecen como posibilidad a conversar. El refinanciamiento lo aprueba Millennium.
- Medidas sobre el vehículo (inmovilización, custodia, recuperación) las decide Millennium: nunca las menciones al titular.
- No uses el signo "·" ni listas.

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
            "riesgo": c["nivel"],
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


def revisar(texto) -> tuple[dict | None, str]:
    """Controles sobre lo que devuelve el modelo. Devuelve el texto limpio o el motivo por el que no pasó."""
    if not isinstance(texto, dict):
        return None, "la respuesta no vino en el formato JSON pedido"
    exp, msj = str(texto.get("explicacion", "")).strip(), str(texto.get("mensaje", "")).strip()
    if not exp or not msj:
        return None, "faltó la explicación o el mensaje"
    if len(exp) > 320 or len(msj) > 900:
        return None, f"texto demasiado largo (explicación {len(exp)}, mensaje {len(msj)} caracteres)"
    tecnico = [x for x in ("probabilidad", "nivel medio", "nivel alto", "nivel bajo", "07:00", "20:00") if x in exp.lower()]
    if re.search(r"\bCLI\d{5}\b", exp, re.I):
        tecnico.append("código del contrato")
    if tecnico or re.search(r"\b0[.,]\d", exp):
        return None, f"la explicación usa términos técnicos: {', '.join(tecnico) or 'decimales'}"
    unido = f"{exp} {msj}".lower()
    encontradas = [p for p in PROHIBIDAS if p in unido]
    if encontradas:
        return None, f"usó términos no permitidos: {', '.join(encontradas)}"
    return {"explicacion": exp.replace("·", ","), "mensaje": msj.replace("·", ",")}, ""


def validar(texto) -> dict | None:
    return revisar(texto)[0]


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
    corregido = False
    paso = -1
    while (paso := paso + 1) < MAX_PASOS + (1 if corregido else 0):   # la corrección suma un paso extra
        extra = {"tool_choice": {"type": "none"}} if paso >= MAX_PASOS - 1 or corregido else {}   # responder ya
        r = cliente.messages.create(model=variable("ANTHROPIC_MODEL", MODELO_POR_DEFECTO), max_tokens=1200,
                                    system=SISTEMA, tools=HERRAMIENTAS, messages=mensajes, **extra)
        llamadas = [b for b in r.content if getattr(b, "type", "") == "tool_use"]
        if not llamadas:
            texto = "".join(getattr(b, "text", "") for b in r.content)
            final, motivo = revisar(_json_final(texto))
            if final:
                return {**final, "herramientas": usadas, "origen": "agente"}
            if corregido:
                _anotar(f"No pasó los controles tras corregir: {motivo}")
                return None
            # Una sola oportunidad de corregir: se le dice qué falló
            corregido = True
            mensajes.append({"role": "assistant", "content": r.content})
            mensajes.append({"role": "user", "content": f"Tu respuesta no se puede mostrar porque {motivo}. "
                             "Corrígela siguiendo las reglas y responde solo con el JSON."})
            continue
        mensajes.append({"role": "assistant", "content": r.content})
        resultados = []
        for b in llamadas:
            usadas.append(NOMBRES_HERRAMIENTA.get(b.name, b.name))
            resultados.append({"type": "tool_result", "tool_use_id": b.id,
                               "content": json.dumps(datos.get(b.name, {"error": "herramienta desconocida"}), ensure_ascii=False)})
        mensajes.append({"role": "user", "content": resultados})
    _anotar(f"No terminó en {MAX_PASOS} pasos")
    return None


def _leer_cache() -> dict:
    return archivos.leer_json(carpeta_estado() / CACHE, {})


def _guardar_cache(clave: str, valor: dict) -> None:
    with archivos.BLOQUEO:
        datos = _leer_cache()
        datos[clave] = valor
        archivos.escribir_json(carpeta_estado() / CACHE, datos)


def _anotar(error: str) -> None:
    """Guarda el último error (sin la clave) para la página de diagnóstico y lo muestra en la consola del servidor."""
    ULTIMO_ERROR.update(error=error, fecha=datetime.now().isoformat(timespec="seconds"))
    print(f"[asistente] {error}", file=sys.stderr)


def _libreria_disponible() -> bool:
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False


def modo_efectivo() -> tuple[str, str | None]:
    """«agente» solo si hay clave, librería y no está apagado; si no, «respaldo» con el motivo."""
    if variable("ASISTENTE_APAGADO") == "1":
        return "respaldo", "apagado"
    if not variable("ANTHROPIC_API_KEY"):
        return "respaldo", "sin_clave"
    if not _libreria_disponible():
        return "respaldo", "sin_libreria"
    return "agente", None


def estado() -> dict:
    """Diagnóstico sin datos sensibles: modo efectivo, si hay clave, qué modelo y el último error."""
    clave = variable("ANTHROPIC_API_KEY")
    modo, motivo = modo_efectivo()
    return {"modo": modo, "motivo_respaldo": motivo,
            "clave_configurada": bool(clave), "clave_formato_correcto": clave.startswith("sk-ant-"),
            "libreria_anthropic": _libreria_disponible(), "modelo": variable("ANTHROPIC_MODEL", MODELO_POR_DEFECTO),
            "apagado": variable("ASISTENTE_APAGADO") == "1", "ultimo_error": ULTIMO_ERROR}


def huella_reglas(accion: dict) -> str:
    """Resumen corto de lo que cambia lo que dice un mensaje: reglas de contacto, umbrales, y los datos de la acción.
    El porcentaje priorizado no cuenta: no cambia el texto."""
    reglas = leer_json("reglas.json")
    claves = ("contacto", "umbrales_acciones", "reglas_de_toda_accion", "umbral_dias_atraso", "horizonte_dias")
    base = {k: reglas.get(k) for k in claves}
    base["accion"] = {k: accion.get(k) for k in ("id", "nombre", "canal", "contacta_cliente")}
    return hashlib.sha1(json.dumps(base, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:10]


def asistir(detalle: dict, accion: dict, explicacion_base: str, cliente=None) -> dict:
    """Explicación y mensaje para un contrato y una acción. Cada combinación se consulta una sola vez."""
    clave = f'{VERSION_INSTRUCCIONES}|{detalle["contrato"]["codigo_cliente"]}|{accion["id"]}|{detalle["contrato"]["probabilidad"]}|{huella_reglas(accion)}'
    if clave in (cache := _leer_cache()):
        return cache[clave]
    apagado = variable("ASISTENTE_APAGADO") == "1" or not variable("ANTHROPIC_API_KEY")
    resultado = None
    if not apagado or cliente is not None:
        try:
            resultado = _consultar(cliente or _cliente(), detalle, accion)
        except Exception as e:      # sin conexión, sin saldo o error de la API: la pantalla sigue funcionando
            _anotar(f"{type(e).__name__}: {str(e)[:300]}")
            resultado = None
    if resultado is None:
        return respaldo(detalle, accion, explicacion_base)
    resultado["fecha"] = datetime.now().isoformat(timespec="seconds")
    _guardar_cache(clave, resultado)
    return resultado
