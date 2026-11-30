// CP-18, CP-19, CP-20, CP-22 · Paginación de 10 en 10 (REQ-005, CA-16, CA-17) con los datos DP-018.
import { describe, expect, it } from "vitest";
import dp from "../../tests/datos/DP-018-paginacion.json";
import { paginar, POR_PAGINA } from "./paginacion";

const contratos = (n: number) => Array.from({ length: n }, (_, i) => `CLI99${String(i + 1).padStart(3, "0")}`);

describe("paginar", () => {
  it("dado_el_dato_DP-018_cuando_pagino_entonces_usa_10_por_pagina", () => {
    expect(POR_PAGINA).toBe(dp.por_pagina);
  });

  for (const e of dp.escenarios) {
    it(`dado_${e.nombre.replace(/[^a-zA-Z0-9áéíóúñ]+/g, "_")}_cuando_pido_la_pagina_${e.pagina}_entonces_muestra_lo_esperado`, () => {
      const r = paginar(contratos(e.total), e.pagina);
      expect(r.paginas).toBe(e.esperado.paginas);
      expect(r.desde).toBe(e.esperado.desde);
      expect(r.hasta).toBe(e.esperado.hasta);
      expect(r.items.length).toBe(e.esperado.cantidad);
    });
  }

  it("dado_una_lista_cuando_recorro_todas_las_paginas_entonces_veo_cada_contrato_una_sola_vez_y_en_orden", () => {
    const todos = contratos(27);
    const vistos = [1, 2, 3].flatMap((p) => paginar(todos, p).items);
    expect(vistos).toEqual(todos);
  });
});
