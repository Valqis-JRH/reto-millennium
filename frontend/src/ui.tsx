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
