import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { etiquetaOrigen } from "../origen";
import { textoRegistro } from "../texto";
import { AccionAplica, api, Asistente, Cuota, decimal, Detalle, DetalleCuota, diaMes, dias, diaSemanaMes, fecha, hora, PuntoLinea, pct, pctCss, SemanaUso } from "../api";
import { Chip, Flecha, FuenteChip, NOMBRE_NIVEL } from "../ui";

const COLOR_NIVEL = { alto: "#B42318", medio: "#8A5A00", bajo: "#6B7A8C" } as const;

type InfoCuota = DetalleCuota["cuota"] | undefined;

/** Detalle de un contrato o, con «cuota», de una cuota (REQ-012): mismo diseño, motivo a la izquierda y mensaje a la derecha. */
export default function DetallePagina({ codigo, cuota }: { codigo: string; cuota?: number }) {
  const [d, setD] = useState<Detalle | DetalleCuota | null>(null);
  const [error, setError] = useState("");
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    setD(null); setError("");
    (cuota ? api.detalleCuota(codigo, cuota) : api.detalle(codigo)).then(setD).catch((e: Error) => setError(e.message));
  }, [codigo, cuota, intento]);

  return (
    <div className="pagina">
      <a href={cuota ? "#/" : "#/contratos"} className="volver">
        <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M10 3 L5 8 L10 13" fill="none" stroke="currentColor" strokeWidth="2" /></svg>
        {cuota ? "Volver a cuotas por vencer" : "Volver a clientes en mora"}
      </a>
      {error && (
        <div className="aviso-error" role="alert">
          <h1 className="titulo-error">{cuota ? `No se pudo cargar la cuota ${cuota} de ${codigo}` : `No se pudo cargar el contrato ${codigo}`}</h1>
          <p>{error}</p>
          <button className="boton-secundario" onClick={() => setIntento((n) => n + 1)}>Reintentar</button>
        </div>
      )}
      {!d && !error && <div className="estado-mensaje sin-margen" role="status">{cuota ? "Cargando cuota…" : "Cargando contrato…"}</div>}
      {d && <Contenido d={d} alCambiar={setD} q={"cuota" in d ? d.cuota : undefined} />}
    </div>
  );
}

function Contenido({ d, alCambiar, q }: { d: Detalle; alCambiar: (d: Detalle) => void; q: InfoCuota }) {
  const c = d.contrato;
  const [sel, setSel] = useState(d.decision?.accion_id ?? d.acciones.sugerida ?? d.acciones.aplican[0]?.id ?? "");
  const [asist, setAsist] = useState<Asistente | null>(null);
  const [cargando, setCargando] = useState(Boolean(sel));

  useEffect(() => {
    if (!sel) return;
    let vigente = true;
    setCargando(true);
    (q ? api.asistenteCuota(c.codigo_cliente, q.n_cuota, sel) : api.asistente(c.codigo_cliente, sel))
      .then((r) => { if (vigente) setAsist(r); })
      .catch(() => { if (vigente) setAsist(null); })
      .finally(() => { if (vigente) setCargando(false); });
    return () => { vigente = false; };
  }, [c.codigo_cliente, sel, q?.n_cuota]);

  const porVencer = d.linea_de_tiempo.filter((p) => p.estado === "por_vencer").map((p) => p.n_cuota);
  return (
    <>
      <section className="panel cabecera-detalle">
        <div className="cabecera-izq">
          <div className="titulo-contrato">
            <h1>{q ? `${c.codigo_cliente}, cuota ${q.n_cuota}` : c.codigo_cliente}</h1>
            <span className="tenue pequeno">{q ? `Vence el ${q.dia_vencimiento}. Prioridad ${c.ranking} de ${d.total_contratos} cuotas` : `Prioridad ${c.ranking} de ${d.total_contratos}`}</span>
            {!q && c.en_gestion && <Chip tipo="gris-oscuro" titulo="Ya debe una cuota al 1 nov: no entra en Cuotas por vencer">En mora</Chip>}
          </div>
          <LineaDeTiempo puntos={d.linea_de_tiempo} />
        </div>
        <div className="riesgo">
          <div className="anillo" style={{ background: `conic-gradient(${COLOR_NIVEL[c.nivel]} 0 ${pctCss(c.probabilidad)}, #EDF1F6 ${pctCss(c.probabilidad)} 100%)` }}>
            <div className="anillo-centro">{pct(c.probabilidad)}</div>
          </div>
          <div>
            <p className="riesgo-titulo" style={{ color: COLOR_NIVEL[c.nivel] }}>Riesgo {NOMBRE_NIVEL[c.nivel].toLowerCase()}</p>
            {q ? <p className="tenue pequeno sin-margen">de atraso en esta cuota</p>
              : porVencer.length > 0 && <p className="tenue pequeno sin-margen">de atraso en las cuotas {porVencer.join(" y ")}</p>}
          </div>
        </div>
      </section>

      <div className="columnas-detalle">
        <div className="columna-principal">
          <Porque d={d} q={q} asist={asist?.accion_id === sel ? asist : null} cargando={cargando && asist?.accion_id !== sel} />
          <HistorialPagos cuotas={d.historial_atraso} umbral={d.umbral_dias_atraso} corte={d.fecha_corte} />
          <UsoVehiculo semanas={d.uso_vehiculo} />
        </div>
        <QueHacer d={d} q={q} alCambiar={alCambiar} sel={sel} setSel={setSel} asist={asist?.accion_id === sel ? asist : null} cargando={cargando} />
      </div>

      <p className="nota">No se muestran ubicaciones ni recorridos: los datos están anonimizados (Ley 29733) y el perfil es del vehículo, no de una persona.</p>
    </>
  );
}

function LineaDeTiempo({ puntos }: { puntos: PuntoLinea[] }) {
  const estado = (p: PuntoLinea) => {
    if (p.estado === "vencida") return <span className="punto-estado rojo">{p.parcial ? "Pago parcial, vencida" : "Vencida"} hace {dias(p.dias ?? 0)}</span>;
    if (p.estado === "pagada") return <span className="punto-estado">{(p.dias ?? 0) <= 0 ? "Pagada a tiempo" : `Pagada con ${dias(p.dias ?? 0)} de atraso`}</span>;
    if (p.estado === "refinanciada") return <span className="punto-estado">Refinanciada</span>;
    if (p.probabilidad !== undefined) return <span className="punto-estado">{p.actual ? "Esta cuota" : "Por vencer"}<span className="bloque riesgo-cuota">Riesgo {pct(p.probabilidad)}</span></span>;
    return <span className="punto-estado">Por vencer</span>;
  };
  return (
    <ol className="linea-tiempo" aria-label="Cuotas del contrato" style={{ gridTemplateColumns: `repeat(${puntos.length}, 160px)` }}>
      {puntos.map((p, i) => (
        <li key={p.n_cuota ?? `resumen-${i}`}>
          {i < puntos.length - 1 && <span className="linea-tramo" aria-hidden="true" />}
          {p.estado === "resumen" ? (
            <>
              <span className="punto vencida punto-resumen" aria-hidden="true" />
              <span className="pequeno tenue">&nbsp;</span>
              <strong className="rojo">y {p.mas} más</strong>
              <span className="punto-estado rojo">cuotas vencidas</span>
            </>
          ) : (
            <>
              <span className={`punto ${p.estado === "vencida" ? "vencida" : p.estado === "por_vencer" ? "por-vencer" : "pagada"}${p.actual ? " actual" : ""}`} aria-hidden="true" />
              <span className="pequeno tenue">{p.fecha_esperada ? diaMes(p.fecha_esperada) : ""}</span>
              <strong>Cuota {p.n_cuota}</strong>
              {estado(p)}
            </>
          )}
        </li>
      ))}
    </ol>
  );
}


function Porque({ d, q, asist, cargando }: { d: Detalle; q: InfoCuota; asist: Asistente | null; cargando: boolean }) {
  const e = d.explicacion;
  const titulo = q ? "¿Por qué esta cuota está en riesgo?" : "¿Por qué aparece como riesgoso?";
  const revisando = q ? "El asistente está revisando la cuota…" : "El asistente está revisando el contrato…";
  if (!e.mostrar) {
    return (
      <section className="panel relleno">
        <h2>{titulo}</h2>
        <div className="explicacion aviso-sin-senales" role="note">
          <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="13" fill="#6B7A8C" /><path d="M9 15 L12.5 18.5 L19 10" fill="none" stroke="#FFFFFF" strokeWidth="2.4" /></svg>
          <p>{e.aviso}</p>
        </div>
      </section>
    );
  }
  const delAgente = asist?.origen === "agente";
  const origen = etiquetaOrigen(delAgente ? "agente" : "respaldo");
  return (
    <section className="panel relleno">
      <div className="titulo-con-insignia">
        <h2>{titulo}</h2>
        {!cargando && <span className={origen.clase} data-origen-explicacion={delAgente ? "agente" : "respaldo"}>{origen.texto}</span>}
      </div>
      <div className="explicacion">
        {cargando ? <span className="girando" aria-hidden="true" /> : <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true"><circle cx="14" cy="14" r="13" fill="#111C46" /><path d="M9 15 L12.5 18.5 L19 10" fill="none" stroke="#FFFFFF" strokeWidth="2.4" /></svg>}
        {cargando
          ? <p className="tenue" role="status">{revisando}</p>
          : <p>{delAgente ? asist!.explicacion : e.texto}</p>}
      </div>
      <h3 className="titulo-senales">Motivos de alerta</h3>
      <div className="senales frases-modelo">
        {e.frases.map((f) => (
          <div className="senal-fila" key={f.texto}>
            <FuenteChip fuente={f.fuente} />
            <span className="senal-texto">{f.texto}</span>
          </div>
        ))}
      </div>
    </section>
  );
}

interface PropsQueHacer {
  d: Detalle; q: InfoCuota; alCambiar: (d: Detalle) => void; sel: string; setSel: (id: string) => void; asist: Asistente | null; cargando: boolean;
}

function QueHacer({ d, q, alCambiar, sel, setSel, asist, cargando }: PropsQueHacer) {
  const { aplican, no_aplican, sugerida } = d.acciones;
  const [abierto, setAbierto] = useState(false);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { setMensaje(asist?.mensaje ?? ""); }, [asist]);
  const [nota, setNota] = useState(d.decision?.nota ?? "");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState("");
  const accion = useMemo(() => aplican.find((a) => a.id === sel), [aplican, sel]);
  const nombreSugerida = aplican.find((a) => a.id === sugerida)?.nombre;

  const decidir = async (decision: "aprobada" | "descartada") => {
    setEnviando(true); setError("");
    try {
      const cuerpo = { decision, accion_id: decision === "aprobada" ? sel : undefined, nota, mensaje };
      const r = q ? await api.decidirCuota(d.contrato.codigo_cliente, q.n_cuota, cuerpo) : await api.decidir(d.contrato.codigo_cliente, cuerpo);
      alCambiar({ ...d, decision: r.decision, estado_accion: r.estado_accion });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setEnviando(false);
    }
  };

  if (!accion) return <section className="panel relleno columna-accion"><h2>¿Qué puedo hacer?</h2><p className="tenue">No hay acciones activas en el catálogo para este contrato.</p></section>;

  return (
    <section className="panel relleno columna-accion">
      <h2>¿Qué puedo hacer?</h2>
      <div className="accion-elegida">
        <span className={`chip ${sel === sugerida ? "chip-azul" : "chip-gris"} sola`}>
          {sel === sugerida ? "Acción sugerida" : `Cambiaste la acción. Se sugería ${nombreSugerida ?? "otra"}`}
        </span>
        <strong>{accion.nombre}</strong>
        <p><strong>Por qué:</strong> {accion.por_que}</p>
        {accion.nota && <p className="tenue pequeno sin-margen">{accion.nota}</p>}
        {q && accion.contacta_cliente && !q.ya_pagada && <p className="plazo-accion"><strong>Plazo:</strong> {q.plazo.texto}</p>}
      </div>

      {!d.decision && (
        <button className="boton-pastilla" aria-expanded={abierto} onClick={() => setAbierto(!abierto)}>
          {abierto ? "Cerrar" : "Cambiar acción"}<Flecha abierta={abierto} />
        </button>
      )}

      {abierto && !d.decision && (
        <div className="lista-acciones">
          <fieldset>
            <legend className="oculto">Acciones que aplican a este contrato</legend>
            {aplican.map((a: AccionAplica) => (
              <label key={a.id} className={`opcion${a.id === sel ? " elegida" : ""}`}>
                <input type="radio" name="accion" checked={a.id === sel} onChange={() => { setSel(a.id); setAbierto(false); }} />
                <span className="crece">{a.nombre}</span>
                {(a.origen === "propuesta" || a.sugerida) && (
                  <span className="etiquetas-opcion">
                    {a.sugerida && <span className="chip chip-azul">Sugerida</span>}
                    {a.origen === "propuesta" && <span className="chip chip-gris">Propuesta</span>}
                  </span>
                )}
              </label>
            ))}
          </fieldset>
          {no_aplican.length > 0 && <p className="titulo-bloqueadas">No aplican a este contrato</p>}
          {no_aplican.map((a) => (
            <div key={a.id} className="opcion-bloqueada" aria-disabled="true">
              <span>{a.nombre}</span>
              <span className="motivo">{a.motivo}</span>
            </div>
          ))}
        </div>
      )}

      <div className="aviso-contacto">
        {accion.contacta_cliente
          ? `Contacto permitido desde el ${diaSemanaMes(d.contacto.desde)}, ${hora(d.contacto.desde)}. Solo al titular, de lunes a viernes de ${d.contacto.hora_inicio.replace(/^0/, "")} a ${d.contacto.hora_fin}, sin feriados.`
          : "Esta acción no contacta al titular."}
      </div>

      {!d.decision && (
        <div className="campo-nota">
          <span className="titulo-mensaje">
            {accion.contacta_cliente ? (accion.canal === "Teléfono" ? "Guion para la llamada" : "Mensaje para el titular") : "Nota interna"}
            {asist && !cargando && (() => { const o = etiquetaOrigen(asist.origen); return <span className={o.clase} data-origen={asist.origen}>{o.texto}</span>; })()}
          </span>
          {cargando && !asist
            ? <div className="mensaje-cargando">{q ? "El asistente está revisando la cuota…" : "El asistente está revisando el contrato…"}</div>
            : <TextoQueCrece valor={mensaje} alCambiar={setMensaje} etiqueta="Texto de la acción" />}
          <span className="fila-ayuda">
            <span className="pequeno">Revísalo y ajústalo antes de aprobar. Se guarda tal como quede.</span>
            {mensaje && <CopiarMensaje texto={mensaje} />}
          </span>
        </div>
      )}

      {d.decision ? (
        <div className="confirmacion" role="status">
          {d.decision.decision === "aprobada"
            ? <>Aprobada: <strong>{aplican.find((a) => a.id === d.decision?.accion_id)?.nombre ?? accion.nombre}</strong>. Queda registrada{d.decision.gestor_nombre ? <> a nombre de <strong>{d.decision.gestor_nombre}</strong></> : null}.</>
            : <>Descartada{d.decision.gestor_nombre ? <> por <strong>{d.decision.gestor_nombre}</strong></> : null}: no se hará nada con {q ? "esta cuota" : "este contrato"} por ahora.</>}
          <span className="bloque pequeno">{textoRegistro(d.decision)}</span>
          {d.decision.mensaje && <span className="bloque pequeno mensaje-aprobado">{d.decision.mensaje}</span>}
          {d.decision.mensaje && <CopiarMensaje texto={d.decision.mensaje} />}
          {d.decision.nota && <span className="bloque pequeno">Nota: {d.decision.nota}</span>}
          <a href={q ? "#/" : "#/contratos"} className="boton-principal volver-lista">{q ? "Volver a la lista de cuotas" : "Volver a la lista de clientes en mora"}</a>
        </div>
      ) : (
        <>
          <label className="campo-nota">Nota para el gestor (opcional)
            <textarea rows={3} value={nota} onChange={(e) => setNota(e.target.value)} placeholder="Ej.: preguntar si el vehículo está en taller" />
          </label>
          {error && <p className="error-texto">{error}</p>}
          <div className="botones-decision">
            <button className="boton-principal" disabled={enviando} onClick={() => decidir("aprobada")}>{accion.boton}</button>
            <button className="boton-terciario" disabled={enviando} onClick={() => decidir("descartada")}>{q ? "Descartar: no hacer nada con esta cuota" : "Descartar: no hacer nada con este contrato"}</button>
          </div>
        </>
      )}
    </section>
  );
}

function HistorialPagos({ cuotas, umbral, corte: fechaCorte }: { cuotas: Cuota[]; umbral: number; corte: string }) {
  const corte = cuotas.filter((c) => c.estado !== "por_vencer").slice(-9);
  const valor = (c: Cuota) => c.dias_atraso ?? 0;
  const pendiente = (c: Cuota) => c.estado === "vencida_impaga" || c.estado === "fraccionada_en_curso";
  // Cuotas sin pagar: días transcurridos desde el vencimiento hasta la fecha de los datos.
  const diasAlCorte = (c: Cuota) => Math.max(0, Math.round((fecha(fechaCorte).getTime() - fecha(c.fecha_esperada).getTime()) / 86400000));
  const alturas = corte.map((c) => (pendiente(c) ? diasAlCorte(c) : Math.max(0, valor(c))));
  const escala = Math.max(umbral * 1.6, ...alturas);
  const alto = 140;
  return (
    <section className="panel relleno">
      <h2>Historial de pagos</h2>
      <p className="tenue pequeno">Días de atraso de las últimas {corte.length} cuotas (debajo, el número de cuota). La línea roja marca {umbral} días: desde ahí cuenta como atraso.</p>
      <div className="grafico" style={{ height: alto + 30 }}>
        <div className="linea-umbral roja" style={{ bottom: (umbral / escala) * alto }} />
        {corte.map((c, i) => {
          const h = Math.max(4, (alturas[i] / escala) * alto);
          const clase = pendiente(c) ? "barra-pendiente" : c.estado === "refinanciada" ? "barra-refinanciada" : valor(c) >= umbral ? "barra-roja" : "barra-gris";
          const etiqueta = c.estado === "refinanciada" ? "Refin." : pendiente(c) ? dias(alturas[i]) : valor(c) < 0 ? `${dias(-valor(c))} antes` : dias(valor(c));
          return (
            <div className="columna-grafico" key={c.n_cuota} title={`Cuota ${c.n_cuota}: ${etiqueta}`}>
              <span className="etiqueta-barra">{etiqueta}</span>
              <span className={`barra-grafico ${clase}`} style={{ height: h }} />
            </div>
          );
        })}
      </div>
      <div className="ejes">{corte.map((c) => <span key={c.n_cuota}>{c.n_cuota}</span>)}</div>
      <div className="leyenda-grafico">
        <span><i className="muestra barra-gris" />Pagada (días de atraso)</span>
        <span><i className="muestra barra-roja" />Pagada con {umbral} días o más de atraso</span>
        <span><i className="muestra barra-pendiente" />Vencida sin pagar (días al corte)</span>
      </div>
    </section>
  );
}

function UsoVehiculo({ semanas }: { semanas: SemanaUso[] }) {
  if (semanas.length === 0) {
    return <section className="panel relleno"><h2>Uso del vehículo</h2><p className="tenue">No hay datos del GPS para este vehículo.</p></section>;
  }
  const recientes = 2;
  const anteriores = semanas.slice(0, -recientes).filter((s) => !s.sin_senal && s.horas_movimiento !== null);
  const normal = anteriores.length ? anteriores.reduce((a, s) => a + (s.horas_movimiento ?? 0), 0) / anteriores.length : 0;
  const escala = Math.max(normal * 1.3, ...semanas.map((s) => s.horas_movimiento ?? 0)) || 1;
  const alto = 140;
  const primera = semanas[0].semana_inicio;
  return (
    <section className="panel relleno">
      <h2>Uso del vehículo</h2>
      <p className="tenue pequeno">
        Horas de manejo por semana, desde el {diaMes(primera)}. La línea punteada es lo normal para este vehículo:
        {" "}{decimal(normal)} horas por semana, según lo que manejaba antes de las últimas {recientes} semanas.
      </p>
      <div className="grafico" style={{ height: alto + 26 }}>
        {normal > 0 && <div className="linea-umbral marino" style={{ bottom: (normal / escala) * alto }} />}
        {semanas.map((s, i) => {
          const reciente = i >= semanas.length - recientes;
          const titulo = `Semana del ${diaMes(s.semana_inicio)}: ${s.sin_senal ? "sin señal GPS" : `${decimal(s.horas_movimiento ?? 0)} horas de manejo`}`;
          return (
            <div className="columna-grafico" key={s.semana_inicio} title={titulo}>
              <span className="etiqueta-barra">{s.sin_senal ? "Sin GPS" : `${decimal(s.horas_movimiento ?? 0)} h`}</span>
              <span className={`barra-grafico ${s.sin_senal ? "barra-sin-senal" : reciente ? "barra-marino" : "barra-clara"}`}
                style={{ height: s.sin_senal ? alto : Math.max(4, ((s.horas_movimiento ?? 0) / escala) * alto) }} />
            </div>
          );
        })}
      </div>
      <div className="ejes">{semanas.map((s) => <span key={s.semana_inicio}>{diaMes(s.semana_inicio)}</span>)}</div>
      <div className="leyenda-grafico">
        <span><i className="muestra barra-clara" />Semanas anteriores</span>
        <span><i className="muestra barra-marino" />Últimas {recientes} semanas</span>
        <span><i className="muestra barra-sin-senal" />Sin señal GPS (no significa parado)</span>
      </div>
    </section>
  );
}

function CopiarMensaje({ texto }: { texto: string }) {
  const [estado, setEstado] = useState<"listo" | "copiado" | "error">("listo");
  const copiar = async () => {
    try {
      await navigator.clipboard.writeText(texto);
      setEstado("copiado");
    } catch {
      setEstado("error");
    }
    window.setTimeout(() => setEstado("listo"), 2500);
  };
  return (
    <button type="button" className="boton-secundario boton-copiar" onClick={copiar} aria-live="polite">
      {estado === "copiado" ? "Copiado" : estado === "error" ? "No se pudo copiar, selecciona el texto" : "Copiar mensaje"}
    </button>
  );
}

/** Área de texto que crece con su contenido: el mensaje se lee completo, sin barra de desplazamiento (REQ-008). */
function TextoQueCrece({ valor, alCambiar, etiqueta }: { valor: string; alCambiar: (v: string) => void; etiqueta: string }) {
  const ref = useRef<HTMLTextAreaElement>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${el.scrollHeight + 2}px`;
  }, [valor]);
  return <textarea ref={ref} className="texto-que-crece" rows={5} value={valor} onChange={(e) => alCambiar(e.target.value)} aria-label={etiqueta} />;
}
