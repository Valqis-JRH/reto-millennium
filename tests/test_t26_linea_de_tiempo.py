"""T-26 · RF-05, RN-03, RN-04 · Línea de tiempo con todas las cuotas vencidas y pagos parciales (REQ-010, CA-05).
Solo cuotas sintéticas."""
from backend.main import _linea_de_tiempo

CORTE = "2026-11-01"


def _c(n, fecha, estado, dias=None):
    return {"n_cuota": n, "fecha_esperada": fecha, "estado": estado, "dias_atraso": dias}


POR_VENCER = [_c(40, "2026-11-02", "por_vencer"), _c(41, "2026-11-09", "por_vencer"), _c(42, "2026-11-16", "por_vencer")]


def test_dado_dos_cuotas_pagadas_en_parte_cuando_armo_la_linea_entonces_aparecen_las_dos_y_dos_por_vencer():
    # CP-43 (el caso del 30 nov: se veía la cuota 38 y no la 39)
    cuotas = [_c(37, "2026-10-12", "pagada", 0), _c(38, "2026-10-19", "fraccionada_en_curso"),
              _c(39, "2026-10-26", "fraccionada_en_curso")] + POR_VENCER
    linea = _linea_de_tiempo(cuotas, CORTE)
    assert [p["n_cuota"] for p in linea] == [38, 39, 40, 41]
    assert [p["dias"] for p in linea[:2]] == [13, 6]
    assert all(p["parcial"] for p in linea[:2])


def test_dado_cinco_cuotas_vencidas_cuando_armo_la_linea_entonces_resume_las_del_medio():
    # CP-43
    vencidas = [_c(30 + i, f"2026-09-{10 + 7 * i:02d}", "vencida_impaga") for i in range(3)]
    vencidas += [_c(33, "2026-10-01", "vencida_impaga"), _c(34, "2026-10-08", "vencida_impaga")]
    linea = _linea_de_tiempo(vencidas + POR_VENCER, CORTE)
    assert [p["estado"] for p in linea] == ["vencida", "resumen", "vencida", "por_vencer", "por_vencer"]
    assert linea[0]["n_cuota"] == 30 and linea[2]["n_cuota"] == 34 and linea[1]["mas"] == 3
    assert linea[0]["parcial"] is False


def test_dado_un_contrato_al_dia_cuando_armo_la_linea_entonces_muestra_la_ultima_pagada_y_dos_por_vencer():
    # CP-43
    cuotas = [_c(38, "2026-10-19", "pagada", 0), _c(39, "2026-10-26", "pagada", 2)] + POR_VENCER
    linea = _linea_de_tiempo(cuotas, CORTE)
    assert [(p["n_cuota"], p["estado"]) for p in linea] == [(39, "pagada"), (40, "por_vencer"), (41, "por_vencer")]


def test_dado_una_refinanciada_conocida_cuando_armo_la_linea_entonces_no_cuenta_como_vencida():
    # CP-43 (RN-03)
    cuotas = [_c(38, "2026-10-12", "refinanciada"), _c(39, "2026-10-19", "pagada", 1)] + POR_VENCER
    assert [p["estado"] for p in _linea_de_tiempo(cuotas, CORTE)] == ["pagada", "por_vencer", "por_vencer"]
