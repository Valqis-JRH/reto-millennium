// Rutas de la app (REQ-007, RF-13). Probadas con DP-027.
export type Ruta =
  | { vista: "contratos" }
  | { vista: "detalle"; codigo: string }
  | { vista: "reglas" }
  | { vista: "no_encontrada" }
  | { vista: "sin_permiso" };

export type RolPantalla = "asesor" | "jefe";

const CODIGO_VALIDO = /^[A-Za-z0-9-]{1,20}$/;

export function leerRuta(hash: string): Ruta {
  const h = hash.replace(/^#\/?/, "");
  if (h === "") return { vista: "contratos" };
  if (h === "reglas") return { vista: "reglas" };
  if (h.startsWith("contrato/")) {
    const codigo = decodeURIComponent(h.slice(9));
    return CODIGO_VALIDO.test(codigo) ? { vista: "detalle", codigo } : { vista: "no_encontrada" };
  }
  return { vista: "no_encontrada" };
}

export function tituloDe(r: Ruta): string {
  switch (r.vista) {
    case "contratos": return "Contratos por atender";
    case "reglas": return "Reglas de negocio";
    case "detalle": return `Contrato ${r.codigo}`;
    case "sin_permiso": return "Solo para el jefe de cobranzas";
    default: return "Página no encontrada";
  }
}

export const tituloPestana = (r: Ruta) => `${tituloDe(r)} | Millennium, prioridad de cobranza`;

/** La pantalla de Reglas es solo para el jefe (REQ-004, CA-13). El resto lo ven todos. */
export function rutaSegunRol(r: Ruta, rol: RolPantalla): Ruta {
  return r.vista === "reglas" && rol !== "jefe" ? { vista: "sin_permiso" } : r;
}

export const MENU: { href: string; texto: string; soloJefe: boolean }[] = [
  { href: "#/", texto: "Contratos por atender", soloJefe: false },
  { href: "#/reglas", texto: "Reglas de negocio", soloJefe: true },
];

export const menuPara = (rol: RolPantalla) => MENU.filter((m) => !m.soloJefe || rol === "jefe");
