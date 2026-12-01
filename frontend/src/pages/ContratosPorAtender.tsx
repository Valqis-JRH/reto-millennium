import { Fragment, useEffect, useMemo, useState } from "react";
import { api, ContratoFila, diaMes, dias, ListaContratos, pct, pctCss } from "../api";
import { frasePeriodo, periodo } from "../texto";
import { ir } from "../App";
import { Chip, EstadoAccionChip, FuenteChip, NivelChip } from "../ui";
import { paginar, POR_PAGINA } from "../paginacion";
import { contarPorSituacion, filtrarContratos, Situacion, SITUACIONES } from "../filtros";

const OPCIONES = [0.1, 0.2, 0.3];

// La lista recuerda capacidad, página y búsqueda mientras la app está abierta (al volver del detalle).
const memoria: { pct: number | null; pctRegla: number | null; pagina: number; busqueda: string; situacion: Situacion } = { pct: null, pctRegla: null, pagina: 1, busqueda: "", situacion: "todos" };

export default function ContratosPorAtender() {
  const [pctSel, setPctSel] = useState<number | null>(memoria.pct);
  const [pctRegla, setPctRegla] = useState<number | null>(memoria.pctRegla);
  const [datos, setDatos] = useState<ListaContratos | null>(null);
  const [error, setError] = useState("");
  const [busqueda, setBusqueda] = useState(memoria.busqueda);
  const [pagina, setPagina] = useState(memoria.pagina);
  const [situacion, setSituacion] = useState<Situacion>(memoria.situacion);

  useEffect(() => {
    api.reglas().then((r) => {
      const cambio = memoria.pctRegla !== null && Math.abs(memoria.pctRegla - r.pct_priorizado) > 1e-9;
      memoria.pctRegla = r.pct_priorizado;
      setPctRegla(r.pct_priorizado);
      if (cambio) { setPctSel(r.pct_priorizado); setPagina(1); }   // el jefe cambió la regla: manda la nueva
      else setPctSel((p) => p ?? r.pct_priorizado);
    }).catch(() => setPctSel((p) => p ?? 0.2));
  }, []);

  useEffect(() => {
    if (pctSel === null) return;
    memoria.pct = pctSel;
    setError("");
    api.contratos(pctSel).then(setDatos).catch((e: Error) => setError(e.message));
  }, [pctSel]);

  useEffect(() => { memoria.pagina = pagina; memoria.busqueda = busqueda; memoria.situacion = situacion; }, [pagina, busqueda, situacion]);

  const filtrados = useMemo(() => (datos ? filtrarContratos(datos.contratos, situacion, busqueda) : []), [datos, situacion, busqueda]);
  const conteo = useMemo(() => contarPorSituacion(datos?.contratos ?? []), [datos]);

  if (error) return <div className="estado-mensaje error">No se pudo cargar la lista de contratos. {error}</div>;
  if (!datos || pctSel === null) return <div className="estado-mensaje">Cargando contratos…</div>;

  const { items: visibles, pagina: paginaActual, paginas: totalPaginas, desde, hasta } = paginar(filtrados, pagina);
  const inicio = desde > 0 ? desde - 1 : 0;
  const ultimoPriorizado = datos.contratos.filter((c) => c.priorizado).length;
  // Si la regla vigente no es 10, 20 o 30 %, se agrega como opción para que siempre se vea marcada.
  const opciones = pctRegla !== null && !OPCIONES.some((o) => Math.abs(o - pctRegla) < 1e-9)
    ? [...OPCIONES, pctRegla].sort((a, b) => a - b) : OPCIONES;
  const largo = periodo(datos.fecha_corte, datos.horizonte_dias, true);
  const filtroTexto = situacion === "todos" ? "" : ` Filtro: ${SITUACIONES.find((s) => s.id === situacion)!.etiqueta}.`;
  const anuncio = `${datos.priorizados} contratos a atender primero (${pct(datos.pct_priorizado)}). ${filtrados.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtrados.length}, página ${paginaActual} de ${totalPaginas}`}.${filtroTexto}`;
  const corto = periodo(datos.fecha_corte, datos.horizonte_dias, false);

  return (
    <div className="pagina">
      {datos.origen_datos === "sintetico" && (
        <div className="aviso-demo">Datos de demostración: contratos ficticios con la misma estructura que los reales.</div>
      )}
      <div className="cabecera">
        <div>
          <p className="sobretitulo">Cuotas del {largo}</p>
          <h1>¿A quién atiendo primero?</h1>
          <p className="subtitulo">
            {frasePeriodo(datos.fecha_corte, datos.horizonte_dias)} Están ordenados de mayor a menor probabilidad de que alguna
            se pague con {datos.umbral_dias_atraso} días o más de atraso, o no se pague.
          </p>
        </div>
      </div>
      <div className="selector" role="group" aria-label="Porcentaje a atender primero">
        <span>Priorizar<br />(capacidad del equipo)</span>
        {opciones.map((o) => (
          <button key={o} aria-pressed={Math.abs(o - pctSel) < 1e-9} className={Math.abs(o - pctSel) < 1e-9 ? "activo" : ""} onClick={() => { setPctSel(o); setPagina(1); }}>
            {pct(o)}
          </button>
        ))}
      </div>

      <section className="tarjetas" aria-label="Resumen">
        <div className="tarjeta"><p className="etiqueta">Contratos con cuotas del {corto}</p><p className="cifra">{datos.total}</p></div>
        <div className="tarjeta destacada"><p className="etiqueta">A atender primero (capacidad del equipo)</p><p className="cifra">{datos.priorizados} <small>contratos ({pct(datos.pct_priorizado)})</small></p></div>
        <div className="tarjeta">
          <p className="etiqueta">De los priorizados</p>
          <p className="linea-cifra"><strong>{datos.resumen.priorizados_en_atraso}</strong> ya deben una cuota</p>
          <p className="linea-cifra"><strong>{datos.resumen.priorizados_al_dia}</strong> están al día</p>
        </div>
        <div className="tarjeta">
          <p className="etiqueta">Uso del vehículo (GPS)</p>
          <p className="cifra">{datos.resumen.caida_uso_mayor_30} <small>vehículos</small></p>
          <p className="etiqueta sin-margen">trabajan 30&nbsp;% menos de lo normal</p>
        </div>
      </section>

      <p className="solo-lectores" aria-live="polite">{anuncio}</p>
      <section className="panel" aria-label="Contratos por riesgo">
        <div className="panel-cabecera">
          <h2>Contratos por riesgo</h2>
          <span className="tenue pequeno">{filtrados.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtrados.length}`}</span>
          <span className="leyenda"><Chip tipo="alto">días de atraso</Chip>marca a los contratos con una cuota vencida sin pagar. Con ellos toca cobrar, no prevenir.</span>
          <div className="filtro-situacion" role="group" aria-label="Situación de pago">
            {SITUACIONES.map((s) => (
              <button key={s.id} type="button" title={s.ayuda} aria-pressed={situacion === s.id} className={situacion === s.id ? "activo" : ""}
                onClick={() => { setSituacion(s.id); setPagina(1); }}>
                {s.etiqueta} <span className="conteo">{conteo[s.id]}</span>
              </button>
            ))}
          </div>
          <label className="buscar">Buscar
            <input type="search" value={busqueda} onChange={(e) => { setBusqueda(e.target.value); setPagina(1); }} placeholder="Código de cliente" />
          </label>
        </div>
        <div className="tabla-scroll">
          <div className="tabla" role="table">
            <div className="tabla-fila tabla-encabezado" role="row">
              <span>#</span><span>Contrato</span><span>Prob. de atraso</span><span>Motivo principal</span><span>Acción sugerida</span><span>Estado</span><span />
            </div>
            {visibles.map((c, k) => { const i = inicio + k; return (
              <Fragment key={c.codigo_cliente}>
                <Fila c={c} />
                {!busqueda && situacion === "todos" && i === ultimoPriorizado - 1 && i < filtrados.length - 1 && (
                  <div className="franja-corte" role="row">
                    Hasta aquí el {pct(datos.pct_priorizado)} a atender primero. Los contratos de abajo siguen con seguimiento normal
                  </div>
                )}
              </Fragment>
            ); })}
            {filtrados.length === 0 && <div className="vacio">{busqueda ? "No hay contratos con ese código en este filtro." : "No hay contratos en este filtro."}</div>}
          </div>
        </div>
        {filtrados.length > POR_PAGINA && (
          <nav className="paginacion" aria-label="Paginación de contratos">
            <button className="boton-secundario" disabled={paginaActual === 1} onClick={() => setPagina(paginaActual - 1)}>Anterior</button>
            <span aria-live="polite">Página {paginaActual} de {totalPaginas}</span>
            <button className="boton-secundario" disabled={paginaActual === totalPaginas} onClick={() => setPagina(paginaActual + 1)}>Siguiente</button>
          </nav>
        )}
      </section>

      <p className="nota">
        La probabilidad la calcula el modelo con el historial de pagos y el uso del vehículo, solo con información hasta
        el {diaMes(datos.fecha_corte)}. El asistente explica cada caso y sugiere una acción del catálogo; una persona la
        aprueba antes de ejecutarla.
      </p>
    </div>
  );
}

function Fila({ c }: { c: ContratoFila }) {
  const destino = `#/contrato/${c.codigo_cliente}`;
  return (
    <div className={`tabla-fila${c.priorizado ? "" : " no-priorizada"}`} role="row">
      <span className="tenue numero">{c.ranking}</span>
      <span>
        <span className="codigo">{c.codigo_cliente}</span>
        {c.proxima_cuota && <span className="bloque pequeno tenue">Cuota {c.proxima_cuota.n_cuota} vence el {diaMes(c.proxima_cuota.fecha_esperada)}</span>}
        {c.ya_en_atraso && <span className="bloque margen-chip"><Chip tipo="alto">{dias(c.max_dias_vencida)} de atraso</Chip></span>}
        {c.en_gestion && <span className="bloque margen-chip"><Chip tipo="gris-oscuro" titulo="En mora al 1 nov: no entra en Cuotas por vencer">Ya en gestión</Chip></span>}
      </span>
      <span className="probabilidad">
        <strong className="numero">{pct(c.probabilidad)}</strong>
        <span className={`barra-prob ${c.nivel}`}><span style={{ width: pctCss(c.probabilidad) }} /></span>
        <NivelChip nivel={c.nivel} />
      </span>
      <span className={`senal${c.fuente_principal ? "" : " tenue"}`}>{c.fuente_principal && <FuenteChip fuente={c.fuente_principal} />}<span>{c.senal_principal}</span></span>
      <span title={c.accion_sugerida?.nombre}>{c.accion_sugerida?.nombre_corto ?? "Sin acción"}</span>
      <span><EstadoAccionChip estado={c.estado_accion} /></span>
      <a href={destino} className="boton-secundario" aria-label={`Ver detalle de ${c.codigo_cliente}`} onClick={(e) => { e.preventDefault(); ir(`/contrato/${c.codigo_cliente}`); }}>Ver detalle</a>
    </div>
  );
}
