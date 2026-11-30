"""T-06 · RNF-04 · Esqueleto del servidor: carga los datos de demostración y la configuración (CP-35)."""


def test_dado_datos_sinteticos_cuando_consulto_estado_entonces_responde_con_origen_y_reglas(cliente):
    # CP-35
    r = cliente.get("/api/estado")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["origen_datos"] == "sintetico"
    assert cuerpo["contratos"] == 30
    assert cuerpo["reglas"]["umbral_dias_atraso"] == 7


def test_dado_el_catalogo_cuando_consulto_acciones_entonces_cada_accion_tiene_id_nombre_y_estado(cliente):
    # CP-35
    acciones = cliente.get("/api/acciones").json()
    assert acciones and all({"id", "nombre", "activa"} <= set(a) for a in acciones)
