// CP-23 · Insignia de origen (REQ-006, CA-18) con los datos DP-023.
import { describe, expect, it } from "vitest";
import dp from "../../tests/datos/DP-023-transparencia.json";
import { etiquetaOrigen, OrigenTexto } from "./origen";

describe("etiquetaOrigen", () => {
  for (const e of dp.origenes) {
    it(`dado_el_origen_${e.origen}_cuando_armo_la_insignia_entonces_dice_${e.esperado.replace(/\W+/g, "_")}`, () => {
      expect(etiquetaOrigen(e.origen as OrigenTexto).texto).toBe(e.esperado);
    });
  }

  it("dado_el_respaldo_cuando_armo_la_insignia_entonces_no_se_ve_igual_que_la_del_agente", () => {
    expect(etiquetaOrigen("respaldo").clase).not.toBe(etiquetaOrigen("agente").clase);
  });
});
