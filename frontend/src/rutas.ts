// Rutas de la app (REQ-007, RF-13; REQ-012, RF-16). Probadas con DP-027 y DP-047.
export type Ruta =
  | { vista: "cuotas" }
  | { vista: "cuota"; codigo: string; n: number }
  | { vista: "contratos" }
  | { vista: "detalle"; codigo: string }
  | { vista: "reglas" }
  | { vista: "no_encontrada" }
  | { vista: "sin_permiso" };

export type RolPantalla = "asesor" | "jefe";

const CODIGO_VALIDO = /^[A-Za-z0-9-]{1,20}$/;

export function leerRuta(hash: string): Ruta {
  const h = hash.replace(/^#\/?/, "");
  if (h === "") return { vista: "cuotas" };   // la vista principal desde la regla del 30 nov (REQ-012)
  if (h === "contratos") return { vista: "contratos" };
  if (h === "reglas") return { vista: "reglas" };
  if (h.startsWith("contrato/")) {
    const codigo = decodeURIComponent(h.slice(9));
    return CODIGO_VALIDO.test(codigo) ? { vista: "detalle", codigo } : { vista: "no_encontrada" };
  }
  if (h.startsWith("cuota/")) {
    const [codigo, n] = decodeURIComponent(h.slice(6)).split("/");
    return CODIGO_VALIDO.test(codigo ?? "") && /^\d{1,4}$/.test(n ?? "") ? { vista: "cuota", codigo, n: Number(n) } : { vista: "no_encontrada" };
  }
  return { vista: "no_encontrada" };
}

export function tituloDe(r: Ruta): string {
  switch (r.vista) {
    case "cuotas": return "Cuotas por vencer";
    case "cuota": return `Cuota ${r.n} de ${r.codigo}`;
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
  { href: "#/", texto: "Cuotas por vencer", soloJefe: false },
  { href: "#/contratos", texto: "Contratos por atender", soloJefe: false },
  { href: "#/reglas", texto: "Reglas de negocio", soloJefe: true },
];

export const menuPara = (rol: RolPantalla) => MENU.filter((m) => !m.soloJefe || rol === "jefe");

/** Qué opción del menú se marca en cada pantalla: el detalle va con su lista. */
export function menuActivo(r: Ruta): string {
  if (r.vista === "cuotas" || r.vista === "cuota") return "#/";
  if (r.vista === "contratos" || r.vista === "detalle") return "#/contratos";
  return r.vista === "reglas" || r.vista === "sin_permiso" ? "#/reglas" : "";
}
