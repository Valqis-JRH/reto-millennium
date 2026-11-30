// Rutas de la app (REQ-007, RF-13). Probadas con DP-027.
export type Ruta =
  | { vista: "contratos" }
  | { vista: "detalle"; codigo: string }
  | { vista: "reglas" }
  | { vista: "no_encontrada" };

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
    default: return "Página no encontrada";
  }
}

export const tituloPestana = (r: Ruta) => `${tituloDe(r)} | Millennium, prioridad de cobranza`;
