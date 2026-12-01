// Cuotas por vencer (REQ-012, RF-16, HU-010): a quién contactar, cuándo y por cuál cuota.
import { Fragment, useEffect, useMemo, useState } from "react";
import { api, CuotaFila, diaMes, ListaCuotas, pct, pctCss } from "../api";
import { periodo, venceCorto } from "../texto";
import { ir } from "../App";
import { Chip, EstadoAccionChip, FuenteChip, NivelChip } from "../ui";
import { paginar, POR_PAGINA } from "../paginacion";

const OPCIONES = [0.1, 0.2, 0.3];
// La lista recuerda capacidad, página y búsqueda mientras la app está abierta (al volver del detalle).
const memoria: { pct: number | null; pagina: number; busqueda: string } = { pct: null, pagina: 1, busqueda: "" };

// El jefe puede mover la capacidad para ver otros cortes; el asesor siempre ve la regla vigente.
export default function CuotasPorVencer({ esJefe }: { esJefe: boolean }) {
  const [pctSel, setPctSel] = useState<number | null>(esJefe ? memoria.pct : null);
  const [pctRegla, setPctRegla] = useState<number | null>(null);
  const [datos, setDatos] = useState<ListaCuotas | null>(null);
  const [error, setError] = useState("");
  const [busqueda, setBusqueda] = useState(memoria.busqueda);
  const [pagina, setPagina] = useState(memoria.pagina);

  useEffect(() => {
    api.reglas().then((r) => { setPctRegla(r.pct_priorizado); setPctSel((p) => (esJefe ? p ?? r.pct_priorizado : r.pct_priorizado)); })
      .catch(() => setPctSel((p) => p ?? 0.2));
  }, [esJefe]);

  useEffect(() => {
    if (pctSel === null) return;
    memoria.pct = pctSel;
    setError("");
    api.cuotas(pctSel).then(setDatos).catch((e: Error) => setError(e.message));
  }, [pctSel]);

  useEffect(() => { memoria.pagina = pagina; memoria.busqueda = busqueda; }, [pagina, busqueda]);

  const filtradas = useMemo(() => {
    const b = busqueda.trim().toUpperCase();
    // El asesor solo ve las cuotas priorizadas; el jefe ve la lista completa para ver dónde cae el corte.
    const base = (datos?.cuotas ?? []).filter((c) => esJefe || c.priorizado);
    return base.filter((c) => !b || c.codigo_cliente.toUpperCase().includes(b));
  }, [datos, busqueda, esJefe]);

  if (error) return <div className="estado-mensaje error">No se pudo cargar la lista de cuotas. {error}</div>;
  if (!datos || pctSel === null) return <div className="estado-mensaje">Cargando cuotas…</div>;
  if (!datos.disponible) {
    return (
      <div className="pagina">
        <h1>Cuotas por vencer</h1>
        <p className="subtitulo">Todavía no hay predicción por cuota. Mientras tanto, revisa <a href="#/contratos" className="enlace">Clientes en mora</a>.</p>
      </div>
    );
  }

  const { items: visibles, pagina: paginaActual, paginas: totalPaginas, desde, hasta } = paginar(filtradas, pagina);
  const inicio = desde > 0 ? desde - 1 : 0;
  const opciones = pctRegla !== null && !OPCIONES.some((o) => Math.abs(o - pctRegla) < 1e-9)
    ? [...OPCIONES, pctRegla].sort((a, b) => a - b) : OPCIONES;
  const largo = periodo(datos.fecha_corte, datos.horizonte_dias, true);
  const anuncio = `${datos.priorizadas} cuotas a atender primero (${pct(datos.pct_priorizado)}). ${filtradas.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtradas.length}, página ${paginaActual} de ${totalPaginas}`}.`;

  return (
    <div className="pagina">
      {datos.origen_datos === "sintetico" && (
        <div className="aviso-demo">Datos de demostración: contratos ficticios con la misma estructura que los reales.</div>
      )}
      <div className="cabecera">
        <div>
          <p className="sobretitulo">Cuotas del {largo}</p>
          <h1>¿A quién contacto, cuándo y por cuál cuota?</h1>
          <p className="subtitulo">
            Cuotas de los contratos que hoy están al día, ordenadas de mayor a menor probabilidad de pagarse con {datos.umbral_dias_atraso} días
            o más de atraso. Actúa antes de cada vencimiento. Los clientes que ya deben están en <a href="#/contratos" className="enlace">Clientes en mora</a>.
          </p>
        </div>
      </div>
      {esJefe && (
        <div className="selector" role="group" aria-label="Porcentaje a atender primero">
          <span>Priorizar<br />(capacidad del equipo)</span>
          {opciones.map((o) => (
            <button key={o} aria-pressed={Math.abs(o - pctSel) < 1e-9} className={Math.abs(o - pctSel) < 1e-9 ? "activo" : ""} onClick={() => { setPctSel(o); setPagina(1); }}>
              {pct(o)}
            </button>
          ))}
        </div>
      )}

      <section className="tarjetas" aria-label="Resumen">
        <div className="tarjeta"><p className="etiqueta">Cuotas por vencer</p><p className="cifra">{datos.total} <small>de {datos.contratos} contratos al día</small></p></div>
        <div className="tarjeta destacada"><p className="etiqueta">A atender primero (capacidad del equipo)</p><p className="cifra">{datos.priorizadas} <small>cuotas ({pct(datos.pct_priorizado)})</small></p></div>
        <div className="tarjeta">
          <p className="etiqueta">Clientes en mora</p>
          <p className="cifra">{datos.en_gestion} <small>contratos</small></p>
          <p className="etiqueta sin-margen"><a href="#/contratos" className="enlace">Verlos en Clientes en mora</a></p>
        </div>
        <div className="tarjeta">
          <p className="etiqueta">Datos usados</p>
          <p className="sin-margen">Pagos hasta el {diaMes(datos.fecha_corte)}</p>
          {datos.ultimo_dia_gps && <p className="sin-margen">Datos del vehículo hasta el {diaMes(datos.ultimo_dia_gps)}</p>}
        </div>
      </section>

      <p className="solo-lectores" aria-live="polite">{anuncio}</p>
      <section className="panel" aria-label="Cuotas por riesgo">
        <div className="panel-cabecera">
          <h2>Cuotas por riesgo</h2>
          <span className="tenue pequeno">{filtradas.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtradas.length}`}</span>
          <span className="leyenda">Las dos cuotas de un contrato suelen tener el mismo riesgo: lo que cambia es la fecha, es decir, cuándo actuar.</span>
          <label className="buscar">Buscar
            <input type="search" value={busqueda} onChange={(e) => { setBusqueda(e.target.value); setPagina(1); }} placeholder="Código de cliente" />
          </label>
        </div>
        <div className="tabla-scroll">
          <div className="tabla tabla-cuotas" role="table">
            <div className="tabla-fila tabla-encabezado" role="row">
              <span>#</span><span>Contrato</span><span>Cuota</span><span>Vence</span><span>Riesgo de atraso</span><span>Motivo principal</span><span>Acción sugerida</span><span>Estado</span><span />
            </div>
            {visibles.map((c, k) => { const i = inicio + k; return (
              <Fragment key={`${c.codigo_cliente}-${c.n_cuota}`}>
                <Fila c={c} />
                {!busqueda && i === datos.priorizadas - 1 && i < filtradas.length - 1 && (
                  <div className="franja-corte" role="row">
                    Hasta aquí el {pct(datos.pct_priorizado)} a atender primero. Las cuotas de abajo siguen con seguimiento normal
                  </div>
                )}
              </Fragment>
            ); })}
            {filtradas.length === 0 && <div className="vacio">No hay cuotas con ese código.</div>}
          </div>
        </div>
        {filtradas.length > POR_PAGINA && (
          <nav className="paginacion" aria-label="Paginación de cuotas">
            <button className="boton-secundario" disabled={paginaActual === 1} onClick={() => setPagina(paginaActual - 1)}>Anterior</button>
            <span aria-live="polite">Página {paginaActual} de {totalPaginas}</span>
            <button className="boton-secundario" disabled={paginaActual === totalPaginas} onClick={() => setPagina(paginaActual + 1)}>Siguiente</button>
          </nav>
        )}
      </section>

      <p className="nota">
        La probabilidad de cada cuota la calcula el modelo con los pagos hasta el {diaMes(datos.fecha_corte)} y el uso del vehículo
        {datos.ultimo_dia_gps ? ` hasta el ${diaMes(datos.ultimo_dia_gps)}` : ""}. El asistente explica cada cuota y redacta el mensaje;
        la acción sale del catálogo y una persona la aprueba antes de ejecutarla.
      </p>
    </div>
  );
}

function Fila({ c }: { c: CuotaFila }) {
  const destino = `/cuota/${c.codigo_cliente}/${c.n_cuota}`;
  return (
    <div className={`tabla-fila${c.priorizado ? "" : " no-priorizada"}`} role="row">
      <span className="tenue numero">{c.puesto}</span>
      <span className="codigo">{c.codigo_cliente}</span>
      <span className="numero">{c.n_cuota}</span>
      <span>{venceCorto(c.fecha_esperada)}</span>
      <span className="probabilidad">
        <strong className="numero">{pct(c.probabilidad)}</strong>
        <span className={`barra-prob ${c.nivel}`}><span style={{ width: pctCss(c.probabilidad) }} /></span>
        <NivelChip nivel={c.nivel} />
      </span>
      <span className={`senal${c.fuente_motivo ? "" : " tenue"}`}>{c.fuente_motivo && <FuenteChip fuente={c.fuente_motivo} />}<span>{c.motivo}</span></span>
      <span title={c.accion_sugerida?.nombre}>
        {c.accion_sugerida?.nombre_corto ?? "Sin acción"}
        {c.accion_sugerida && c.accion_sugerida.id !== "seguimiento_normal" && !c.ya_pagada && <span className="plazo-fila">{c.plazo}</span>}
      </span>
      <span>{c.ya_pagada ? <Chip tipo="gris">Pagada</Chip> : <EstadoAccionChip estado={c.estado_accion} />}</span>
      <a href={`#${destino}`} className="boton-secundario" aria-label={`Ver detalle de la cuota ${c.n_cuota} de ${c.codigo_cliente}`} onClick={(e) => { e.preventDefault(); ir(destino); }}>Ver detalle</a>
    </div>
  );
}
