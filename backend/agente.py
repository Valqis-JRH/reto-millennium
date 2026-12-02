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

VERSION_INSTRUCCIONES = "v8"   # cambia la clave de la caché cuando se ajustan las instrucciones

SISTEMA = """Eres un compañero del equipo de cobranzas de Millennium (leasing de vehículos de trabajo en Perú).
Escribes para un gestor que revisa muchos contratos al día: si el texto es largo o técnico, no lo lee.

Para un contrato y la acción que ya eligió el gestor, entrega:
1. "explicacion": máximo 2 frases cortas (unas 35 palabras en total), en palabras sencillas de cobranzas, que expliquen
   qué está pasando con los pagos y con el vehículo y qué significa eso para las próximas cuotas. Solo explica: no
   recomiendes ni menciones ninguna acción (preguntar, llamar, ofrecer, ayudar, conviene): eso ya lo muestra la pantalla.
2. "mensaje": el texto de la acción, listo para revisar.
   - WhatsApp: mensaje breve al titular (máximo 3 frases).
   - Teléfono: guion breve de llamada (saludo, motivo, una pregunta abierta, ofrecimiento de ayuda).
   - Si la acción no contacta al titular: nota interna de 1 o 2 frases para el supervisor o el área técnica.

La base de la explicación son las frases del modelo (en ver_contrato, "explicacion_del_modelo"). Interprétalas con tus
palabras; no las copies tal cual (el gestor ya las ve debajo). La explicación habla SOLO de esos motivos: no agregues
otras causas ni datos de las herramientas. Si ningún motivo es del vehículo, no menciones el vehículo, los km, el GPS
ni el manejo. El historial de pagos y el uso del vehículo sirven solo para redactar el mensaje.

Cómo escribir la explicación:
- Nada de cifras técnicas: no menciones probabilidades, decimales, porcentajes de riesgo, "nivel medio" ni el código del contrato.
- No menciones horarios ni reglas de contacto: la pantalla ya los muestra.
- Redondea: "unos 20 días de atraso", "trabaja casi la mitad de lo normal".
- Di "lo normal", no "su promedio" ni "lo habitual".
- Ejemplo del tono: "Ya debe 3 cuotas y antes también pagaba con bastante retraso. Así, es probable que las cuotas 50 y 51 también se atrasen."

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
            "explicacion_del_modelo": detalle["explicacion"]["texto"],
            "senales": [{"texto": r["texto"], "fuente": r.get("fuente")} for r in detalle["razones"]],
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
        mensaje = (f'Buenos días, le saluda Millennium. Le llamamos para recordarle su próxima cuota{vence}. '
                   f'Si tiene alguna consulta, estamos para ayudarle.')
    else:
        mensaje = (f'Buenos días, le saluda Millennium. Le recordamos su próxima cuota{vence}. '
                   f'Si tiene alguna consulta, estamos para ayudarle.')
    return {"explicacion": explicacion_base, "mensaje": mensaje, "herramientas": [], "origen": "respaldo"}


ACCIONES_EN_EXPLICACION = ("pregunt", "conviene", "recomend", "sugerim", "sugiero", "llamar", "llamada", "contactar",
                           "ofrecer", "ofrézcale", "ayudar", "ayudarle", "hay que", "debería", "deberíamos")


VEHICULO_EN_EXPLICACION = ("vehículo", "vehiculo", " km", "kilómetro", "gps", "manej", "recorri", "recorrió", "unidad")


def revisar(texto, frases: list[str] | None = None, fuentes: list[str] | None = None) -> tuple[dict | None, str]:
    """Controles sobre lo que devuelve el modelo. Devuelve el texto limpio o el motivo por el que no pasó.
    frases: las frases del modelo; si la explicación copia una tal cual, no aporta y se rechaza (REQ-008)."""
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
    acciones = [p for p in ACCIONES_EN_EXPLICACION if p in exp.lower()]
    if acciones:
        return None, f"la explicación recomienda una acción ({acciones[0]}): solo debe explicar los motivos"
    if fuentes is not None and "Vehículo" not in fuentes and any(p in f" {exp.lower()}" for p in VEHICULO_EN_EXPLICACION):
        return None, "la explicación habla del vehículo, pero ningún motivo de alerta es del vehículo: usa solo los motivos"
    copiadas = [f for f in (frases or []) if len(f) > 20 and f.lower().rstrip(".") in exp.lower()]
    if copiadas:
        return None, "la explicación copia una frase del modelo tal cual: explícala con tus palabras"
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


def _consultar(cliente, detalle: dict, accion: dict, fija: str | None = None, *, sistema: str = SISTEMA,
               herramientas: list | None = None, datos: dict | None = None, pedido: str | None = None,
               revisor=None) -> dict | None:
    """Conversación con herramientas. Por defecto, la del contrato; la de una cuota pasa sus propias instrucciones,
    herramientas, datos y controles (REQ-012)."""
    herramientas = herramientas or HERRAMIENTAS
    datos = datos or _datos_herramientas(detalle)
    pedido = pedido or (f'Contrato {detalle["contrato"]["codigo_cliente"]}. Acción elegida: {accion["nombre"]} '
              f'(canal: {accion.get("canal")}, contacta al titular: {"sí" if accion.get("contacta_cliente") else "no"}). '
              f'Por qué se eligió: {accion.get("por_que", "")}')
    mensajes = [{"role": "user", "content": pedido}]
    usadas = []
    corregido = False
    paso = -1
    while (paso := paso + 1) < MAX_PASOS + (1 if corregido else 0):   # la corrección suma un paso extra
        extra = {"tool_choice": {"type": "none"}} if paso >= MAX_PASOS - 1 or corregido else {}   # responder ya
        r = cliente.messages.create(model=variable("ANTHROPIC_MODEL", MODELO_POR_DEFECTO), max_tokens=1200,
                                    system=sistema, tools=herramientas, messages=mensajes, **extra)
        llamadas = [b for b in r.content if getattr(b, "type", "") == "tool_use"]
        if not llamadas:
            texto = "".join(getattr(b, "text", "") for b in r.content)
            respuesta = _json_final(texto)
            if isinstance(respuesta, dict) and fija:
                respuesta["explicacion"] = fija   # riesgo bajo sin atraso: el aviso no lo cambia el asistente (REQ-008)
            motivos = [] if fija else detalle.get("explicacion", {}).get("frases", [])
            controles = revisor or revisar
            final, motivo = controles(respuesta, [f["texto"] for f in motivos], None if fija else [f["fuente"] for f in motivos])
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
            fija = None if detalle.get("explicacion", {}).get("mostrar", True) else explicacion_base
            resultado = _consultar(cliente or _cliente(), detalle, accion, fija)
        except Exception as e:      # sin conexión, sin saldo o error de la API: la pantalla sigue funcionando
            _anotar(f"{type(e).__name__}: {str(e)[:300]}")
            resultado = None
    if resultado is None:
        return respaldo(detalle, accion, explicacion_base)
    resultado["fecha"] = datetime.now().isoformat(timespec="seconds")
    _guardar_cache(clave, resultado)
    return resultado


# ---------------------------------------------------------------------------
# Predicción por cuota (REQ-012, HU-010, CA-38): la misma idea, con una cuota con fecha de vencimiento.
# ---------------------------------------------------------------------------
VERSION_CUOTA = "c2"

SISTEMA_CUOTA = """Eres un compañero del equipo de cobranzas de Millennium (leasing de vehículos de trabajo en Perú).
Escribes para un asesor que organiza su día por cuotas con fecha de vencimiento. El contrato hoy está al día.

Para una cuota y la acción que ya eligió el asesor, entrega:
1. "explicacion": UNA sola frase corta (máximo 30 palabras), en palabras sencillas de cobranzas, que explique por qué
   esta cuota podría pagarse con atraso. Usa como máximo dos motivos, y solo los de "motivos_del_modelo" (en ver_cuota).
   No repitas lo que ya está en pantalla: ni el número de cuota, ni la fecha de vencimiento, ni porcentajes.
   Solo explica: no recomiendes ni menciones ninguna acción (preguntar, llamar, ofrecer, ayudar, conviene).
   Si ningún motivo es del vehículo, no menciones el vehículo, los km ni el manejo.
2. "mensaje": el texto de la acción, listo para revisar. El titular está al día: es cobranza preventiva.
   Solo recuerda la cuota y su fecha y ofrece ayuda. No supongas que habrá un problema ni preguntes por el pago
   (nada de "¿cómo va con el pago?", "¿todo bien con el pago?" ni "si necesita apoyo para pagarla").
   - Recordatorio o WhatsApp: 2 o 3 frases cortas y cordiales. Usa el día tal como viene en "dia_vencimiento".
     Ejemplo: "Buenos días, le saluda Millennium. Le recordamos que su cuota 143 vence el miércoles 4 nov. Si tiene alguna consulta, estamos para ayudarle."
   - Teléfono: guion breve con el mismo tono (saludo, recordar la cuota y su fecha, ofrecer ayuda).
   - El mensaje debe corresponder a la acción elegida: si la acción es un plan de pagos, después del recordatorio puedes
     decir que, si le resulta útil, se pueden conversar opciones para fraccionar la cuota; si es la consulta por el
     vehículo, pregunta solo si el vehículo está funcionando con normalidad.
   - Si la acción no contacta al titular: nota interna de 1 o 2 frases para el supervisor o el área técnica.

Reglas que no se pueden romper:
- Usa solo datos de las herramientas. No inventes montos, fechas, nombres ni causas.
- Describe el vehículo y el contrato, nunca la conducta de la persona.
- Al titular nunca le menciones el GPS, el rastreo, los km ni que se sigue el vehículo. Solo puedes preguntarle si el
  vehículo tiene algún problema.
- El mensaje es solo para el titular. Nada de amenazas, avisos que parezcan judiciales, centrales de riesgo, familiares ni terceros.
- Tono cordial y respetuoso, en español de Perú, tratando de usted. Sin emojis.
- No prometas refinanciamientos ni planes de pago: se ofrecen como posibilidad a conversar.
- No uses el signo "·" ni listas. Nada de cifras técnicas ni el código del contrato en la explicación.

Antes de escribir, consulta con las herramientas lo que necesites. Responde al final solo con JSON:
{"explicacion": "...", "mensaje": "..."}"""

HERRAMIENTAS_CUOTA = [
    {"name": "ver_cuota", "description": "La cuota: día de vencimiento, plazo para actuar, riesgo y motivos del modelo.",
     "input_schema": {"type": "object", "properties": {}}},
    *HERRAMIENTAS[1:],
]
NOMBRES_HERRAMIENTA["ver_cuota"] = "Resumen de la cuota"

PREGUNTA_POR_EL_PAGO = ("cómo va con el pago", "como va con el pago", "todo bien con el pago", "va a poder pagar",
                        "podrá pagar", "podra pagar", "para pagarla", "para pagarlas", "dificultad con el pago",
                        "dificultad para pagar", "dificultades para pagar", "problema con el pago", "problemas con el pago",
                        "va a pagar", "piensa pagar")

SEGUIMIENTO_EN_MENSAJE = ("gps", "rastre", "monitore", "ubicación", "ubicacion", "recorri", " km", "kilómetr", "kilometr",
                          "seguimiento del vehículo", "seguimos su vehículo")


def revisar_cuota(texto, frases: list[str] | None = None, fuentes: list[str] | None = None) -> tuple[dict | None, str]:
    """Controles de la cuota: los del contrato más una sola frase, sin porcentaje ni número de cuota en la
    explicación, y sin mencionar el seguimiento del vehículo al titular (CA-38)."""
    final, motivo = revisar(texto, frases, fuentes)
    if not final:
        return None, motivo
    exp, msj = final["explicacion"], final["mensaje"]
    if len([f for f in re.split(r"(?<=[.!?])\s+", exp.strip()) if f]) > 1:
        return None, "la explicación debe ser una sola frase"
    if "%" in exp or re.search(r"\bpor ?ciento\b", exp, re.I):
        return None, "la explicación repite un porcentaje que ya está en pantalla"
    if re.search(r"\bcuotas? (n\.?º ?)?\d+\b", exp, re.I):
        return None, "la explicación repite el número de cuota que ya está en pantalla"
    pago = [p for p in PREGUNTA_POR_EL_PAGO if p in msj.lower()]
    if pago:
        return None, f"el titular está al día: el mensaje solo recuerda la cuota y ofrece ayuda, no pregunta por el pago ({pago[0]})"
    seguimiento = [p for p in SEGUIMIENTO_EN_MENSAJE if p in f" {msj.lower()}"]
    if seguimiento:
        return None, f"el mensaje al titular menciona el seguimiento del vehículo ({seguimiento[0].strip()})"
    return final, ""


def _datos_cuota(detalle: dict) -> dict:
    datos = _datos_herramientas(detalle)
    q = detalle["cuota"]
    datos["ver_cuota"] = {
        "riesgo": detalle["contrato"]["nivel"], "dia_vencimiento": q["dia_vencimiento"], "plazo": q["plazo"]["texto"],
        "cuota_ya_pagada": q["ya_pagada"],
        "motivos_del_modelo": [{"texto": f["texto"], "fuente": f["fuente"]} for f in detalle["explicacion"]["frases"]],
        "otras_cuotas_del_contrato": [{"vence": p["fecha_esperada"], "riesgo": p.get("nivel")}
                                      for p in detalle["linea_de_tiempo"] if not p.get("actual")],
    }
    return datos


def respaldo_cuota(detalle: dict, accion: dict, explicacion_base: str) -> dict:
    """Plantillas por cuota (titular al día): recuerdan la cuota y su fecha y ofrecen ayuda, sin preguntar por el pago
    ni mencionar el GPS. El texto corresponde a la acción elegida (ajuste del 1 dic)."""
    c, q = detalle["contrato"], detalle["cuota"]
    dia = q["dia_vencimiento"]
    if accion["id"] in NO_CONTACTA:
        mensaje = (f'Contrato {c["codigo_cliente"]}, cuota {q["n_cuota"]} que vence el {dia}, riesgo {c["nivel"]} '
                   f'({round(c["probabilidad"] * 100)} %). {explicacion_base} Acción propuesta: {accion["nombre"]}.')
    elif accion["id"] == "plan_pagos":
        mensaje = (f'Buenos días, le saluda Millennium. Le recordamos que su cuota {q["n_cuota"]} vence el {dia}. '
                   f'Si le resulta útil, podemos conversar opciones para fraccionarla. Estamos para ayudarle.')
    elif accion["id"] == "consulta_uso_vehiculo":
        mensaje = (f'Buenos días, le saluda Millennium. Le recordamos que su cuota {q["n_cuota"]} vence el {dia}. '
                   f'¿Su vehículo está funcionando con normalidad? Si tiene algún inconveniente, cuéntenos y vemos cómo ayudarle.')
    elif accion.get("canal") == "Teléfono":
        mensaje = (f'Buenos días, le saluda Millennium. Le llamamos para recordarle que su cuota {q["n_cuota"]} vence el {dia}. '
                   f'Si tiene alguna consulta, estamos para ayudarle.')
    else:
        mensaje = (f'Buenos días, le saluda Millennium. Le recordamos que su cuota {q["n_cuota"]} vence el {dia}. '
                   f'Si tiene alguna consulta, estamos para ayudarle.')
    return {"explicacion": explicacion_base, "mensaje": mensaje, "herramientas": [], "origen": "respaldo"}


def asistir_cuota(detalle: dict, accion: dict, explicacion_base: str, cliente=None) -> dict:
    """Motivo (una frase) y mensaje para una cuota y una acción. Caché por cuota y acción."""
    c, q = detalle["contrato"], detalle["cuota"]
    clave = f'{VERSION_CUOTA}|{c["codigo_cliente"]}#{q["n_cuota"]}|{accion["id"]}|{c["probabilidad"]}|{huella_reglas(accion)}'
    if clave in (cache := _leer_cache()):
        return cache[clave]
    apagado = variable("ASISTENTE_APAGADO") == "1" or not variable("ANTHROPIC_API_KEY")
    resultado = None
    if not apagado or cliente is not None:
        try:
            fija = None if detalle["explicacion"]["mostrar"] else explicacion_base
            pedido = (f'Contrato {c["codigo_cliente"]}, cuota que vence el {q["dia_vencimiento"]}. Acción elegida: '
                      f'{accion["nombre"]} (canal: {accion.get("canal")}, contacta al titular: '
                      f'{"sí" if accion.get("contacta_cliente") else "no"}). Plazo: {q["plazo"]["texto"]}.')
            resultado = _consultar(cliente or _cliente(), detalle, accion, fija, sistema=SISTEMA_CUOTA,
                                   herramientas=HERRAMIENTAS_CUOTA, datos=_datos_cuota(detalle), pedido=pedido,
                                   revisor=revisar_cuota)
        except Exception as e:
            _anotar(f"{type(e).__name__}: {str(e)[:300]}")
            resultado = None
    if resultado is None:
        return respaldo_cuota(detalle, accion, explicacion_base)
    resultado["fecha"] = datetime.now().isoformat(timespec="seconds")
    _guardar_cache(clave, resultado)
    return resultado
