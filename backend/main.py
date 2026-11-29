"""Servidor de la mesa de priorización de cobranzas."""
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import datos as D
from . import agente, decisiones
from . import reglas as R
from .config import FRONTEND_DIST, leer_json
from .explicacion import explicar
from .priorizacion import priorizar
from .sugerencias import evaluar_acciones, proximo_contacto, sugerir

app = FastAPI(title="Millennium: contratos por atender")

COLUMNAS_TABLA = ["codigo_cliente", "probabilidad", "ranking", "nivel", "ya_en_atraso", "max_dias_vencida",
                  "semanas_sin_senal", "senal_principal", "fuente_principal", "priorizado"]
UMBRAL_CAIDA_USO = 0.30   # indicador «vehículos que trabajan 30 % menos de lo normal»
VENCIDAS = ("vencida_impaga", "fraccionada_en_curso")


def _datos():
    return D.cargar()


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


def _linea_de_tiempo(cuotas: list[dict], corte: str) -> list[dict]:
    """Tres cuotas: la vencida (o la última pagada) y las dos siguientes por vencer."""
    pasadas = [c for c in cuotas if c["estado"] != "por_vencer"]
    vencidas = [c for c in pasadas if c["estado"] in VENCIDAS]
    ancla = vencidas[0] if vencidas else (pasadas[-1] if pasadas else None)
    puntos = []
    if ancla:
        en_mora = ancla["estado"] in VENCIDAS
        puntos.append({"n_cuota": ancla["n_cuota"], "fecha_esperada": ancla["fecha_esperada"],
                       "estado": "vencida" if en_mora else ancla["estado"],
                       "dias": _dias_desde(ancla["fecha_esperada"], corte) if en_mora else ancla.get("dias_atraso")})
    for c in [c for c in cuotas if c["estado"] == "por_vencer"][:3 - len(puntos)]:
        puntos.append({"n_cuota": c["n_cuota"], "fecha_esperada": c["fecha_esperada"], "estado": "por_vencer", "dias": None})
    return puntos


def _enriquecer(contrato: dict, cuotas: list[dict], corte: str) -> dict:
    return {**contrato, **_contexto_cuotas(cuotas, corte)}


@app.get("/api/estado")
def estado():
    d = _datos()
    return {"origen_datos": d.origen, "contratos": len(d.contratos), "reglas": leer_json("reglas.json")}


@app.get("/api/contratos")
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
    contratos = []
    for c in D.filas(tabla, COLUMNAS_TABLA):
        cli = c["codigo_cliente"]
        c = _enriquecer(c, cuotas.get(cli, []), corte)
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
    caida = sum(1 for rs in razones.values()
                if any(r["variable"] == "caida_uso" and (r["valor"] or 0) > UMBRAL_CAIDA_USO for r in rs))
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


@app.get("/api/contratos/{codigo}")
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
    acciones = evaluar_acciones(contrato, razones, leer_json("acciones.json"))
    contacto = proximo_contacto(datetime.fromisoformat(corte) + timedelta(days=1), reglas.get("contacto", {}))
    decision = decisiones.leer().get(codigo)
    return {
        "contrato": contrato,
        "total_contratos": len(d.contratos),
        "fecha_corte": corte,
        "umbral_dias_atraso": reglas["umbral_dias_atraso"],
        "linea_de_tiempo": _linea_de_tiempo(cuotas, corte),
        "explicacion": {"texto": explicar(contrato, razones), "origen": "respaldo"},
        "razones": razones,
        "acciones": acciones,
        "contacto": {"desde": contacto.isoformat(timespec="minutes"), **reglas.get("contacto", {})},
        "decision": decision,
        "estado_accion": decisiones.estado(decision, acciones["sugerida"]),
        "historial_atraso": cuotas,
        "uso_vehiculo": de(d.uso, "semana_inicio"),
    }


@app.get("/api/asistente/estado")
def estado_asistente():
    return agente.estado()


class PedidoAsistente(BaseModel):
    accion_id: str | None = None


@app.post("/api/contratos/{codigo}/asistente")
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


@app.post("/api/contratos/{codigo}/accion")
def decidir(codigo: str, cuerpo: Decision):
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
                                  acciones["sugerida"], cuerpo.nota, cuerpo.mensaje)
    return {"decision": registro, "estado_accion": decisiones.estado(registro, acciones["sugerida"])}


@app.get("/api/reglas")
def ver_reglas():
    return leer_json("reglas.json")


class CambioReglas(BaseModel):
    umbral_dias_atraso: int | None = None
    horizonte_dias: int | None = None
    pct_priorizado: float | None = None


@app.put("/api/reglas")
def cambiar_reglas(cuerpo: CambioReglas):
    try:
        return R.guardar({k: v for k, v in cuerpo.model_dump().items() if v is not None})
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/api/recalcular")
def recalcular():
    try:
        return R.recalcular()
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/acciones")
def ver_acciones():
    return leer_json("acciones.json")


class CambioAccion(BaseModel):
    id: str
    activa: bool


@app.put("/api/acciones")
def cambiar_acciones(cuerpo: list[CambioAccion]):
    try:
        return R.cambiar_acciones([c.model_dump() for c in cuerpo])
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# Pantallas ya compiladas (frontend/dist). Cualquier ruta que no sea /api devuelve la app.
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{ruta:path}", include_in_schema=False)
    def app_web(ruta: str):
        archivo = FRONTEND_DIST / ruta
        return FileResponse(archivo if ruta and archivo.is_file() else FRONTEND_DIST / "index.html")
