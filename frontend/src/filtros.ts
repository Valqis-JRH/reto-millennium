// Filtro de la lista por situación de pago (REQ-009, RF-15). Probado con DP-041.
export type Situacion = "todos" | "ya_deben" | "al_dia";

export const SITUACIONES: { id: Situacion; etiqueta: string; ayuda: string }[] = [
  { id: "todos", etiqueta: "Todos", ayuda: "Todos los contratos" },
  { id: "ya_deben", etiqueta: "Ya deben", ayuda: "Tienen una cuota vencida sin pagar: toca cobrar" },
  { id: "al_dia", etiqueta: "Al día", ayuda: "Sin cuotas vencidas: toca prevenir" },
];

interface ConSituacion { codigo_cliente: string; ya_en_atraso: boolean }

export function cumple<T extends ConSituacion>(c: T, s: Situacion): boolean {
  return s === "todos" || (s === "ya_deben" ? c.ya_en_atraso : !c.ya_en_atraso);
}

export function contarPorSituacion<T extends ConSituacion>(lista: T[]): Record<Situacion, number> {
  const ya = lista.filter((c) => c.ya_en_atraso).length;
  return { todos: lista.length, ya_deben: ya, al_dia: lista.length - ya };
}

/** Aplica el filtro y la búsqueda por código, sin cambiar el orden. */
export function filtrarContratos<T extends ConSituacion>(lista: T[], s: Situacion, busqueda: string): T[] {
  const q = busqueda.trim().toUpperCase();
  return lista.filter((c) => cumple(c, s) && (!q || c.codigo_cliente.toUpperCase().includes(q)));
}
