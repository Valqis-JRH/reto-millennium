"""Acción sugerida por regla (RN-08). Es la base que usa la lista de contratos por atender y la respuesta de respaldo del agente.
Solo devuelve acciones activas del catálogo (config/acciones.json); si la preferida está desactivada, pasa a la siguiente.
Catálogo: 6 acciones base de Millennium (respuesta del 29 nov) + acciones propuestas por el equipo, cada una con la señal
que la activa. El agente explica y puede elegir otra del catálogo, pero nunca inventa acciones ni decide el riesgo."""
from datetime import date, datetime, time, timedelta

from .config import leer_json

# Si la preferida no está activa: de la más útil a la más suave
ORDEN_RESPALDO = ["llamada_gestor", "mensaje_whatsapp", "plan_pagos", "recordatorio_anticipado",
                  "consulta_uso_vehiculo", "revisar_equipo_gps", "seguimiento_normal"]
# Valores por defecto; los vigentes están en config/reglas.json, bloque "umbrales_acciones"
UMBRALES_POR_DEFECTO = {"caida_uso": 0.30, "dias_atraso_escalar": 14, "semanas_sin_senal_revisar": 2,
                        "cuotas_atraso_plan_pagos": 3}


def caida_uso(variables: dict) -> float:
    """Cuánto menos trabaja el vehículo que lo normal: 1 − km de las últimas 2 semanas frente a su normal (0 si no hay dato)."""
    ratio = variables.get("km_ultimas_2_semanas_frente_a_su_normal")
    if not (isinstance(ratio, (int, float)) and ratio == ratio):   # modelo por cuota: la semana nueva (REQ-012)
        ratio = variables.get("km_semana_siguiente_frente_a_su_normal")
    return max(0.0, 1 - float(ratio)) if isinstance(ratio, (int, float)) and ratio == ratio else 0.0


def umbrales() -> dict:
    """Umbrales vigentes de las acciones. Se leen en cada consulta para que un cambio de regla aplique sin reiniciar."""
    u = dict(UMBRALES_POR_DEFECTO)
    try:
        u.update({k: v for k, v in leer_json("reglas.json").get("umbrales_acciones", {}).items() if not k.startswith("_")})
    except FileNotFoundError:
        pass
    return u


def candidatas(contrato: dict, razones: list[dict]) -> list[str]:
    variables = {r["variable"]: r.get("valor") for r in razones}
    nivel = contrato.get("nivel")
    en_atraso = bool(contrato.get("ya_en_atraso"))
    dificultad = "dificultad" in variables          # ya tuvo cuotas fraccionadas o refinanciadas
    u = umbrales()
    pref = []
    if contrato.get("gps_desconectado") or (variables.get("gps_desconectado") or 0) > 0:
        pref.append("escalar_supervisor")           # cadena manipulación -> energía desconectada en <= 60 s
    if en_atraso and nivel == "alto" and (contrato.get("max_dias_vencida") or 0) >= u["dias_atraso_escalar"]:
        pref.append("escalar_supervisor")
    if en_atraso and dificultad:
        pref.append("refinanciamiento")
    if (variables.get("cuotas_con_7_dias_atraso") or 0) >= u["cuotas_atraso_plan_pagos"] or dificultad:
        pref.append("plan_pagos")
    if en_atraso:
        pref.append("llamada_gestor")
    if not en_atraso and caida_uso(variables) > u["caida_uso"]:
        pref.append("consulta_uso_vehiculo")
    if (contrato.get("semanas_sin_senal") or 0) >= u["semanas_sin_senal_revisar"]:
        pref.append("revisar_equipo_gps")
    if nivel == "alto":
        pref += ["recordatorio_anticipado", "llamada_gestor"]
    if nivel == "medio":
        pref.append("mensaje_whatsapp")
    if nivel == "bajo":
        pref.append("seguimiento_normal")
    pref = list(dict.fromkeys(pref))
    return pref + [a for a in ORDEN_RESPALDO if a not in pref]


def motivo_no_aplica(accion_id: str, contrato: dict, razones: list[dict]) -> str | None:
    """Motivo por el que una acción sería incoherente para este contrato; None si aplica.
    El gestor puede elegir cualquier acción que aplique; las que no, se muestran bloqueadas con este motivo."""
    variables = {r["variable"]: r.get("valor") for r in razones}
    en_atraso = bool(contrato.get("ya_en_atraso"))
    dificultad = "dificultad" in variables
    vencida = contrato.get("cuota_vencida") or {}
    cuota = f"La cuota {vencida['n_cuota']}" if vencida.get("n_cuota") else "Una cuota"
    sin_senal = contrato.get("semanas_sin_senal") or 0
    if accion_id == "seguimiento_normal" and (en_atraso or contrato.get("nivel") == "alto"):
        return "El contrato tiene una cuota vencida." if en_atraso else "El riesgo del contrato es alto."
    if accion_id == "refinanciamiento" and not dificultad:
        return "Es para contratos que ya tuvieron cuotas fraccionadas o refinanciadas, y este no tuvo."
    if accion_id == "refinanciamiento" and not en_atraso:
        return "Es para contratos con una cuota vencida, y este está al día."
    if accion_id == "recordatorio_anticipado" and en_atraso:
        return f"{cuota} ya venció: el recordatorio es para antes del vencimiento."
    if accion_id == "revisar_equipo_gps" and sin_senal < umbrales()["semanas_sin_senal_revisar"]:
        return ("El GPS reporta con normalidad: ninguna semana sin señal." if sin_senal == 0
                else f"El GPS reporta con normalidad: solo {sin_senal} semana sin señal.")
    return None


def por_que(accion_id: str, contrato: dict, razones: list[dict], catalogo: dict) -> str:
    """Motivo de la acción para este contrato, en lenguaje de cobranzas. Describe el contrato y el vehículo."""
    variables = {r["variable"]: r.get("valor") for r in razones}
    vencida = contrato.get("cuota_vencida") or {}
    proximas = contrato.get("cuotas_por_vencer") or []
    siguientes = " y la ".join(str(n) for n in proximas[:2])
    antes = f" antes de que venzan la {siguientes}" if siguientes else ""
    n7 = int(variables.get("cuotas_con_7_dias_atraso") or 0)
    caida = caida_uso(variables)
    if accion_id == "escalar_supervisor":
        if contrato.get("gps_desconectado") or (variables.get("gps_desconectado") or 0) > 0:
            return "El GPS del vehículo fue desconectado. Cualquier medida sobre el vehículo la decide Millennium."
        return f"Riesgo alto con {contrato.get('max_dias_vencida', 0)} días de atraso: conviene que lo revise un supervisor."
    if accion_id == "refinanciamiento":
        return "Hay una cuota vencida y el contrato ya tuvo cuotas fraccionadas o refinanciadas. Lo aprueba Millennium."
    if accion_id == "plan_pagos":
        if n7 >= umbrales()["cuotas_atraso_plan_pagos"]:
            return f"{n7} cuotas se pagaron con 7 días o más de atraso. Fraccionar la cuota ayuda a ponerse al día."
        return "El contrato ya tuvo cuotas fraccionadas o refinanciadas. Fraccionar la cuota ayuda a ponerse al día."
    if accion_id == "llamada_gestor" and vencida:
        return (f"La cuota {vencida['n_cuota']} venció hace {vencida['dias']} días. Una llamada permite entender "
                f"qué pasa con el contrato o el vehículo{antes}.")
    if accion_id == "consulta_uso_vehiculo" and caida:
        return (f"El vehículo trabaja {round(caida * 100)} % menos de lo normal y el contrato está al día. "
                "Preguntar por el vehículo a tiempo permite ofrecer ayuda antes del vencimiento.")
    if accion_id == "revisar_equipo_gps":
        return (f"Hubo {contrato.get('semanas_sin_senal', 0)} semanas con días sin señal. Sin señal no significa "
                "sin uso: revisar el equipo recupera la información del vehículo.")
    fijos = {
        "recordatorio_anticipado": "Riesgo alto con el contrato al día: avisar 1 o 2 días hábiles antes del vencimiento.",
        "mensaje_whatsapp": "Riesgo medio con el contrato al día: basta un recordatorio o una consulta.",
        "seguimiento_normal": "El riesgo es bajo y el contrato está al día.",
        "llamada_gestor": "Riesgo alto sin una señal más específica: una llamada permite entender qué pasa con el contrato o el vehículo.",
    }
    if accion_id in fijos:
        return fijos[accion_id]
    cuando = catalogo.get(accion_id, {}).get("cuando", "")
    return f"Se usa cuando: {cuando[:1].lower()}{cuando[1:]}." if cuando else ""


def sugerir(contrato: dict, razones: list[dict], catalogo: list[dict]) -> dict | None:
    """Primera acción candidata que esté activa y que aplique al contrato."""
    activas = {a["id"]: a for a in catalogo if a.get("activa")}
    for accion_id in candidatas(contrato, razones):
        if accion_id in activas and not motivo_no_aplica(accion_id, contrato, razones):
            return activas[accion_id]
    return None


def evaluar_acciones(contrato: dict, razones: list[dict], catalogo: list[dict]) -> dict:
    """Para el detalle: acción sugerida, acciones que aplican (con su porqué) y las que no aplican (con su motivo).
    Las acciones desactivadas en el catálogo no se muestran."""
    por_id = {a["id"]: a for a in catalogo}
    sugerida = sugerir(contrato, razones, catalogo)
    aplican, no_aplican = [], []
    for accion in sorted((a for a in catalogo if a.get("activa")), key=lambda a: a.get("intensidad", 0)):
        base = {k: accion.get(k) for k in ("id", "nombre", "nombre_corto", "boton", "origen", "canal",
                                            "contacta_cliente", "requiere_aprobacion", "nota")}
        motivo = motivo_no_aplica(accion["id"], contrato, razones)
        if motivo:
            no_aplican.append({**base, "motivo": motivo})
        else:
            aplican.append({**base, "sugerida": bool(sugerida and accion["id"] == sugerida["id"]),
                            "por_que": por_que(accion["id"], contrato, razones, por_id)})
    return {"sugerida": sugerida["id"] if sugerida else None, "aplican": aplican, "no_aplican": no_aplican}


def proximo_contacto(desde: datetime, reglas_contacto: dict) -> datetime:
    """Primer momento permitido para llamar o escribir al titular: lunes a viernes, 7:00 a 20:00, sin feriados."""
    ini = time.fromisoformat(reglas_contacto.get("hora_inicio", "07:00"))
    fin = time.fromisoformat(reglas_contacto.get("hora_fin", "20:00"))
    dias = set(reglas_contacto.get("dias_habiles", [0, 1, 2, 3, 4]))
    feriados = {date.fromisoformat(f) for f in reglas_contacto.get("feriados", [])}
    t = desde
    for _ in range(30):
        habil = t.weekday() in dias and t.date() not in feriados
        if habil and t.time() < ini:
            return datetime.combine(t.date(), ini)
        if habil and t.time() < fin:
            return t
        t = datetime.combine(t.date() + timedelta(days=1), time(0, 0))
    raise ValueError("No hay día hábil en los próximos 30 días")


DIAS_LARGOS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def dia_texto(d: date) -> str:
    """«miércoles 4 nov»."""
    return f"{DIAS_LARGOS[d.weekday()]} {d.day} {MESES_CORTOS[d.month - 1]}"


def plazo_contacto(vence: date, desde: datetime, reglas_contacto: dict) -> dict:
    """Plazo para actuar sobre una cuota (RN-11, CA-37): el último día permitido de contacto antes del vencimiento,
    hasta la hora de cierre. Si no queda ninguno, el mismo día del vencimiento (si es hábil y no pasó)."""
    fin = time.fromisoformat(reglas_contacto.get("hora_fin", "20:00"))
    dias = set(reglas_contacto.get("dias_habiles", [0, 1, 2, 3, 4]))
    feriados = {date.fromisoformat(f) for f in reglas_contacto.get("feriados", [])}
    habil = lambda d: d.weekday() in dias and d not in feriados
    hora_fin = f"{fin.hour}:{fin.minute:02d}"
    d = vence - timedelta(days=1)
    while d >= desde.date():
        if habil(d):
            return {"desde": desde.isoformat(timespec="minutes"), "hasta": datetime.combine(d, fin).isoformat(timespec="minutes"),
                    "mismo_dia": False, "texto": f"Antes del {dia_texto(vence)}: hasta el {dia_texto(d)}, {hora_fin}",
                    "corto": f"Antes del {dia_texto(vence)}"}
        d -= timedelta(days=1)
    if habil(vence) and vence >= desde.date():
        return {"desde": desde.isoformat(timespec="minutes"), "hasta": datetime.combine(vence, fin).isoformat(timespec="minutes"),
                "mismo_dia": True, "texto": f"El mismo día del vencimiento: {dia_texto(vence)}, hasta las {hora_fin}",
                "corto": f"El mismo {dia_texto(vence)}"}
    return {"desde": desde.isoformat(timespec="minutes"), "hasta": None, "mismo_dia": False,
            "texto": f"Ya no hay horario permitido antes del vencimiento ({dia_texto(vence)}): contactar el {dia_texto(desde.date())}",
            "corto": f"Desde el {dia_texto(desde.date())}"}
