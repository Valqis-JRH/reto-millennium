// Textos de las pantallas (REQ-007, RF-13). Funciones puras, probadas con DP-027.
import { CampoRegla, Decision, diaMes, fecha, hora, MESES, MESES_LARGOS, OrigenDatos, pct, sumarDias } from "./api";

/** «2 al 15 de noviembre» o «28 de noviembre al 11 de diciembre» (largo); «2 al 15 nov» (corto). */
export function periodo(corte: string, horizonte: number, largo: boolean): string {
  const desde = sumarDias(corte, 1), hasta = sumarDias(corte, horizonte);
  const mes = (f: Date) => (largo ? MESES_LARGOS : MESES)[f.getMonth()];
  const unir = largo ? " de " : " ";
  return desde.getMonth() === hasta.getMonth()
    ? `${desde.getDate()} al ${hasta.getDate()}${unir}${mes(hasta)}`
    : `${desde.getDate()}${unir}${mes(desde)} al ${hasta.getDate()}${unir}${mes(hasta)}`;
}

export const frasePeriodo = (corte: string, horizonte: number) =>
  `Cada contrato tiene cuotas que vencen del ${periodo(corte, horizonte, true)}.`;

/** Confirmación de una decisión: cuándo quedó registrada y, si se aprobó, que no se envía nada solo. */
export function textoRegistro(d: Pick<Decision, "decision" | "fecha">): string {
  const cuando = `El ${diaMes(d.fecha)} a las ${hora(d.fecha)}.`;
  return d.decision === "aprobada"
    ? `${cuando} Aprobar no envía nada al titular: el mensaje se envía por el canal habitual de cobranzas.`
    : cuando;
}

export const insigniaDatos = (o: OrigenDatos) => (o === "modelo" ? "Datos: modelo" : "Datos: demostración");
export const insigniaAsistente = (modo: "agente" | "respaldo") => (modo === "agente" ? "Asistente: IA" : "Asistente: respaldo, sin IA");

/** Rango permitido de un valor de las reglas, para mostrarlo junto a sus botones. */
export function rangoTexto(campo: CampoRegla, [min, max]: number[]): string {
  return campo === "pct_priorizado" ? `Permitido: de ${pct(min)} a ${pct(max)}` : `Permitido: de ${min} a ${max} días`;
}

const DIAS_CORTOS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
/** Vencimiento de una cuota en la lista: «mié 4 nov» (REQ-012, CP-53). */
export const venceCorto = (iso: string) => { const f = fecha(iso); return `${DIAS_CORTOS[f.getDay()]} ${f.getDate()} ${MESES[f.getMonth()]}`; };
