import { ReactNode } from "react";
import { EstadoAccion, Nivel, Sentido } from "./api";

export function Chip({ tipo, children, titulo }: { tipo: string; children: ReactNode; titulo?: string }) {
  return <span className={`chip chip-${tipo}`} title={titulo}>{children}</span>;
}

export const NOMBRE_NIVEL: Record<Nivel, string> = { alto: "Alto", medio: "Medio", bajo: "Bajo" };
export const NivelChip = ({ nivel }: { nivel: Nivel }) => <Chip tipo={nivel}>{NOMBRE_NIVEL[nivel]}</Chip>;
export const FuenteChip = ({ fuente }: { fuente: string }) => <Chip tipo="gris">{fuente}</Chip>;

export function EstadoAccionChip({ estado }: { estado: EstadoAccion }) {
  if (estado === "pendiente") return <Chip tipo="por-aprobar">Por aprobar</Chip>;
  if (estado === "aprobada") return <Chip tipo="gris-oscuro">Aprobada</Chip>;
  if (estado === "cambiada") return <Chip tipo="gris-oscuro" titulo="Aprobada con una acción distinta a la sugerida">Aprobada</Chip>;
  return <span className="estado-sin-accion">Sin acción</span>;
}

const EFECTO: Record<Sentido, [string, string]> = {
  sube: ["alto", "Sube el riesgo"],
  baja: ["gris", "Baja el riesgo"],
  neutral: ["gris", "No indica riesgo"],
};
export const EfectoChip = ({ sentido }: { sentido: Sentido }) => <Chip tipo={EFECTO[sentido][0]}>{EFECTO[sentido][1]}</Chip>;

export const Flecha = ({ abierta }: { abierta?: boolean }) => (
  <svg width="12" height="12" viewBox="0 0 12 12" aria-hidden="true" style={abierta ? { transform: "rotate(180deg)" } : undefined}>
    <path d="M2 4 L6 8 L10 4" fill="none" stroke="currentColor" strokeWidth="1.8" />
  </svg>
);

// Iconos de las tarjetas de resumen: trazo simple, hereda el color del texto. Son decorativos (el texto dice lo mismo).
const ICONOS: Record<string, ReactNode> = {
  calendario: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" /></>,
  objetivo: <><circle cx="12" cy="12" r="9" /><circle cx="12" cy="12" r="5" /><circle cx="12" cy="12" r="1.2" /></>,
  alerta: <><circle cx="12" cy="12" r="9" /><path d="M12 7v6M12 16.5v.5" /></>,
  sube: <><path d="M12 19V5M6 11l6-6 6 6" /></>,
  medio: <><path d="M5 12h14" /></>,
  baja: <><path d="M12 5v14M6 13l6 6 6-6" /></>,
};

export function EtiquetaIcono({ icono, children }: { icono: keyof typeof ICONOS; children: ReactNode }) {
  return (
    <p className="etiqueta con-icono">
      <svg className="icono" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{ICONOS[icono]}</svg>
      <span>{children}</span>
    </p>
  );
}

export type FiltroNivel = "todos" | Nivel;

/** Filtro por nivel de riesgo, con cuántos hay en cada uno (lo mismo en cuotas por vencer y clientes en mora). */
export function FiltroRiesgo({ valor, alCambiar, conteo }: { valor: FiltroNivel; alCambiar: (v: FiltroNivel) => void; conteo: Record<FiltroNivel, number> }) {
  const opciones: { id: FiltroNivel; texto: string }[] = [
    { id: "todos", texto: "Todos" }, { id: "alto", texto: "Alto" }, { id: "medio", texto: "Medio" }, { id: "bajo", texto: "Bajo" },
  ];
  // Solo los niveles que tienen casos: el asesor ve solo las priorizadas (todas de riesgo alto) y un filtro en 0 confunde.
  const visibles = opciones.filter((o) => o.id === "todos" || conteo[o.id] > 0);
  if (visibles.length <= 2) return null;
  return (
    <div className="filtro-situacion" role="group" aria-label="Nivel de riesgo">
      {visibles.map((o) => (
        <button key={o.id} type="button" aria-pressed={valor === o.id} className={valor === o.id ? "activo" : ""} onClick={() => alCambiar(o.id)}>
          {o.texto} <span className="conteo">{conteo[o.id]}</span>
        </button>
      ))}
    </div>
  );
}

export const contarPorNivel = (lista: { nivel: Nivel }[]): Record<FiltroNivel, number> => ({
  todos: lista.length,
  alto: lista.filter((c) => c.nivel === "alto").length,
  medio: lista.filter((c) => c.nivel === "medio").length,
  bajo: lista.filter((c) => c.nivel === "bajo").length,
});
