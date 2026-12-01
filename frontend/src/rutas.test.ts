// CP-27 · Rutas y títulos por pantalla (REQ-007, CA-21) con los datos DP-027.
import { describe, expect, it } from "vitest";
import dp from "../../tests/datos/DP-027-ux.json";
import roles from "../../tests/datos/DP-047-pantallas-por-rol.json";
import { leerRuta, menuActivo, menuPara, RolPantalla, rutaSegunRol, tituloDe, tituloPestana } from "./rutas";

describe("rutas", () => {
  for (const r of dp.rutas) {
    it(`dado_la_direccion_${r.hash || "vacia"}_cuando_la_leo_entonces_es_${r.vista}_con_titulo_${r.titulo}`, () => {
      const ruta = leerRuta(r.hash);
      expect(ruta.vista).toBe(r.vista);
      if (r.codigo && r.vista === "detalle") expect(ruta).toEqual({ vista: "detalle", codigo: r.codigo });
      if (r.vista === "cuota") expect(ruta).toEqual({ vista: "cuota", codigo: r.codigo, n: r.n });   // CP-53
      expect(tituloDe(ruta)).toBe(r.titulo);
    });
  }

  it("dado_una_pantalla_cuando_armo_el_titulo_de_la_pestana_entonces_incluye_la_pantalla_y_el_producto", () => {
    expect(tituloPestana({ vista: "reglas" })).toBe("Reglas de negocio | Millennium, prioridad de cobranza");
  });
});

// CP-47 · La pantalla de Reglas es solo para el jefe (REQ-004, CA-13) con los datos DP-047.
describe("pantallas por rol", () => {
  for (const c of roles.casos_ruta) {
    it(`dado_un_${c.rol}_cuando_abre_${c.hash.replace(/\W+/g, "_")}_entonces_ve_${c.vista}`, () => {
      expect(rutaSegunRol(leerRuta(c.hash), c.rol as RolPantalla).vista).toBe(c.vista);
    });
  }
  for (const rol of ["asesor", "jefe"] as RolPantalla[]) {
    it(`dado_un_${rol}_cuando_armo_el_menu_entonces_ve_solo_sus_pantallas`, () => {
      expect(menuPara(rol).map((m) => m.texto)).toEqual(roles.menu[rol]);
    });
  }
});

// CP-53 · «Cuotas por vencer» es la primera pantalla y cada detalle marca su lista en el menú (REQ-012).
describe("menú con cuotas", () => {
  it("dado_el_detalle_de_una_cuota_cuando_marco_el_menu_entonces_queda_activa_cuotas_por_vencer", () => {
    expect(menuActivo(leerRuta("#/cuota/CLI99016/49"))).toBe("#/");
    expect(menuActivo(leerRuta("#/contrato/CLI99001"))).toBe("#/contratos");
    expect(menuActivo(leerRuta("#/reglas"))).toBe("#/reglas");
  });
});
