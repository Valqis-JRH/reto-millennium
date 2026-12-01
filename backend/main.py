"""Servidor de la mesa de priorización de cobranzas."""
from datetime import date, datetime, timedelta

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import datos as D, recalculo
from . import agente, auth, decisiones
from . import cuotas as CU
from . import reglas as R
from .config import FRONTEND_DIST, leer_json
from .explicacion import SIN_SENALES, aviso, explicar, frases, mostrar_porque
from .priorizacion import priorizar
from .sugerencias import caida_uso, dia_texto, evaluar_acciones, plazo_contacto, proximo_contacto, sugerir, umbrales

app = FastAPI(title="Millennium: contratos por atender")

COOKIE = "sesion"


def sesion_actual(request: Request) -> dict:
    """Usuario con sesión iniciada. Si no hay sesión válida, la ruta responde 401."""
    usuario = auth.leer_token(request.cookies.get(COOKIE))
    if not usuario:
        raise HTTPException(status_code=401, detail="Inicia sesión para continuar")
    return usuario


def solo_jefe(usuario: dict = Depends(sesion_actual)) -> dict:
    if usuario["rol"] != "jefe":
        raise HTTPException(status_code=403, detail="Solo el jefe de cobranzas puede cambiar las reglas de negocio")
    return usuario


class Credenciales(BaseModel):
    usuario: str = Field(max_length=60)
    clave: str = Field(max_length=200)


def _origen(request: Request) -> str:
    return request.client.host if request.client else "desconocido"


@app.post("/api/sesion")
def iniciar_sesion(cuerpo: Credenciales, request: Request, response: Response):
    if not auth.usuarios():
        raise HTTPException(status_code=503, detail="No hay usuarios configurados. Define USUARIOS en el archivo .env")
    espera = auth.segundos_de_bloqueo(_origen(request), cuerpo.usuario)
    if espera:
        raise HTTPException(status_code=429, detail=f"Demasiados intentos. Vuelve a intentar en {-(-espera // 60)} minuto(s)")
    usuario = auth.verificar(cuerpo.usuario, cuerpo.clave)
    if not usuario:
        auth.registrar_fallo(_origen(request), cuerpo.usuario)
        raise HTTPException(status_code=401, detail="Usuario o clave incorrectos")
    auth.limpiar_fallos(_origen(request), cuerpo.usuario)
    segura = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(COOKIE, auth.crear_token(usuario), max_age=auth.DURACION_SESION, httponly=True,
                        samesite="lax", secure=segura, path="/")
    return {"usuario": usuario["usuario"], "nombre": usuario["nombre"], "rol": usuario["rol"]}


@app.get("/api/sesion")
def ver_sesion(usuario: dict = Depends(sesion_actual)):
    return {"usuario": usuario["usuario"], "nombre": usuario["nombre"], "rol": usuario["rol"]}


@app.delete("/api/sesion")
def cerrar_sesion(response: Response):
    response.delete_cookie(COOKIE, path="/")
    return {"estado": "sesion_cerrada"}

COLUMNAS_TABLA = ["codigo_cliente", "probabilidad", "ranking", "nivel", "ya_en_atraso", "max_dias_vencida",
                  "semanas_sin_senal", "senal_principal", "fuente_principal", "priorizado"]
VENCIDAS = ("vencida_impaga", "fraccionada_en_curso")


def _datos():
    return D.cargar()


def _al_dia(d) -> set | None:
    """Contratos al día según el entregable por cuota (RN-11); None si aún no hay predicción por cuota."""
    return None if d.cuotas.empty else set(d.cuotas.codigo_cliente)


def _razones_por_contrato(d):
    return {} if d.razones.empty else {
        cli: D.filas(g.sort_values("orden").drop(columns="codigo_cliente")) for cli, g in d.razones.groupby("codigo_cliente")}


def _cuotas_por_contrato(d):
    return {} if d.historial.empty else {
        cli: D.filas(g.sort_values("n_cuota").drop(columns="codigo_cliente")) for cli, g in d.historial.groupby("codigo_cliente")}


def _dias_desde(fecha_iso: str, corte_iso: str) -> int:
    return (datetime.fromisoformat(corte_iso) - datetime.fromisoformat(fecha_iso)).days


def _contexto_cuotas(cuotas: list[dict], corte: str) -> dict:
    """Datos de cuotas que usan las reglas y las pantallas: cuota vencida más antigua y próximas por vencer."""
    vencidas = [c for c in cuotas if c["estado"] in VENCIDAS]
    por_vencer = [c for c in cuotas if c["estado"] == "por_vencer"]
    vencida = None
    if vencidas:
        v = vencidas[0]
        vencida = {"n_cuota": v["n_cuota"], "fecha_esperada": v["fecha_esperada"], "dias": _dias_desde(v["fecha_esperada"], corte),
                   "estado": v["estado"]}
    return {
        "cuota_vencida": vencida,
        "cuotas_por_vencer": [c["n_cuota"] for c in por_vencer],
        "proxima_cuota": ({"n_cuota": por_vencer[0]["n_cuota"], "fecha_esperada": por_vencer[0]["fecha_esperada"]}
                          if por_vencer else None),
    }


MAX_VENCIDAS_LINEA = 3


def _punto_vencida(c: dict, corte: str) -> dict:
    return {"n_cuota": c["n_cuota"], "fecha_esperada": c["fecha_esperada"], "estado": "vencida",
            "dias": _dias_desde(c["fecha_esperada"], corte), "parcial": c["estado"] == "fraccionada_en_curso"}


def _linea_de_tiempo(cuotas: list[dict], corte: str) -> list[dict]:
    """Todas las cuotas vencidas y las 2 próximas por vencer (REQ-010). Con más de 3 vencidas: la más antigua,
    un resumen «y N más» y la más reciente. Sin vencidas: la última pagada y las 2 próximas."""
    pasadas = [c for c in cuotas if c["estado"] != "por_vencer"]
    vencidas = [c for c in pasadas if c["estado"] in VENCIDAS]
    puntos = []
    if len(vencidas) > MAX_VENCIDAS_LINEA:
        puntos = [_punto_vencida(vencidas[0], corte),
                  {"n_cuota": None, "fecha_esperada": None, "estado": "resumen", "dias": None, "mas": len(vencidas) - 2},
                  _punto_vencida(vencidas[-1], corte)]
    elif vencidas:
        puntos = [_punto_vencida(c, corte) for c in vencidas]
    elif pasadas:
        u = pasadas[-1]
        puntos = [{"n_cuota": u["n_cuota"], "fecha_esperada": u["fecha_esperada"], "estado": u["estado"], "dias": u.get("dias_atraso")}]
    for c in [c for c in cuotas if c["estado"] == "por_vencer"][:2]:
        puntos.append({"n_cuota": c["n_cuota"], "fecha_esperada": c["fecha_esperada"], "estado": "por_vencer", "dias": None})
    return puntos


def _enriquecer(contrato: dict, cuotas: list[dict], corte: str) -> dict:
    return {**contrato, **_contexto_cuotas(cuotas, corte)}


@app.get("/api/estado", dependencies=[Depends(sesion_actual)])
def estado():
    d = _datos()
    return {"origen_datos": d.origen, "contratos": len(d.contratos), "reglas": leer_json("reglas.json")}


@app.get("/api/contratos", dependencies=[Depends(sesion_actual)])
def listar_contratos(pct: float | None = Query(None, gt=0, le=1)):
    reglas = leer_json("reglas.json")
    corte = reglas["fecha_corte"]
    pct = pct if pct is not None else reglas["pct_priorizado"]
    d = _datos()
    tabla = priorizar(d.contratos, pct)
    catalogo = leer_json("acciones.json")
    razones = _razones_por_contrato(d)
    cuotas = _cuotas_por_contrato(d)
    registro = decisiones.leer()
    al_dia = _al_dia(d)
    contratos = []
    for c in D.filas(tabla, COLUMNAS_TABLA):
        cli = c["codigo_cliente"]
        c = _enriquecer(c, cuotas.get(cli, []), corte)
        c["en_gestion"] = al_dia is not None and cli not in al_dia   # en mora: no está en la predicción por cuota (CA-35)
        if not mostrar_porque(c):   # riesgo bajo sin atraso: razones débiles, no se muestran como motivo (REQ-008)
            c["senal_principal"], c["fuente_principal"] = "Sin señales fuertes de atraso", None
        elif not c.get("senal_principal"):
            c["senal_principal"] = SIN_SENALES
        accion = sugerir(c, razones.get(cli, []), catalogo)
        c["accion_sugerida"] = ({"id": accion["id"], "nombre": accion["nombre"],
                                 "nombre_corto": accion.get("nombre_corto") or accion["nombre"]} if accion else None)
        decision = registro.get(cli)
        c["estado_accion"] = decisiones.estado(decision, accion["id"] if accion else None)
        if decision and decision.get("accion_id") and decision["decision"] != "descartada":
            elegida = next((a for a in catalogo if a["id"] == decision["accion_id"]), None)
            if elegida:
                c["accion_sugerida"] = {"id": elegida["id"], "nombre": elegida["nombre"],
                                        "nombre_corto": elegida.get("nombre_corto") or elegida["nombre"]}
        contratos.append(c)
    prior = [c for c in contratos if c["priorizado"]]
    umbral_caida = umbrales()["caida_uso"]
    caida = sum(1 for rs in razones.values()
                if caida_uso({r["variable"]: r.get("valor") for r in rs}) > umbral_caida)
    return {
        "fecha_corte": corte,
        "umbral_dias_atraso": reglas["umbral_dias_atraso"],
        "horizonte_dias": reglas["horizonte_dias"],
        "pct_priorizado": pct,
        "total": len(tabla),
        "priorizados": len(prior),
        "resumen": {
            "priorizados_en_atraso": sum(c["ya_en_atraso"] for c in prior),
            "priorizados_al_dia": sum(not c["ya_en_atraso"] for c in prior),
            "caida_uso_mayor_30": caida,
        },
        "origen_datos": d.origen,
        "contratos": contratos,
    }


@app.get("/api/contratos/{codigo}", dependencies=[Depends(sesion_actual)])
def detalle_contrato(codigo: str):
    reglas = leer_json("reglas.json")
    corte = reglas["fecha_corte"]
    d = _datos()
    fila = d.contratos[d.contratos.codigo_cliente == codigo]
    if fila.empty:
        raise HTTPException(status_code=404, detail="Contrato no encontrado")

    def de(df, orden):
        if df.empty:
            return []
        return D.filas(df[df.codigo_cliente == codigo].sort_values(orden).drop(columns="codigo_cliente"))

    razones = de(d.razones, "orden")
    cuotas = de(d.historial, "n_cuota")
    contrato = _enriquecer(D.filas(fila)[0], cuotas, corte)
    tabla = priorizar(d.contratos, reglas["pct_priorizado"])
    contrato["priorizado"] = bool(tabla.loc[tabla.codigo_cliente == codigo, "priorizado"].iloc[0])
    al_dia = _al_dia(d)
    contrato["en_gestion"] = al_dia is not None and codigo not in al_dia
    mostrar = mostrar_porque(contrato)
    acciones = evaluar_acciones(contrato, razones, leer_json("acciones.json"))
    contacto = proximo_contacto(datetime.fromisoformat(corte) + timedelta(days=1), reglas.get("contacto", {}))
    decision = decisiones.leer().get(codigo)
    return {
        "contrato": contrato,
        "total_contratos": len(d.contratos),
        "fecha_corte": corte,
        "umbral_dias_atraso": reglas["umbral_dias_atraso"],
        "linea_de_tiempo": _linea_de_tiempo(cuotas, corte),
        "explicacion": {"texto": explicar(contrato, razones), "origen": "modelo", "mostrar": mostrar,
                        "frases": frases(razones) if mostrar else [], "aviso": None if mostrar else aviso(contrato)},
        "razones": [r for r in razones if r.get("texto")] if mostrar else [],
        "acciones": acciones,
        "contacto": {"desde": contacto.isoformat(timespec="minutes"), **reglas.get("contacto", {})},
        "decision": decision,
        "estado_accion": decisiones.estado(decision, acciones["sugerida"]),
        "historial_atraso": cuotas,
        "uso_vehiculo": de(d.uso, "semana_inicio"),
    }


@app.get("/api/asistente/estado", dependencies=[Depends(sesion_actual)])
def estado_asistente():
    return agente.estado()


class PedidoAsistente(BaseModel):
    accion_id: str | None = None


@app.post("/api/contratos/{codigo}/asistente", dependencies=[Depends(sesion_actual)])
def asistente(codigo: str, cuerpo: PedidoAsistente):
    """Explicación del caso y mensaje (o nota interna) para la acción elegida, redactados por el agente."""
    detalle = detalle_contrato(codigo)
    accion_id = cuerpo.accion_id or detalle["acciones"]["sugerida"]
    accion = next((a for a in detalle["acciones"]["aplican"] if a["id"] == accion_id), None)
    if not accion:
        raise HTTPException(status_code=422, detail="La acción no aplica a este contrato o está desactivada")
    return {"accion_id": accion_id, **agente.asistir(detalle, accion, detalle["explicacion"]["texto"])}


class Decision(BaseModel):
    decision: str            # aprobada o descartada
    accion_id: str | None = None
    nota: str = ""
    mensaje: str = ""        # texto final revisado por el gestor


@app.post("/api/contratos/{codigo}/accion", dependencies=[Depends(sesion_actual)])
def decidir(codigo: str, cuerpo: Decision, usuario: dict = Depends(sesion_actual)):
    detalle = detalle_contrato(codigo)
    acciones = detalle["acciones"]
    if cuerpo.decision not in ("aprobada", "descartada"):
        raise HTTPException(status_code=422, detail="La decisión debe ser «aprobada» o «descartada»")
    if cuerpo.decision == "aprobada":
        bloqueada = next((a for a in acciones["no_aplican"] if a["id"] == cuerpo.accion_id), None)
        if bloqueada:
            raise HTTPException(status_code=422, detail=f"Esa acción no aplica a este contrato: {bloqueada['motivo']}")
        if cuerpo.accion_id not in {a["id"] for a in acciones["aplican"]}:
            raise HTTPException(status_code=422, detail="La acción no existe o está desactivada en el catálogo")
    registro = decisiones.guardar(codigo, cuerpo.decision, cuerpo.accion_id if cuerpo.decision == "aprobada" else None,
                                  acciones["sugerida"], cuerpo.nota, cuerpo.mensaje, usuario)
    return {"decision": registro, "estado_accion": decisiones.estado(registro, acciones["sugerida"])}


# --- Predicción por cuota (REQ-012, RF-16, HU-010) ---------------------------------------------------------------

def _desde_contacto(reglas: dict) -> datetime:
    return proximo_contacto(datetime.fromisoformat(reglas["fecha_corte"]) + timedelta(days=1), reglas.get("contacto", {}))


def _accion_ref(accion: dict | None) -> dict | None:
    return {"id": accion["id"], "nombre": accion["nombre"], "nombre_corto": accion.get("nombre_corto") or accion["nombre"]} if accion else None


@app.get("/api/cuotas", dependencies=[Depends(sesion_actual)])
def listar_cuotas(pct: float | None = Query(None, gt=0, le=1)):
    reglas = leer_json("reglas.json")
    pct = pct if pct is not None else reglas["pct_priorizado"]
    d = _datos()
    t = CU.tabla(d.cuotas, pct, reglas["niveles"])
    base = {"fecha_corte": reglas["fecha_corte"], "pct_priorizado": pct, "origen_datos": d.origen,
            "ultimo_dia_gps": reglas.get("entregable_cuota", {}).get("ultimo_dia_gps"),
            "horizonte_dias": reglas["horizonte_dias"], "umbral_dias_atraso": reglas["umbral_dias_atraso"]}
    if t.empty:
        return {**base, "disponible": False, "total": 0, "priorizadas": 0, "contratos": 0, "en_gestion": 0, "cuotas": []}
    catalogo, registro, fuente = leer_json("acciones.json"), decisiones.leer(), D.fuentes()
    desde, contacto = _desde_contacto(reglas), reglas.get("contacto", {})
    sin_senal = dict(zip(d.contratos.codigo_cliente, d.contratos.semanas_sin_senal)) if "semanas_sin_senal" in d.contratos else {}
    del_contrato = t.sort_values("n_cuota").groupby("codigo_cliente").n_cuota.apply(list).to_dict()
    filas = []
    for f in D.filas(t):
        cli, n = f["codigo_cliente"], f["n_cuota"]
        razones = D.razones_cuota(f, fuente)
        accion = sugerir(CU.contrato(f, sin_senal.get(cli, 0), del_contrato[cli]), razones, catalogo)
        decision = registro.get(f"{cli}#{n}")
        ref = _accion_ref(accion)
        if decision and decision.get("accion_id") and decision["decision"] != "descartada":
            ref = _accion_ref(next((a for a in catalogo if a["id"] == decision["accion_id"]), accion))
        texto, fuente_motivo = CU.motivo(f, fuente)
        filas.append({"codigo_cliente": cli, "n_cuota": n, "fecha_esperada": f["fecha_esperada"],
                      "probabilidad": f["probabilidad"], "puesto": f["puesto"], "priorizado": bool(f["priorizado"]),
                      "nivel": f["nivel"], "ya_pagada": bool(f["ya_pagada"]), "motivo": texto, "fuente_motivo": fuente_motivo,
                      "accion_sugerida": ref, "estado_accion": decisiones.estado(decision, accion["id"] if accion else None),
                      "plazo": plazo_contacto(date.fromisoformat(f["fecha_esperada"]), desde, contacto)["corto"]})
    al_dia = t.codigo_cliente.nunique()
    return {**base, "disponible": True, "total": len(t), "priorizadas": int(t.priorizado.sum()), "contratos": al_dia,
            "en_gestion": max(0, len(d.contratos) - al_dia), "cuotas": filas}


@app.get("/api/cuotas/{codigo}/{n_cuota}", dependencies=[Depends(sesion_actual)])
def detalle_cuota(codigo: str, n_cuota: int):
    reglas = leer_json("reglas.json")
    d = _datos()
    t = CU.tabla(d.cuotas, reglas["pct_priorizado"], reglas["niveles"])
    sel = t[(t.codigo_cliente == codigo) & (t.n_cuota == n_cuota)] if not t.empty else t
    if sel.empty:
        raise HTTPException(status_code=404, detail="Cuota no encontrada")
    f = D.filas(sel)[0]
    razones = D.razones_cuota(f)
    hermanas = D.filas(t[t.codigo_cliente == codigo].sort_values("n_cuota"))
    fila_contrato = d.contratos[d.contratos.codigo_cliente == codigo]
    sin_senal = int(fila_contrato.semanas_sin_senal.iloc[0]) if not fila_contrato.empty and "semanas_sin_senal" in fila_contrato else 0
    contrato = CU.contrato(f, sin_senal, [q["n_cuota"] for q in hermanas])
    mostrar = CU.mostrar(f)
    fs = frases(razones)[:2] if mostrar else []   # máximo dos motivos (REQ-012)
    texto = " ".join(x["texto"].rstrip(".") + "." for x in fs) if fs else CU.aviso(f)
    acciones = evaluar_acciones(contrato, razones, leer_json("acciones.json"))
    desde = _desde_contacto(reglas)
    vence = date.fromisoformat(f["fecha_esperada"])
    decision = decisiones.leer().get(f"{codigo}#{n_cuota}")

    def de(df, orden):
        return [] if df.empty else D.filas(df[df.codigo_cliente == codigo].sort_values(orden).drop(columns="codigo_cliente"))

    return {
        "cuota": {"n_cuota": n_cuota, "fecha_esperada": f["fecha_esperada"], "dia_vencimiento": dia_texto(vence),
                  "probabilidad": f["probabilidad"], "puesto": f["puesto"], "total": len(t), "ya_pagada": bool(f["ya_pagada"]),
                  "plazo": plazo_contacto(vence, desde, reglas.get("contacto", {}))},
        "contrato": contrato,
        "total_contratos": len(t),
        "fecha_corte": reglas["fecha_corte"],
        "ultimo_dia_gps": reglas.get("entregable_cuota", {}).get("ultimo_dia_gps"),
        "umbral_dias_atraso": reglas["umbral_dias_atraso"],
        "linea_de_tiempo": [{"n_cuota": q["n_cuota"], "fecha_esperada": q["fecha_esperada"],
                             "estado": "pagada" if q["ya_pagada"] else "por_vencer", "dias": None,
                             "probabilidad": q["probabilidad"], "nivel": q["nivel"], "actual": q["n_cuota"] == n_cuota}
                            for q in hermanas],
        "explicacion": {"texto": texto, "origen": "modelo", "mostrar": mostrar, "frases": fs,
                        "aviso": None if mostrar else CU.aviso(f)},
        "razones": [r for r in razones if r.get("texto")][:2] if mostrar else [],
        "acciones": acciones,
        "contacto": {"desde": desde.isoformat(timespec="minutes"), **reglas.get("contacto", {})},
        "decision": decision,
        "estado_accion": decisiones.estado(decision, acciones["sugerida"]),
        "historial_atraso": de(d.historial, "n_cuota"),
        "uso_vehiculo": de(d.uso, "semana_inicio"),
    }


@app.post("/api/cuotas/{codigo}/{n_cuota}/asistente", dependencies=[Depends(sesion_actual)])
def asistente_cuota(codigo: str, n_cuota: int, cuerpo: PedidoAsistente):
    """Motivo (una frase) y mensaje para el titular de la acción elegida, redactados por el agente (CA-38)."""
    detalle = detalle_cuota(codigo, n_cuota)
    accion_id = cuerpo.accion_id or detalle["acciones"]["sugerida"]
    accion = next((a for a in detalle["acciones"]["aplican"] if a["id"] == accion_id), None)
    if not accion:
        raise HTTPException(status_code=422, detail="La acción no aplica a esta cuota o está desactivada")
    return {"accion_id": accion_id, **agente.asistir_cuota(detalle, accion, detalle["explicacion"]["texto"])}


@app.post("/api/cuotas/{codigo}/{n_cuota}/accion", dependencies=[Depends(sesion_actual)])
def decidir_cuota(codigo: str, n_cuota: int, cuerpo: Decision, usuario: dict = Depends(sesion_actual)):
    """La decisión se guarda para esa cuota (clave «código#cuota»): no cambia la otra cuota ni el contrato."""
    detalle = detalle_cuota(codigo, n_cuota)
    acciones = detalle["acciones"]
    if cuerpo.decision not in ("aprobada", "descartada"):
        raise HTTPException(status_code=422, detail="La decisión debe ser «aprobada» o «descartada»")
    if cuerpo.decision == "aprobada" and cuerpo.accion_id not in {a["id"] for a in acciones["aplican"]}:
        raise HTTPException(status_code=422, detail="Esa acción no aplica a esta cuota o está desactivada")
    registro = decisiones.guardar(f"{codigo}#{n_cuota}", cuerpo.decision, cuerpo.accion_id if cuerpo.decision == "aprobada" else None,
                                  acciones["sugerida"], cuerpo.nota, cuerpo.mensaje, usuario)
    return {"decision": registro, "estado_accion": decisiones.estado(registro, acciones["sugerida"])}


@app.get("/api/reglas", dependencies=[Depends(sesion_actual)])
def ver_reglas():
    return leer_json("reglas.json")


class CambioReglas(BaseModel):
    umbral_dias_atraso: int | None = None
    horizonte_dias: int | None = None
    pct_priorizado: float | None = None


@app.put("/api/reglas", dependencies=[Depends(solo_jefe)])
def cambiar_reglas(cuerpo: CambioReglas, usuario: dict = Depends(solo_jefe)):
    try:
        return R.guardar({k: v for k, v in cuerpo.model_dump().items() if v is not None}, usuario)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/api/recalcular")
def recalcular(usuario: dict = Depends(solo_jefe)):
    try:
        return R.recalcular(usuario)
    except recalculo.Ocupado as e:
        raise HTTPException(status_code=409, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/recalcular/estado", dependencies=[Depends(sesion_actual)])
def estado_recalculo():
    return recalculo.estado()


@app.get("/api/acciones", dependencies=[Depends(sesion_actual)])
def ver_acciones():
    return leer_json("acciones.json")


class CambioAccion(BaseModel):
    id: str
    activa: bool


@app.put("/api/acciones", dependencies=[Depends(solo_jefe)])
def cambiar_acciones(cuerpo: list[CambioAccion], usuario: dict = Depends(solo_jefe)):
    try:
        return R.cambiar_acciones([c.model_dump() for c in cuerpo], usuario)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# Pantallas ya compiladas (frontend/dist). Cualquier ruta que no sea /api devuelve la app.
SIN_PANTALLAS = """<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Faltan las pantallas</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="font-family: system-ui, sans-serif; max-width: 640px; margin: 64px auto; padding: 0 24px; color: #111C46">
<h1>Faltan las pantallas compiladas</h1>
<p>El servidor funciona, pero no encuentra la carpeta <code>frontend/dist</code>. Para crearla:</p>
<pre style="background: #F4F6F9; padding: 12px; border-radius: 8px">cd frontend
npm install
npm run build</pre>
<p>Luego recarga esta página. La API sigue disponible en <code>/api</code>.</p>
</body></html>"""

if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")


@app.get("/{ruta:path}", include_in_schema=False)
def app_web(ruta: str):
    """Entrega la app. Si faltan las pantallas, explica cómo compilarlas. Nunca entrega archivos fuera de frontend/dist."""
    dist = FRONTEND_DIST.resolve()
    if not (dist / "index.html").is_file():
        return HTMLResponse(SIN_PANTALLAS, status_code=503)
    archivo = (dist / ruta).resolve()
    dentro = archivo == dist or dist in archivo.parents
    return FileResponse(archivo if ruta and dentro and archivo.is_file() else dist / "index.html")
