"""T-09 · RF-05 · Detalle del contrato."""

PROHIBIDAS = {"lat", "lng", "latitude", "longitude", "address", "direccion", "posicion", "positions"}


def test_dado_un_contrato_priorizado_cuando_abro_el_detalle_entonces_trae_razones_historial_y_uso(cliente):
    # CP-37 (desde REQ-008 el modelo da 1 o 2 razones y solo se muestran en los priorizados)
    cuerpo = cliente.get("/api/contratos/CLI99017").json()
    assert 1 <= len(cuerpo["razones"]) <= 2
    assert all(r["texto"] and r["fuente"] in ("Pagos", "Vehículo") for r in cuerpo["razones"])
    assert [r["orden"] for r in cuerpo["razones"]] == sorted(r["orden"] for r in cuerpo["razones"])
    assert cuerpo["historial_atraso"] and cuerpo["uso_vehiculo"]


def test_dado_semanas_sin_senal_cuando_abro_el_detalle_entonces_se_marcan_y_no_son_cero_km(cliente):
    # CP-06
    uso = cliente.get("/api/contratos/CLI99026").json()["uso_vehiculo"]
    sin_senal = [u for u in uso if u["sin_senal"]]
    assert sin_senal
    assert all(u["horas_movimiento"] is None and u["km"] is None for u in sin_senal)


def test_dado_cualquier_contrato_cuando_abro_el_detalle_entonces_no_hay_ubicaciones(cliente):
    # CP-08
    cuerpo = cliente.get("/api/contratos/CLI99013").json()
    claves = set(cuerpo["contrato"])
    for bloque in ("razones", "historial_atraso", "uso_vehiculo"):
        for fila in cuerpo[bloque]:
            claves |= set(fila)
    assert not claves & PROHIBIDAS


def test_dado_un_codigo_inexistente_cuando_abro_el_detalle_entonces_responde_404(cliente):
    assert cliente.get("/api/contratos/CLI00000").status_code == 404
