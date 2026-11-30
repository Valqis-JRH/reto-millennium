"""T-10 · RF-06 · Agente: explica el caso y redacta el mensaje de la acción elegida (CP-07).
Las pruebas usan un cliente simulado: nunca llaman a la API real."""
import json
from types import SimpleNamespace as N

from backend import agente
from backend.main import detalle_contrato


class ClienteFalso:
    """Simula a Claude: primero pide herramientas, luego responde con JSON."""

    def __init__(self, final: dict, herramientas=("ver_contrato", "ver_uso_vehiculo")):
        self.final, self.pendientes, self.llamadas = final, list(herramientas), 0
        self.messages = self

    def create(self, **kw):
        self.llamadas += 1
        assert kw["tools"] and kw["system"]
        if self.pendientes:
            nombre = self.pendientes.pop(0)
            return N(content=[N(type="tool_use", id=f"t{self.llamadas}", name=nombre, input={})], stop_reason="tool_use")
        return N(content=[N(type="text", text=json.dumps(self.final, ensure_ascii=False))], stop_reason="end_turn")


BUENO = {"explicacion": "El contrato pagaba con algo de atraso y en las últimas dos semanas el vehículo trabajó 40 % menos de lo normal.",
         "mensaje": "Buenos días, le saludamos de Millennium. ¿Su vehículo tiene algún inconveniente? Estamos para ayudarle."}


def _caso(codigo="CLI99013"):
    d = detalle_contrato(codigo)
    accion = next(a for a in d["acciones"]["aplican"] if a["sugerida"])
    return d, accion


def test_dado_un_contrato_cuando_el_agente_responde_entonces_usa_herramientas_y_devuelve_explicacion_y_mensaje(cliente):
    d, accion = _caso()
    falso = ClienteFalso(BUENO)
    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=falso)
    assert r["origen"] == "agente"
    assert r["explicacion"] == BUENO["explicacion"] and r["mensaje"] == BUENO["mensaje"]
    assert r["herramientas"] == ["Resumen del contrato", "Uso del vehículo"]
    assert falso.llamadas == 3


def test_dado_un_mensaje_con_amenazas_cuando_el_agente_responde_entonces_se_usa_el_respaldo(cliente):
    d, accion = _caso()
    malo = dict(BUENO, mensaje="Si no paga iniciaremos acciones con su abogado y un proceso judicial.")
    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=ClienteFalso(malo))
    assert r["origen"] == "respaldo"
    assert "judicial" not in r["mensaje"].lower()


def test_dado_que_el_agente_no_termina_en_el_maximo_de_pasos_cuando_consulto_entonces_se_usa_el_respaldo(cliente):
    d, accion = _caso()
    infinito = ClienteFalso(BUENO, herramientas=["ver_contrato"] * 10)
    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=infinito)
    assert r["origen"] == "respaldo" and infinito.llamadas == agente.MAX_PASOS


def test_dado_que_la_api_falla_cuando_consulto_entonces_la_pantalla_recibe_el_respaldo(cliente):
    class Roto:
        class messages:
            @staticmethod
            def create(**kw):
                raise ConnectionError("sin conexión")
    d, accion = _caso()
    assert agente.asistir(d, accion, d["explicacion"]["texto"], cliente=Roto())["origen"] == "respaldo"


def test_dado_una_respuesta_del_agente_cuando_vuelvo_a_pedirla_entonces_no_se_consulta_otra_vez(cliente):
    d, accion = _caso()
    primero = ClienteFalso(BUENO)
    agente.asistir(d, accion, d["explicacion"]["texto"], cliente=primero)
    segundo = ClienteFalso(BUENO)
    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=segundo)
    assert r["origen"] == "agente" and segundo.llamadas == 0


def test_dado_el_asistente_apagado_cuando_pido_por_la_api_entonces_responde_con_respaldo_que_cumple_las_reglas(cliente):
    r = cliente.post("/api/contratos/CLI99017/asistente", json={}).json()
    assert r["origen"] == "respaldo" and r["mensaje"]
    assert not any(p in r["mensaje"].lower() for p in agente.PROHIBIDAS)
    assert "·" not in r["mensaje"] + r["explicacion"]


def test_dado_una_accion_que_no_aplica_cuando_pido_el_mensaje_entonces_se_rechaza(cliente):
    r = cliente.post("/api/contratos/CLI99017/asistente", json={"accion_id": "recordatorio_anticipado"})
    assert r.status_code == 422


def test_dado_una_accion_interna_cuando_pido_el_mensaje_entonces_es_una_nota_y_no_un_mensaje_al_titular(cliente):
    d = detalle_contrato("CLI99026")
    accion = next(a for a in d["acciones"]["aplican"] if a["id"] == "revisar_equipo_gps")
    r = agente.respaldo(d, accion, d["explicacion"]["texto"])
    assert r["mensaje"].startswith("Contrato CLI99026")


def test_dado_un_mensaje_aprobado_cuando_lo_guardo_entonces_queda_con_la_decision(cliente):
    sug = cliente.get("/api/contratos/CLI99017").json()["acciones"]["sugerida"]
    r = cliente.post("/api/contratos/CLI99017/accion", json={"decision": "aprobada", "accion_id": sug, "mensaje": "Texto revisado"})
    assert r.json()["decision"]["mensaje"] == "Texto revisado"


def test_dado_una_explicacion_tecnica_o_larga_cuando_la_reviso_entonces_se_rechaza():
    tecnica = {"explicacion": "El contrato CLI99013 tiene una probabilidad de atraso de 0,67.", "mensaje": "Hola"}
    larga = {"explicacion": "palabra " * 60, "mensaje": "Hola"}
    assert agente.revisar(tecnica)[0] is None and "técnicos" in agente.revisar(tecnica)[1]
    assert agente.revisar(larga)[0] is None and "largo" in agente.revisar(larga)[1]
    assert agente.revisar(BUENO)[0] is not None


def test_dado_una_primera_respuesta_tecnica_cuando_el_agente_la_corrige_entonces_se_muestra_la_corregida(cliente):
    class CorrigeUnaVez(ClienteFalso):
        def create(self, **kw):
            self.llamadas += 1
            if self.llamadas == 1:
                prohibida = sorted(agente.PROHIBIDAS)[0]
                return N(content=[N(type="text", text=json.dumps({"mensaje": f"Hola, {prohibida}."}, ensure_ascii=False))])
            assert "no se puede mostrar" in kw["messages"][-1]["content"]
            return N(content=[N(type="text", text=json.dumps(BUENO, ensure_ascii=False))])
    d, accion = _caso()
    r = agente.asistir(d, accion, d["explicacion"]["texto"], cliente=CorrigeUnaVez(BUENO, herramientas=()))
    assert r["origen"] == "agente" and r["mensaje"] == BUENO["mensaje"] and r["explicacion"] == BUENO["explicacion"]
