// Insignia de origen del texto del asistente (REQ-006, RF-12). Se prueba con DP-023.
export type OrigenTexto = "agente" | "respaldo";

export function etiquetaOrigen(origen: OrigenTexto): { texto: string; clase: string } {
  return origen === "agente"
    ? { texto: "Asistente de IA", clase: "chip chip-azul" }
    : { texto: "Respaldo, sin IA", clase: "chip chip-gris" };
}
