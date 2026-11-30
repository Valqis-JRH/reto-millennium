// Paginación de la lista de contratos (REQ-005, RF-11): una sola función, probada con DP-018.
export const POR_PAGINA = 10;

export interface Pagina<T> {
  items: T[];
  pagina: number;   // página real, ya ajustada al rango válido
  paginas: number;  // total de páginas (mínimo 1)
  desde: number;    // posición del primer contrato visible (0 si no hay)
  hasta: number;    // posición del último contrato visible (0 si no hay)
}

export function paginar<T>(lista: T[], pedida: number, porPagina = POR_PAGINA): Pagina<T> {
  const paginas = Math.max(1, Math.ceil(lista.length / porPagina));
  const pagina = Math.min(Math.max(1, Math.floor(pedida) || 1), paginas);
  const inicio = (pagina - 1) * porPagina;
  const items = lista.slice(inicio, inicio + porPagina);
  return { items, pagina, paginas, desde: items.length ? inicio + 1 : 0, hasta: inicio + items.length };
}
