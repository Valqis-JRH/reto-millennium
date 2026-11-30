"""T-19 · RF-10 · Acceso por usuario, roles y trazabilidad (REQ-004, HU-004, CA-10..CA-14).
Solo datos de demostración y usuarios ficticios (DP-010)."""
import base64
import json
import os
import threading
import time
from pathlib import Path

import pytest

from tests.conftest import _cliente

CONTRATO = "CLI99017"


def _estado(nombre):
    return Path(os.environ["ESTADO_DIR"]) / nombre


def _lineas(nombre):
    return [json.loads(x) for x in _estado(nombre).read_text(encoding="utf-8").splitlines() if x]


def _aprobar_sugerida(c, codigo=CONTRATO):
    sug = c.get(f"/api/contratos/{codigo}").json()["acciones"]["sugerida"]
    return c.post(f"/api/contratos/{codigo}/accion", json={"decision": "aprobada", "accion_id": sug})


# ---------------- Entrada ----------------

RUTAS = [("get", "/api/estado"), ("get", "/api/contratos"), ("get", f"/api/contratos/{CONTRATO}"),
         ("get", "/api/reglas"), ("get", "/api/acciones"), ("get", "/api/asistente/estado"),
         ("get", "/api/sesion"), ("post", f"/api/contratos/{CONTRATO}/asistente"),
         ("post", f"/api/contratos/{CONTRATO}/accion"), ("put", "/api/reglas"),
         ("post", "/api/recalcular"), ("put", "/api/acciones")]


@pytest.mark.parametrize("metodo,ruta", RUTAS)
def test_dado_alguien_sin_sesion_cuando_pide_cualquier_ruta_entonces_recibe_401(cliente_anonimo, metodo, ruta):
    # CP-10
    r = getattr(cliente_anonimo, metodo)(ruta, **({} if metodo == "get" else {"json": {}}))
    assert r.status_code == 401


def test_dado_alguien_sin_sesion_cuando_abre_la_pagina_entonces_recibe_la_pantalla_de_ingreso(cliente_anonimo):
    # CP-10
    assert cliente_anonimo.get("/").status_code == 200


def test_dado_usuario_y_clave_correctos_cuando_ingresa_entonces_recibe_su_nombre_y_rol(servidor):
    # CP-11
    c = _cliente(servidor)
    r = c.post("/api/sesion", json={"usuario": "Asesora1", "clave": "clave-asesora"})   # el usuario no distingue mayúsculas
    assert r.status_code == 200
    assert r.json() == {"usuario": "asesora1", "nombre": "Asesora Uno", "rol": "asesor"}
    assert c.get("/api/sesion").json()["nombre"] == "Asesora Uno"
    assert "clave" not in r.text


def test_dado_el_ingreso_cuando_se_crea_la_sesion_entonces_la_cookie_no_se_lee_desde_javascript(servidor):
    # CP-11
    r = _cliente(servidor).post("/api/sesion", json={"usuario": "jefa1", "clave": "clave-jefa"})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_dado_una_sesion_cuando_cierra_sesion_entonces_vuelve_a_pedir_ingreso(cliente_asesor):
    # CP-11
    assert cliente_asesor.get("/api/contratos").status_code == 200
    assert cliente_asesor.delete("/api/sesion").status_code == 200
    assert cliente_asesor.get("/api/contratos").status_code == 401


@pytest.mark.parametrize("usuario,clave", [("asesora1", "mala"), ("no-existe", "clave-asesora"), ("", ""), ("asesora1", "")])
def test_dado_datos_incorrectos_cuando_ingresa_entonces_recibe_el_mismo_error_sin_pistas(servidor, usuario, clave):
    # CP-12
    r = _cliente(servidor).post("/api/sesion", json={"usuario": usuario, "clave": clave})
    assert r.status_code == 401 and r.json()["detail"] == "Usuario o clave incorrectos"


def test_dado_cinco_fallos_seguidos_cuando_vuelve_a_intentar_entonces_se_bloquea_aunque_la_clave_sea_correcta(servidor):
    # CP-12
    c = _cliente(servidor)
    for _ in range(5):
        assert c.post("/api/sesion", json={"usuario": "asesora1", "clave": "mala"}).status_code == 401
    r = c.post("/api/sesion", json={"usuario": "asesora1", "clave": "clave-asesora"})
    assert r.status_code == 429
    # el bloqueo es por usuario: otra persona puede entrar
    assert c.post("/api/sesion", json={"usuario": "asesor2", "clave": "clave-asesor2"}).status_code == 200


def test_dado_que_no_hay_usuarios_configurados_cuando_ingresa_entonces_se_explica_que_falta_configurar(servidor, monkeypatch):
    # CP-13
    monkeypatch.setenv("USUARIOS", "")
    monkeypatch.setattr("backend.config.RAIZ", Path("/no-existe"))   # sin .env que lo complete
    r = _cliente(servidor).post("/api/sesion", json={"usuario": "jefa1", "clave": "clave-jefa"})
    assert r.status_code == 503 and "USUARIOS" in r.json()["detail"]


def test_dado_una_entrada_mal_escrita_en_usuarios_cuando_se_leen_entonces_se_ignora(monkeypatch):
    # CP-13
    from backend import auth
    monkeypatch.setenv("USUARIOS", "solo-dos:partes;ok:clave:asesor:Nombre Bueno;rol:clave:invitado:Nombre;;")
    assert list(auth.usuarios()) == ["ok"]


def test_dado_un_token_alterado_cuando_pide_datos_entonces_recibe_401(servidor, cliente_asesor):
    # CP-14
    token = cliente_asesor.cookies.get("sesion")
    cuerpo, firma = token.split(".")
    falso = base64.urlsafe_b64encode(json.dumps({"u": "jefa1", "exp": 9999999999}).encode()).decode().rstrip("=")
    c = _cliente(servidor)
    for malo in (f"{falso}.{firma}", f"{cuerpo}.firma-falsa", "basura", ""):
        c.cookies.clear()
        c.cookies.set("sesion", malo)
        assert c.get("/api/contratos").status_code == 401


def test_dado_un_token_vencido_cuando_pide_datos_entonces_recibe_401(servidor, monkeypatch):
    # CP-14
    from backend import auth
    c = _cliente(servidor, "asesora1", "clave-asesora")
    ahora = time.time()
    monkeypatch.setattr(auth.time, "time", lambda: ahora + auth.DURACION_SESION + 5)
    assert c.get("/api/contratos").status_code == 401


def test_dado_un_usuario_retirado_cuando_usa_su_sesion_anterior_entonces_pierde_el_acceso(servidor, monkeypatch):
    # CP-14
    c = _cliente(servidor, "asesora1", "clave-asesora")
    monkeypatch.setenv("USUARIOS", "jefa1:clave-jefa:jefe:Jefa de Cobranzas")
    assert c.get("/api/contratos").status_code == 401


# ---------------- Roles ----------------

def test_dado_un_asesor_cuando_intenta_cambiar_las_reglas_entonces_recibe_403_y_nada_cambia(cliente_asesor):
    # CP-15
    antes = cliente_asesor.get("/api/reglas").json()["pct_priorizado"]
    assert cliente_asesor.put("/api/reglas", json={"pct_priorizado": 0.3}).status_code == 403
    assert cliente_asesor.put("/api/acciones", json=[{"id": "mensaje_whatsapp", "activa": False}]).status_code == 403
    assert cliente_asesor.post("/api/recalcular").status_code == 403
    assert cliente_asesor.get("/api/reglas").json()["pct_priorizado"] == antes
    assert not _estado("historial_reglas.json").exists()


def test_dado_un_asesor_cuando_revisa_reglas_y_acciones_entonces_puede_verlas(cliente_asesor):
    # CP-15
    assert cliente_asesor.get("/api/reglas").status_code == 200
    assert cliente_asesor.get("/api/acciones").status_code == 200


def test_dado_un_asesor_cuando_aprueba_una_accion_entonces_puede(cliente_asesor):
    # CP-15
    assert _aprobar_sugerida(cliente_asesor).status_code == 200


def test_dado_el_jefe_cuando_cambia_las_reglas_entonces_puede(cliente):
    # CP-15
    assert cliente.put("/api/reglas", json={"pct_priorizado": 0.3}).status_code == 200


# ---------------- Quién decidió ----------------

def test_dado_un_asesor_cuando_aprueba_entonces_la_decision_guarda_quien_la_tomo(cliente_asesor):
    # CP-16
    r = _aprobar_sugerida(cliente_asesor)
    assert r.json()["decision"]["gestor"] == "asesora1" and r.json()["decision"]["gestor_nombre"] == "Asesora Uno"
    detalle = cliente_asesor.get(f"/api/contratos/{CONTRATO}").json()
    assert detalle["decision"]["gestor_nombre"] == "Asesora Uno"


def test_dado_dos_decisiones_sobre_el_mismo_contrato_cuando_se_revisa_el_historial_entonces_estan_las_dos(servidor):
    # CP-16
    a = _cliente(servidor, "asesora1", "clave-asesora")
    b = _cliente(servidor, "asesor2", "clave-asesor2")
    assert _aprobar_sugerida(a).status_code == 200
    assert b.post(f"/api/contratos/{CONTRATO}/accion", json={"decision": "descartada", "nota": "ya pagó"}).status_code == 200
    historial = _lineas("decisiones_historial.jsonl")
    assert [h["gestor"] for h in historial] == ["asesora1", "asesor2"]
    assert [h["decision"] for h in historial] == ["aprobada", "descartada"]
    assert all(h["codigo_cliente"] == CONTRATO and h["fecha"] for h in historial)
    vigente = json.loads(_estado("decisiones.json").read_text(encoding="utf-8"))[CONTRATO]
    assert vigente["decision"] == "descartada" and vigente["gestor"] == "asesor2"


def test_dado_el_jefe_cuando_cambia_reglas_y_acciones_entonces_el_historial_dice_quien(cliente):
    # CP-16
    cliente.put("/api/reglas", json={"pct_priorizado": 0.3})
    cliente.put("/api/acciones", json=[{"id": "mensaje_whatsapp", "activa": False}])
    historial = json.loads(_estado("historial_reglas.json").read_text(encoding="utf-8"))
    assert [h["tipo"] for h in historial] == ["reglas", "acciones"]
    assert all(h["gestor"] == "jefa1" and h["gestor_nombre"] == "Jefa de Cobranzas" for h in historial)
    assert historial[0]["antes"]["pct_priorizado"] != historial[0]["despues"]["pct_priorizado"]
    assert historial[1]["cambios"] == [{"id": "mensaje_whatsapp", "activa": False}]


# ---------------- Archivos sin pisarse ----------------

def test_dado_muchas_decisiones_a_la_vez_cuando_se_guardan_entonces_no_se_pierde_ninguna(servidor):
    # CP-17
    from backend import decisiones
    codigos = [f"CLI9{n:04d}" for n in range(60)]
    hilos = [threading.Thread(target=decisiones.guardar, args=(c, "descartada", None, None, "prueba", "", {"usuario": "t", "nombre": "T"}))
             for c in codigos]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert set(decisiones.leer()) == set(codigos)
    assert len(_lineas("decisiones_historial.jsonl")) == len(codigos)


def test_dado_un_fallo_al_guardar_cuando_se_escribe_un_archivo_entonces_el_anterior_queda_intacto(tmp_path):
    # CP-17
    from backend import archivos
    ruta = tmp_path / "datos.json"
    archivos.escribir_json(ruta, {"v": 1})
    with pytest.raises(TypeError):
        archivos.escribir_json(ruta, {"v": object()})
    assert json.loads(ruta.read_text(encoding="utf-8")) == {"v": 1}
    assert [p.name for p in tmp_path.iterdir()] == ["datos.json"]       # sin archivos temporales sobrantes
