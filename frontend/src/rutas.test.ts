// CP-27 · Rutas y títulos por pantalla (REQ-007, CA-21) con los datos DP-027.
import { describe, expect, it } from "vitest";
import dp from "../../tests/datos/DP-027-ux.json";
import { leerRuta, tituloDe, tituloPestana } from "./rutas";

describe("rutas", () => {
  for (const r of dp.rutas) {
    it(`dado_la_direccion_${r.hash || "vacia"}_cuando_la_leo_entonces_es_${r.vista}_con_titulo_${r.titulo}`, () => {
      const ruta = leerRuta(r.hash);
      expect(ruta.vista).toBe(r.vista);
      if (r.codigo) expect(ruta).toEqual({ vista: "detalle", codigo: r.codigo });
      expect(tituloDe(ruta)).toBe(r.titulo);
    });
  }

  it("dado_una_pantalla_cuando_armo_el_titulo_de_la_pestana_entonces_incluye_la_pantalla_y_el_producto", () => {
    expect(tituloPestana({ vista: "reglas" })).toBe("Reglas de negocio | Millennium, prioridad de cobranza");
  });
});
