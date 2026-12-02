// Cuotas por vencer (REQ-012, RF-16, HU-010): a quién contactar, cuándo y por cuál cuota.
import { Fragment, useEffect, useMemo, useState } from "react";
import { api, CuotaFila, diaMes, ListaCuotas, pct, pctCss } from "../api";
import { periodo, venceCorto } from "../texto";
import { ir } from "../App";
import { Chip, contarPorNivel, EstadoAccionChip, EtiquetaIcono, FiltroNivel, FiltroRiesgo, FuenteChip, NivelChip } from "../ui";
import { paginar, POR_PAGINA } from "../paginacion";

// La lista recuerda página y búsqueda mientras la app está abierta (al volver del detalle).
const memoria: { pagina: number; busqueda: string; riesgo: FiltroNivel } = { pagina: 1, busqueda: "", riesgo: "todos" };

// La capacidad del equipo es una sola, la regla vigente que fija el jefe en «Reglas de negocio».
// El jefe ve la lista completa con la línea de corte; el asesor ve solo las cuotas priorizadas.
export default function CuotasPorVencer({ esJefe }: { esJefe: boolean }) {
  const [datos, setDatos] = useState<ListaCuotas | null>(null);
  const [error, setError] = useState("");
  const [busqueda, setBusqueda] = useState(memoria.busqueda);
  const [pagina, setPagina] = useState(memoria.pagina);
  const [riesgo, setRiesgo] = useState<FiltroNivel>(memoria.riesgo);

  useEffect(() => {
    api.reglas().then((r) => api.cuotas(r.pct_priorizado)).then(setDatos).catch((e: Error) => setError(e.message));
  }, []);

  useEffect(() => { memoria.pagina = pagina; memoria.busqueda = busqueda; memoria.riesgo = riesgo; }, [pagina, busqueda, riesgo]);

  // El asesor solo ve las cuotas priorizadas; el jefe ve la lista completa para ver dónde cae el corte.
  const base = useMemo(() => (datos?.cuotas ?? []).filter((c) => esJefe || c.priorizado), [datos, esJefe]);
  const conteo = useMemo(() => contarPorNivel(base), [base]);
  const filtradas = useMemo(() => {
    const b = busqueda.trim().toUpperCase();
    return base.filter((c) => (riesgo === "todos" || c.nivel === riesgo) && (!b || c.codigo_cliente.toUpperCase().includes(b)));
  }, [base, busqueda, riesgo]);

  if (error) return <div className="estado-mensaje error">No se pudo cargar la lista de cuotas. {error}</div>;
  if (!datos) return <div className="estado-mensaje">Cargando cuotas…</div>;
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

      <section className="tarjetas" aria-label="Resumen">
        <div className="tarjeta"><EtiquetaIcono icono="calendario">Cuotas por vencer del {periodo(datos.fecha_corte, datos.horizonte_dias, false)}</EtiquetaIcono><p className="cifra">{datos.total} <small>cuotas</small></p><p className="etiqueta sin-margen">De {datos.contratos} clientes que están al día</p></div>
        <div className="tarjeta destacada"><EtiquetaIcono icono="objetivo">A atender primero (capacidad del equipo)</EtiquetaIcono><p className="cifra">{datos.priorizadas} <small>cuotas ({pct(datos.pct_priorizado)})</small></p></div>
        <div className="tarjeta">
          <EtiquetaIcono icono="alerta">Clientes en mora</EtiquetaIcono>
          <p className="cifra">{datos.en_gestion} <small>clientes</small></p>
          <p className="etiqueta sin-margen"><a href="#/contratos" className="enlace">Verlos en Clientes en mora</a></p>
        </div>
      </section>

      <p className="solo-lectores" aria-live="polite">{anuncio}</p>
      <section className="panel" aria-label="Cuotas por riesgo">
        <div className="panel-cabecera">
          <h2>Cuotas por riesgo</h2>
          <span className="tenue pequeno">{filtradas.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtradas.length}`}</span>
          <span className="leyenda">Las dos cuotas de un contrato suelen tener el mismo riesgo: lo que cambia es la fecha, es decir, cuándo actuar.</span>
          <FiltroRiesgo valor={riesgo} alCambiar={(v) => { setRiesgo(v); setPagina(1); }} conteo={conteo} />
          <label className="buscar">Buscar por contrato
            <input type="search" value={busqueda} onChange={(e) => { setBusqueda(e.target.value); setPagina(1); }} placeholder="Código de contrato" />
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
                {!busqueda && riesgo === "todos" && i === datos.priorizadas - 1 && i < filtradas.length - 1 && (
                  <div className="franja-corte" role="row">
                    Hasta aquí el {pct(datos.pct_priorizado)} a atender primero. Las cuotas de abajo siguen con seguimiento normal
                  </div>
                )}
              </Fragment>
            ); })}
            {filtradas.length === 0 && <div className="vacio">No hay cuotas con ese filtro o código.</div>}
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
