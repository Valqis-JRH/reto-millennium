// CP-41 · Filtro Todos / Ya deben / Al día (REQ-009, CA-33) con los datos DP-041.
import { describe, expect, it } from "vitest";
import dp from "../../tests/datos/DP-041-filtro-situacion.json";
import { contarPorSituacion, filtrarContratos, Situacion, SITUACIONES } from "./filtros";

describe("filtro por situación de pago", () => {
  it("dado_la_lista_cuando_cuento_entonces_cada_opcion_tiene_su_cantidad", () => {
    expect(contarPorSituacion(dp.contratos)).toEqual(dp.esperado.conteo);
  });

  for (const e of dp.esperado.filtrar) {
    it(`dado_el_filtro_${e.filtro}_y_la_busqueda_${e.busqueda || "vacia"}_cuando_filtro_entonces_trae_${e.codigos.length}_en_orden`, () => {
      expect(filtrarContratos(dp.contratos, e.filtro as Situacion, e.busqueda).map((c) => c.codigo_cliente)).toEqual(e.codigos);
    });
  }

  it("dado_las_opciones_cuando_las_muestro_entonces_usan_nombres_cortos", () => {
    for (const s of SITUACIONES) expect(s.etiqueta).toBe(dp.etiquetas[s.id]);
  });
});
