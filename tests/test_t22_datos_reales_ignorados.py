"""RN-09, RNF-02 · Los archivos del modelo real con datos de contratos no se suben al repositorio (CP-26)."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
# El CSV de entrega (prediccion_1nov.csv) sí se versiona: lo pide el reto con códigos anonimizados.
PROTEGIDOS = ["contratos_1nov.csv", "razones_1nov.csv", "historial_cuotas_1nov.csv", "uso_vehiculo_1nov.csv"]


def test_dado_el_modelo_real_cuando_genera_sus_archivos_entonces_los_que_traen_datos_de_contratos_estan_en_gitignore():
    # CP-26
    reglas = {l.strip() for l in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()}
    faltan = [n for n in PROTEGIDOS if f"salidas/{n}" not in reglas]
    assert not faltan, f"Faltan en .gitignore: {faltan}"


def test_dado_el_gitignore_cuando_lo_reviso_entonces_data_y_env_siguen_ignorados():
    # CP-26
    reglas = {l.strip() for l in (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()}
    assert "data/" in reglas and ".env" in reglas
