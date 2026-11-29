"""T-06 · Esqueleto del servidor: carga datos y configuración."""


def test_dado_datos_sinteticos_cuando_consulto_estado_entonces_responde_con_origen_y_reglas(cliente):
    r = cliente.get("/api/estado")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["origen_datos"] == "sintetico"
    assert cuerpo["contratos"] == 30
    assert cuerpo["reglas"]["umbral_dias_atraso"] == 7


def test_dado_el_catalogo_cuando_consulto_acciones_entonces_cada_accion_tiene_id_nombre_y_estado(cliente):
    acciones = cliente.get("/api/acciones").json()
    assert acciones and all({"id", "nombre", "activa"} <= set(a) for a in acciones)
