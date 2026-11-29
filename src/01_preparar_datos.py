"""Paso 1. Lee el Excel de Millennium, lo valida y deja listo:
   data/procesado/cuotas.csv  y  data/codigos.txt (codigos de unidad para la API)."""
from comun import RAIZ, CUOTAS_CSV, leer_excel

d = leer_excel()
assert d.cli.nunique() == d.unid.nunique(), "un contrato debe tener un solo vehiculo"
CUOTAS_CSV.parent.mkdir(parents=True, exist_ok=True)
d.to_csv(CUOTAS_CSV, index=False)
codigos = sorted(d.unid.unique())
(RAIZ / "data/codigos.txt").write_text("\n".join(codigos) + "\n")
print(f"filas={len(d)} contratos={d.cli.nunique()} unidades={len(codigos)}")
print(f"vencimientos {d.esp.min().date()} a {d.esp.max().date()}")
print(d.com.fillna("(sin comentario)").value_counts().to_string())
