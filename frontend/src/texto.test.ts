// CP-28, CP-30, CP-31, CP-32 · Textos de las pantallas (REQ-007, CA-22, CA-24, CA-25, CA-26) con los datos DP-027.
import { describe, expect, it } from "vitest";
import dp from "../../tests/datos/DP-027-ux.json";
import { CampoRegla, OrigenDatos, pct } from "./api";
import { frasePeriodo, insigniaAsistente, insigniaDatos, periodo, rangoTexto, textoRegistro, venceCorto } from "./texto";

const legible = (s: string) => s.replace(/\u00A0/g, " ");

describe("porcentajes", () => {
  for (const p of dp.porcentajes) {
    it(`dado_${p.valor}_cuando_lo_muestro_entonces_se_lee_${p.texto.replace(/\W+/g, "_")}_con_espacio_que_no_se_corta`, () => {
      expect(legible(pct(p.valor))).toBe(p.texto);
      expect(pct(p.valor)).toContain("\u00A0%");
    });
  }
});

describe("periodo", () => {
  for (const p of dp.periodos) {
    it(`dado_el_corte_${p.corte}_cuando_armo_el_periodo_entonces_dice_del_${p.largo.replace(/\W+/g, "_")}`, () => {
      expect(periodo(p.corte, p.horizonte, true)).toBe(p.largo);
      expect(frasePeriodo(p.corte, p.horizonte)).toBe(p.frase);
      expect(frasePeriodo(p.corte, p.horizonte)).not.toContain("entre el");
    });
  }
});

describe("confirmación de la decisión", () => {
  it("dado_una_aprobacion_cuando_se_registra_entonces_dice_fecha_hora_y_que_no_se_envia_nada", () => {
    expect(textoRegistro({ decision: "aprobada", fecha: dp.decision.fecha })).toBe(dp.decision.aprobada);
  });
  it("dado_un_descarte_cuando_se_registra_entonces_solo_dice_fecha_y_hora", () => {
    expect(textoRegistro({ decision: "descartada", fecha: dp.decision.fecha })).toBe(dp.decision.descartada);
  });
});

describe("insignias de la cabecera", () => {
  for (const i of dp.insignias.datos) {
    it(`dado_datos_${i.origen}_cuando_armo_la_insignia_entonces_dice_${i.texto.replace(/\W+/g, "_")}`, () => {
      expect(insigniaDatos(i.origen as OrigenDatos)).toBe(i.texto);
    });
  }
  for (const i of dp.insignias.asistente) {
    it(`dado_el_asistente_en_modo_${i.modo}_cuando_armo_la_insignia_entonces_dice_${i.texto.replace(/\W+/g, "_")}`, () => {
      expect(insigniaAsistente(i.modo as "agente" | "respaldo")).toBe(i.texto);
    });
  }
});

describe("límites de las reglas", () => {
  for (const l of dp.limites) {
    it(`dado_los_limites_de_${l.campo}_cuando_los_muestro_entonces_dice_${l.texto.replace(/\W+/g, "_")}`, () => {
      expect(legible(rangoTexto(l.campo as CampoRegla, l.limites))).toBe(l.texto);
    });
  }
});

// CP-53 · Fecha de vencimiento de cada cuota en la lista (REQ-012).
describe("vencimiento de la cuota", () => {
  for (const v of dp.vencimientos) {
    it(`dado_${v.iso}_cuando_lo_muestro_entonces_se_lee_${v.texto.replace(/\W+/g, "_")}`, () => {
      expect(venceCorto(v.iso)).toBe(v.texto);
    });
  }
});
