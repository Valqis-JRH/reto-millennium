// Tipos y llamadas al servidor. Siguen el contrato de docs/04-plan.md (secciones 4 y 5).

export type Nivel = "alto" | "medio" | "bajo";
export type EstadoAccion = "pendiente" | "aprobada" | "cambiada" | "sin_accion";
export type Sentido = "sube" | "baja" | "neutral";

export interface AccionRef { id: string; nombre: string; nombre_corto: string }

export interface ContratoFila {
  codigo_cliente: string;
  probabilidad: number;
  ranking: number;
  nivel: Nivel;
  ya_en_atraso: boolean;
  max_dias_vencida: number;
  semanas_sin_senal: number;
  senal_principal: string;
  fuente_principal: "Pagos" | "Vehículo" | null;   // null en los no priorizados (REQ-008)
  priorizado: boolean;
  accion_sugerida: AccionRef | null;
  estado_accion: EstadoAccion;
  proxima_cuota: { n_cuota: number; fecha_esperada: string } | null;
  en_gestion?: boolean;   // en mora: no está en la predicción por cuota (REQ-012)
}

export interface ListaContratos {
  fecha_corte: string;
  umbral_dias_atraso: number;
  horizonte_dias: number;
  pct_priorizado: number;
  total: number;
  priorizados: number;
  resumen: { priorizados_en_atraso: number; priorizados_al_dia: number; caida_uso_mayor_30: number };
  origen_datos: "modelo" | "sintetico";
  contratos: ContratoFila[];
}

export interface Razon { orden: number; fuente: "Pagos" | "Vehículo"; sentido: Sentido; variable: string; valor: number | null; texto: string }
export interface Cuota { n_cuota: number; fecha_esperada: string; dias_atraso: number | null; estado: string }
export interface SemanaUso { semana_inicio: string; horas_movimiento: number | null; km: number | null; viajes: number | null; sin_senal: boolean }
export interface PuntoLinea {
  n_cuota: number | null; fecha_esperada: string | null; estado: "vencida" | "pagada" | "por_vencer" | "resumen" | string; dias: number | null;
  parcial?: boolean; mas?: number;
  probabilidad?: number; nivel?: Nivel; actual?: boolean;   // solo en el detalle de una cuota (REQ-012)
}

export interface AccionBase {
  id: string; nombre: string; nombre_corto: string; boton: string; origen: "base" | "propuesta";
  canal: string; contacta_cliente: boolean; requiere_aprobacion: boolean; nota: string | null;
}
export interface AccionAplica extends AccionBase { sugerida: boolean; por_que: string }
export interface AccionNoAplica extends AccionBase { motivo: string }

export interface Decision {
  decision: "aprobada" | "descartada"; accion_id: string | null; sugerida: string | null; nota: string; mensaje?: string; fecha: string;
  gestor?: string | null; gestor_nombre?: string | null;
}
export type Rol = "asesor" | "jefe";
export type OrigenDatos = "sintetico" | "modelo";
export interface Sesion { usuario: string; nombre: string; rol: Rol }
export interface Asistente { accion_id: string; explicacion: string; mensaje: string; herramientas: string[]; origen: "agente" | "respaldo" }

export interface Detalle {
  contrato: ContratoFila & { cuota_vencida: { n_cuota: number; fecha_esperada: string; dias: number } | null; cuotas_por_vencer: number[] };
  total_contratos: number;
  fecha_corte: string;
  umbral_dias_atraso: number;
  linea_de_tiempo: PuntoLinea[];
  // Frases del modelo tal cual (REQ-008). Solo los priorizados muestran el «por qué»; los demás, un aviso.
  explicacion: { texto: string; origen: "modelo"; mostrar: boolean; frases: { texto: string; fuente: "Pagos" | "Vehículo" }[]; aviso: string | null };
  razones: Razon[];
  acciones: { sugerida: string | null; aplican: AccionAplica[]; no_aplican: AccionNoAplica[] };
  contacto: { desde: string; hora_inicio: string; hora_fin: string; solo_titular: boolean };
  decision: Decision | null;
  estado_accion: EstadoAccion;
  historial_atraso: Cuota[];
  uso_vehiculo: SemanaUso[];
}

// Predicción por cuota (REQ-012, RF-16)
export interface CuotaFila {
  codigo_cliente: string; n_cuota: number; fecha_esperada: string; probabilidad: number; puesto: number; priorizado: boolean;
  nivel: Nivel; ya_pagada: boolean; motivo: string; fuente_motivo: "Pagos" | "Vehículo" | null; accion_sugerida: AccionRef | null;
  estado_accion: EstadoAccion; plazo: string;
}
export interface ListaCuotas {
  fecha_corte: string; pct_priorizado: number; origen_datos: OrigenDatos; ultimo_dia_gps: string | null; horizonte_dias: number;
  umbral_dias_atraso: number; disponible: boolean; total: number; priorizadas: number; contratos: number; en_gestion: number; cuotas: CuotaFila[];
}
export interface Plazo { desde: string; hasta: string | null; mismo_dia: boolean; texto: string; corto: string }
export interface DetalleCuota extends Detalle {
  cuota: { n_cuota: number; fecha_esperada: string; dia_vencimiento: string; probabilidad: number; puesto: number; total: number; ya_pagada: boolean; plazo: Plazo };
  ultimo_dia_gps: string | null;
}

export type CampoRegla = "umbral_dias_atraso" | "horizonte_dias" | "pct_priorizado";
export interface Reglas {
  fecha_corte: string; umbral_dias_atraso: number; horizonte_dias: number; pct_priorizado: number;
  regla_del_reto: Record<CampoRegla, number>;
  limites: Record<CampoRegla, [number, number, number]>;
  reglas_de_toda_accion: { titulo: string; detalle: string }[];
}
export interface AccionCatalogo { id: string; nombre: string; cuando: string; canal: string; origen: "base" | "propuesta"; activa: boolean }
// «recalculado»: datos de demostración, al instante. Con el modelo real: «en_curso» y luego «listo» o «error» (REQ-011).
export interface Recalculo { estado: "recalculado" | "inactivo" | "en_curso" | "listo" | "error"; mensaje: string; fecha?: string; paso?: number; total_pasos?: number }

export const SESION_VENCIDA = "sesion-vencida";

async function pedir<T>(ruta: string, opciones?: RequestInit, avisarSiVence = true): Promise<T> {
  const r = await fetch(ruta, opciones);
  if (r.status === 401 && avisarSiVence) window.dispatchEvent(new Event(SESION_VENCIDA));
  if (!r.ok) {
    let detalle = `Error ${r.status}`;
    try { detalle = (await r.json()).detail ?? detalle; } catch { /* sin cuerpo */ }
    throw new Error(detalle);
  }
  return r.json() as Promise<T>;
}

export const api = {
  sesion: () => pedir<Sesion>("/api/sesion", undefined, false),
  ingresar: (usuario: string, clave: string) =>
    pedir<Sesion>("/api/sesion", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usuario, clave }),
    }, false),
  salir: () => pedir<{ estado: string }>("/api/sesion", { method: "DELETE" }, false),
  contratos: (pct: number) => pedir<ListaContratos>(`/api/contratos?pct=${pct}`),
  detalle: (codigo: string) => pedir<Detalle>(`/api/contratos/${encodeURIComponent(codigo)}`),
  asistente: (codigo: string, accion_id: string) =>
    pedir<Asistente>(`/api/contratos/${encodeURIComponent(codigo)}/asistente`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ accion_id }),
    }),
  decidir: (codigo: string, cuerpo: { decision: "aprobada" | "descartada"; accion_id?: string; nota?: string; mensaje?: string }) =>
    pedir<{ decision: Decision; estado_accion: EstadoAccion }>(`/api/contratos/${encodeURIComponent(codigo)}/accion`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo),
    }),
  cuotas: (pct: number) => pedir<ListaCuotas>(`/api/cuotas?pct=${pct}`),
  detalleCuota: (codigo: string, n: number) => pedir<DetalleCuota>(`/api/cuotas/${encodeURIComponent(codigo)}/${n}`),
  asistenteCuota: (codigo: string, n: number, accion_id: string) =>
    pedir<Asistente>(`/api/cuotas/${encodeURIComponent(codigo)}/${n}/asistente`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ accion_id }),
    }),
  decidirCuota: (codigo: string, n: number, cuerpo: { decision: "aprobada" | "descartada"; accion_id?: string; nota?: string; mensaje?: string }) =>
    pedir<{ decision: Decision; estado_accion: EstadoAccion }>(`/api/cuotas/${encodeURIComponent(codigo)}/${n}/accion`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cuerpo),
    }),
  reglas: () => pedir<Reglas>("/api/reglas"),
  estado: () => pedir<{ origen_datos: OrigenDatos; contratos: number }>("/api/estado"),
  estadoAsistente: () => pedir<{ modo: "agente" | "respaldo"; motivo_respaldo: string | null }>("/api/asistente/estado"),
  guardarReglas: (cambios: Partial<Record<CampoRegla, number>>) =>
    pedir<{ reglas: Reglas; requiere_recalculo: boolean }>("/api/reglas", {
      method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(cambios),
    }),
  recalcular: () => pedir<Recalculo>("/api/recalcular", { method: "POST" }),
  estadoRecalculo: () => pedir<Recalculo>("/api/recalcular/estado"),
  acciones: () => pedir<AccionCatalogo[]>("/api/acciones"),
  cambiarAccion: (id: string, activa: boolean) =>
    pedir<AccionCatalogo[]>("/api/acciones", {
      method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify([{ id, activa }]),
    }),
};

// Formatos en español de Perú
export const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
export const MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
const DIAS_LARGOS = ["domingo", "lunes", "martes", "miércoles", "jueves", "viernes", "sábado"];

export function fecha(iso: string): Date {
  const [a, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Date(a, m - 1, d);
}
export const fechaLarga = (iso: string) => { const f = fecha(iso); return `${DIAS[f.getDay()]} ${f.getDate()} ${MESES[f.getMonth()]} ${f.getFullYear()}`; };
export const diaMes = (iso: string) => { const f = fecha(iso); return `${f.getDate()} ${MESES[f.getMonth()]}`; };
export const diaSemanaMes = (iso: string) => { const f = fecha(iso); return `${DIAS_LARGOS[f.getDay()]} ${f.getDate()} ${MESES[f.getMonth()]}`; };
export const hora = (iso: string) => { const h = iso.slice(11, 16); return h.startsWith("0") ? h.slice(1) : h; };
export const sumarDias = (iso: string, dias: number) => { const f = fecha(iso); f.setDate(f.getDate() + dias); return f; };
// Porcentaje para leer: con espacio de no separación antes de «%» (RAE, CLAUDE.md). Para estilos CSS usar pctCss.
export const pct = (x: number) => `${Math.round(x * 100)}\u00A0%`;
export const pctCss = (x: number) => `${Math.round(x * 100)}%`;
export const dias = (n: number) => `${n} ${Math.abs(n) === 1 ? "día" : "días"}`;
export const decimal = (x: number) => x.toFixed(1).replace(".", ",");
