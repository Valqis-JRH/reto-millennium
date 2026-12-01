import { useEffect, useMemo, useState } from "react";
import { api, ContratoFila, diaMes, dias, ListaContratos, pct, pctCss } from "../api";
import { ir } from "../App";
import { Chip, EstadoAccionChip, FuenteChip, NivelChip } from "../ui";
import { paginar, POR_PAGINA } from "../paginacion";

// Clientes en mora (REQ-012 y decisión del 1 dic): los contratos que ya están en gestión de cobranza, es decir, los que
// no entran en «Cuotas por vencer». Cada cliente aparece en una sola de las dos pantallas.
// La lista recuerda página y búsqueda mientras la app está abierta (al volver del detalle).
const memoria: { pagina: number; busqueda: string } = { pagina: 1, busqueda: "" };

export default function ContratosPorAtender() {
  const [datos, setDatos] = useState<ListaContratos | null>(null);
  const [error, setError] = useState("");
  const [busqueda, setBusqueda] = useState(memoria.busqueda);
  const [pagina, setPagina] = useState(memoria.pagina);

  useEffect(() => {
    api.reglas().then((r) => api.contratos(r.pct_priorizado)).then(setDatos).catch((e: Error) => setError(e.message));
  }, []);

  useEffect(() => { memoria.pagina = pagina; memoria.busqueda = busqueda; }, [pagina, busqueda]);

  // Si todavía no hay predicción por cuota, no se sabe quién está en mora: se muestran todos los contratos.
  const base = useMemo(() => {
    const todos = datos?.contratos ?? [];
    return todos.some((c) => c.en_gestion) ? todos.filter((c) => c.en_gestion) : todos;
  }, [datos]);
  const filtrados = useMemo(() => {
    const q = busqueda.trim().toUpperCase();
    return base.filter((c) => !q || c.codigo_cliente.toUpperCase().includes(q));
  }, [base, busqueda]);

  if (error) return <div className="estado-mensaje error">No se pudo cargar la lista de clientes en mora. {error}</div>;
  if (!datos) return <div className="estado-mensaje">Cargando clientes en mora…</div>;

  const { items: visibles, pagina: paginaActual, paginas: totalPaginas, desde, hasta } = paginar(filtrados, pagina);
  const inicio = desde > 0 ? desde - 1 : 0;
  const riesgoAlto = base.filter((c) => c.nivel === "alto").length;
  const masAntigua = base.reduce((m, c) => Math.max(m, c.max_dias_vencida ?? 0), 0);
  const anuncio = `${base.length} clientes en mora. ${filtrados.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtrados.length}, página ${paginaActual} de ${totalPaginas}`}.`;

  return (
    <div className="pagina">
      {datos.origen_datos === "sintetico" && (
        <div className="aviso-demo">Datos de demostración: contratos ficticios con la misma estructura que los reales.</div>
      )}
      <div className="cabecera">
        <div>
          <p className="sobretitulo">Clientes que ya deben</p>
          <h1>¿A quién cobro primero?</h1>
          <p className="subtitulo">
            Clientes con una cuota vencida sin pagar. Con ellos toca cobrar, no prevenir. Están ordenados de mayor a menor
            riesgo de seguir sin pagar. Los clientes al día están en <a href="#/" className="enlace">Cuotas por vencer</a>.
          </p>
        </div>
      </div>

      <section className="tarjetas" aria-label="Resumen">
        <div className="tarjeta destacada"><p className="etiqueta">Clientes en mora</p><p className="cifra">{base.length} <small>clientes</small></p></div>
        <div className="tarjeta"><p className="etiqueta">Con riesgo alto</p><p className="cifra">{riesgoAlto} <small>clientes</small></p></div>
        <div className="tarjeta"><p className="etiqueta">Deuda más antigua</p><p className="cifra">{masAntigua} <small>días de atraso</small></p></div>
      </section>

      <p className="solo-lectores" aria-live="polite">{anuncio}</p>
      <section className="panel" aria-label="Clientes en mora por riesgo">
        <div className="panel-cabecera">
          <h2>Clientes en mora</h2>
          <span className="tenue pequeno">{filtrados.length === 0 ? "Sin resultados" : `Mostrando ${desde} a ${hasta} de ${filtrados.length}`}</span>
          <span className="leyenda"><Chip tipo="alto">días de atraso</Chip>es el tiempo que lleva vencida su cuota impaga más antigua.</span>
          <label className="buscar">Buscar
            <input type="search" value={busqueda} onChange={(e) => { setBusqueda(e.target.value); setPagina(1); }} placeholder="Código de cliente" />
          </label>
        </div>
        <div className="tabla-scroll">
          <div className="tabla" role="table">
            <div className="tabla-fila tabla-encabezado" role="row">
              <span>#</span><span>Cliente</span><span>Riesgo de atraso</span><span>Motivo principal</span><span>Acción sugerida</span><span>Estado</span><span />
            </div>
            {visibles.map((c, k) => <Fila key={c.codigo_cliente} c={c} puesto={inicio + k + 1} />)}
            {filtrados.length === 0 && <div className="vacio">{busqueda ? "No hay clientes en mora con ese código." : "No hay clientes en mora."}</div>}
          </div>
        </div>
        {filtrados.length > POR_PAGINA && (
          <nav className="paginacion" aria-label="Paginación de clientes en mora">
            <button className="boton-secundario" disabled={paginaActual === 1} onClick={() => setPagina(paginaActual - 1)}>Anterior</button>
            <span aria-live="polite">Página {paginaActual} de {totalPaginas}</span>
            <button className="boton-secundario" disabled={paginaActual === totalPaginas} onClick={() => setPagina(paginaActual + 1)}>Siguiente</button>
          </nav>
        )}
      </section>

      <p className="nota">
        El riesgo lo calcula el modelo con el historial de pagos y el uso del vehículo, solo con información hasta
        el {diaMes(datos.fecha_corte)}. El asistente explica cada caso y sugiere una acción del catálogo; una persona la
        aprueba antes de ejecutarla.
      </p>
    </div>
  );
}

function Fila({ c, puesto }: { c: ContratoFila; puesto: number }) {
  const destino = `#/contrato/${c.codigo_cliente}`;
  return (
    <div className="tabla-fila" role="row">
      <span className="tenue numero">{puesto}</span>
      <span>
        <span className="codigo">{c.codigo_cliente}</span>
        {c.proxima_cuota && <span className="bloque pequeno tenue">Cuota {c.proxima_cuota.n_cuota} vence el {diaMes(c.proxima_cuota.fecha_esperada)}</span>}
        {c.ya_en_atraso && <span className="bloque margen-chip"><Chip tipo="alto">{dias(c.max_dias_vencida)} de atraso</Chip></span>}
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
