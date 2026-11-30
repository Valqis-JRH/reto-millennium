import { useEffect, useState } from "react";
import { AccionCatalogo, api, CampoRegla, pct, Reglas } from "../api";
import { rangoTexto } from "../texto";

const PARAMETROS: { campo: CampoRegla; titulo: string; desc: string }[] = [
  { campo: "umbral_dias_atraso", titulo: "Atraso que cuenta como mora", desc: "Días de atraso desde los que una cuota se considera mala." },
  { campo: "horizonte_dias", titulo: "Horizonte de predicción", desc: "Días hacia adelante que mira el modelo desde la fecha de los datos." },
  { campo: "pct_priorizado", titulo: "Contratos a priorizar", desc: "Capacidad del equipo: porcentaje de contratos que se atiende primero." },
];

const mostrar = (campo: CampoRegla, v: number) => (campo === "pct_priorizado" ? pct(v) : `${v} días`);

export default function ReglasPagina({ puedeEditar }: { puedeEditar: boolean }) {
  const [reglas, setReglas] = useState<Reglas | null>(null);
  const [borrador, setBorrador] = useState<Record<CampoRegla, number> | null>(null);
  const [catalogo, setCatalogo] = useState<AccionCatalogo[]>([]);
  const [aviso, setAviso] = useState<{ tipo: "ok" | "error"; texto: string } | null>(null);
  const [ocupado, setOcupado] = useState(false);

  useEffect(() => {
    Promise.all([api.reglas(), api.acciones()])
      .then(([r, a]) => { setReglas(r); setBorrador(valores(r)); setCatalogo(a); })
      .catch((e: Error) => setAviso({ tipo: "error", texto: `No se pudieron cargar las reglas. ${e.message}` }));
  }, []);

  if (!reglas || !borrador) {
    return <div className="estado-mensaje">{aviso ? aviso.texto : "Cargando reglas…"}</div>;
  }

  const cambiar = (campo: CampoRegla, signo: 1 | -1) => {
    const [min, max, paso] = reglas.limites[campo];
    const nuevo = Math.round((borrador[campo] + signo * paso) * 100) / 100;
    if (nuevo < min - 1e-9 || nuevo > max + 1e-9) return;
    setBorrador({ ...borrador, [campo]: nuevo });
    setAviso(null);
  };

  const aplicar = async (valoresNuevos: Record<CampoRegla, number>) => {
    setOcupado(true); setAviso(null);
    try {
      const r = await api.guardarReglas(valoresNuevos);
      setReglas(r.reglas); setBorrador(valores(r.reglas));
      const texto = `Regla aplicada: atraso de ${r.reglas.umbral_dias_atraso} días, horizonte de ${r.reglas.horizonte_dias} días y priorizar ${pct(r.reglas.pct_priorizado)}.`;
      if (r.requiere_recalculo) {
        const rec = await api.recalcular();
        setAviso({ tipo: "ok", texto: `${texto} ${rec.mensaje}` });
      } else {
        setAviso({ tipo: "ok", texto: `${texto} La lista de contratos por atender ya usa el nuevo porcentaje.` });
      }
    } catch (e) {
      setAviso({ tipo: "error", texto: (e as Error).message });
    } finally {
      setOcupado(false);
    }
  };

  const alternar = async (accion: AccionCatalogo) => {
    setAviso(null);
    try {
      setCatalogo(await api.cambiarAccion(accion.id, !accion.activa));
    } catch (e) {
      setAviso({ tipo: "error", texto: (e as Error).message });
    }
  };

  const sinCambios = PARAMETROS.every(({ campo }) => borrador[campo] === reglas[campo]);
  const esDelReto = PARAMETROS.every(({ campo }) => reglas[campo] === reglas.regla_del_reto[campo]);
  const nBase = catalogo.filter((a) => a.origen === "base").length;

  return (
    <div className="pagina">
      <div>
        <h1>Reglas de negocio</h1>
        <p className="subtitulo ancho-lectura">
          Si cambia la definición de atraso, el horizonte o la capacidad del equipo, se ajusta aquí sin tocar el código. El
          porcentaje a priorizar se aplica de inmediato. Un cambio de atraso u horizonte cambia lo que el modelo predice: con los
          datos de demostración se recalcula aquí mismo; con el modelo real hay que volver a ejecutar el notebook, y la pantalla
          lo avisa.
        </p>
      </div>

      {!puedeEditar && (
        <div role="note" className="aviso-demo">
          Estas son las reglas vigentes. Solo el jefe de cobranzas puede cambiarlas; tú puedes consultarlas.
        </div>
      )}

      {aviso && <div role={aviso.tipo === "ok" ? "status" : "alert"} className={aviso.tipo === "ok" ? "confirmacion" : "aviso-error"}>{aviso.texto}</div>}

      <fieldset className="parametros" disabled={ocupado || !puedeEditar}>
        <legend className="solo-lectores">Valores de la regla de negocio</legend>
        {PARAMETROS.map(({ campo, titulo, desc }) => (
          <div className="tarjeta parametro" key={campo} role="group" aria-labelledby={`titulo-${campo}`} aria-describedby={`rango-${campo}`}>
            <div>
              <h2 className="titulo-parametro" id={`titulo-${campo}`}>{titulo}</h2>
              <p className="tenue pequeno">{desc}</p>
            </div>
            <div className="control-parametro">
              <button className="boton-paso" aria-label={`Bajar ${titulo.toLowerCase()}`} aria-describedby={`rango-${campo}`}
                onClick={() => cambiar(campo, -1)} disabled={borrador[campo] <= reglas.limites[campo][0] + 1e-9}>−</button>
              <span className="valor-parametro numero" aria-live="polite">{mostrar(campo, borrador[campo])}</span>
              <button className="boton-paso" aria-label={`Subir ${titulo.toLowerCase()}`} aria-describedby={`rango-${campo}`}
                onClick={() => cambiar(campo, 1)} disabled={borrador[campo] >= reglas.limites[campo][1] - 1e-9}>+</button>
              <span className="tenue pequeno" id={`rango-${campo}`}>{rangoTexto(campo, reglas.limites[campo])}. Regla del reto: {mostrar(campo, reglas.regla_del_reto[campo])}</span>
            </div>
          </div>
        ))}
      </fieldset>

      {puedeEditar && <div className="botones-reglas">
        <button className="boton-principal ancho-auto" onClick={() => aplicar(borrador)} disabled={ocupado || sinCambios}>
          {ocupado ? "Recalculando…" : "Aplicar y recalcular"}
        </button>
        <button className="boton-terciario ancho-auto" onClick={() => aplicar(reglas.regla_del_reto)} disabled={ocupado || esDelReto}>
          Restaurar regla del reto
        </button>
        {!sinCambios && !ocupado && <span className="aviso-pendiente" role="status">Tienes cambios sin aplicar.</span>}
        <span className="tenue pequeno">Cada cambio queda registrado con su fecha y quién lo hizo.</span>
      </div>}

      <section className="panel">
        <div className="panel-cabecera columna">
          <h2>Catálogo de acciones permitidas</h2>
          <p className="tenue pequeno">
            {nBase} acciones base de Millennium y {catalogo.length - nBase} propuestas del equipo, cada una con la señal que la activa.
            El asistente solo sugiere acciones activas de esta lista y una persona aprueba cada una antes de ejecutarla.
          </p>
        </div>
        <div className="tabla-scroll">
          <div className="tabla tabla-catalogo" role="table">
            <div className="fila-catalogo tabla-encabezado" role="row">
              <span>Acción</span><span>Cuándo se sugiere (señal)</span><span>Canal</span><span>Origen</span><span>Activa</span>
            </div>
            {catalogo.map((a) => (
              <div className="fila-catalogo" role="row" key={a.id}>
                <strong>{a.nombre}</strong>
                <span className="tenue">{a.cuando}</span>
                <span>{a.canal}</span>
                <span>{a.origen === "base" ? <span className="chip chip-gris-oscuro">Millennium</span> : <span className="chip chip-por-aprobar">Propuesta</span>}</span>
                <button className={`interruptor${a.activa ? " encendido" : ""}`} role="switch" aria-checked={a.activa}
                  aria-label={`${a.activa ? "Desactivar" : "Activar"} ${a.nombre}`} disabled={!puedeEditar} onClick={() => alternar(a)}>
                  <span />
                </button>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="panel relleno">
        <div>
          <h2>Reglas que cumple toda acción</h2>
          <p className="tenue pequeno">Indicadas por Millennium. El asistente no puede sugerir nada fuera de estas reglas.</p>
        </div>
        <div>
          {reglas.reglas_de_toda_accion.map((r) => (
            <div className="fila-regla" key={r.titulo}><strong>{r.titulo}</strong><span className="tenue">{r.detalle}</span></div>
          ))}
        </div>
      </section>
    </div>
  );
}

function valores(r: Reglas): Record<CampoRegla, number> {
  return { umbral_dias_atraso: r.umbral_dias_atraso, horizonte_dias: r.horizonte_dias, pct_priorizado: r.pct_priorizado };
}
