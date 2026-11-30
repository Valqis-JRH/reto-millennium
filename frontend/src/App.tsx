import { useCallback, useEffect, useRef, useState } from "react";
import { api, fechaLarga, OrigenDatos, SESION_VENCIDA, Sesion } from "./api";
import ContratosPorAtender from "./pages/ContratosPorAtender";
import DetallePagina from "./pages/Detalle";
import Login from "./pages/Login";
import ReglasPagina from "./pages/Reglas";
import { leerRuta, Ruta, tituloPestana } from "./rutas";
import { insigniaAsistente, insigniaDatos } from "./texto";

export const ir = (destino: string) => { window.location.hash = destino; };

/** Lleva el foco al título de la pantalla cuando termina de cargar (o al contenido si no hay título). */
function enfocarTitulo() {
  let intentos = 0;
  const buscar = () => {
    const titulo = document.querySelector<HTMLElement>("main h1");
    if (titulo) { titulo.tabIndex = -1; titulo.focus({ preventScroll: true }); return; }
    if (intentos++ < 40) window.setTimeout(buscar, 50);
    else document.getElementById("contenido")?.focus({ preventScroll: true });
  };
  buscar();
}

interface Cabecera { corte: string; origen: OrigenDatos; modo: "agente" | "respaldo" | null }

export default function App() {
  const [sesion, setSesion] = useState<Sesion | null | undefined>(undefined);   // undefined: todavía comprobando
  const [ruta, setRuta] = useState<Ruta>(() => leerRuta(window.location.hash));
  const [cabecera, setCabecera] = useState<Cabecera | null>(null);
  const [errorCabecera, setErrorCabecera] = useState("");
  const primeraCarga = useRef(true);

  useEffect(() => {
    api.sesion().then(setSesion).catch(() => setSesion(null));
    const alVencer = () => setSesion(null);
    window.addEventListener(SESION_VENCIDA, alVencer);
    return () => window.removeEventListener(SESION_VENCIDA, alVencer);
  }, []);

  useEffect(() => {
    const alCambiar = () => { setRuta(leerRuta(window.location.hash)); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);

  useEffect(() => {
    document.title = tituloPestana(ruta);
    if (primeraCarga.current) { primeraCarga.current = false; return; }
    enfocarTitulo();
  }, [ruta]);

  const cargarCabecera = useCallback(() => {
    setErrorCabecera("");
    Promise.all([api.reglas(), api.estado(), api.estadoAsistente().catch(() => null)])
      .then(([r, e, a]) => setCabecera({ corte: r.fecha_corte, origen: e.origen_datos, modo: a?.modo ?? null }))
      .catch((e: Error) => { console.error("[cabecera]", e); setErrorCabecera(e.message); });
  }, []);

  useEffect(() => { if (sesion) cargarCabecera(); }, [sesion, cargarCabecera]);

  const salir = async () => {
    try { await api.salir(); } finally { setSesion(null); setCabecera(null); ir(""); }
  };

  const saltar = (e: React.MouseEvent) => {   // el enlace no cambia la dirección: la app usa # para las pantallas
    e.preventDefault();
    document.getElementById("contenido")?.focus();
  };

  if (sesion === undefined) return <div className="estado-mensaje" role="status">Cargando…</div>;
  if (sesion === null) return <Login alIngresar={setSesion} />;

  const enReglas = ruta.vista === "reglas";
  const enContratos = ruta.vista === "contratos" || ruta.vista === "detalle";
  return (
    <>
      <a href="#contenido" className="saltar" onClick={saltar}>Saltar al contenido</a>
      <header className="barra">
        <div className="barra-contenido">
          <div className="marca-bloque">
            <span className="marca">Millennium</span>
            <span className="producto">Prioridad de cobranza</span>
          </div>
          <nav aria-label="Secciones">
            <a href="#/" className={enContratos ? "activo" : ""} aria-current={enContratos ? "page" : undefined}>Contratos por atender</a>
            <a href="#/reglas" className={enReglas ? "activo" : ""} aria-current={enReglas ? "page" : undefined}>Reglas de negocio</a>
          </nav>
          {cabecera && <div className="corte">Datos hasta el <strong>{fechaLarga(cabecera.corte)}</strong></div>}
          <div className="usuario-barra">
            {cabecera && <span className="chip chip-gris">{insigniaDatos(cabecera.origen)}</span>}
            {cabecera?.modo && <span className={`chip ${cabecera.modo === "agente" ? "chip-azul" : "chip-gris"}`}>{insigniaAsistente(cabecera.modo)}</span>}
            <span><strong>{sesion.nombre}</strong> <span className="tenue">({sesion.rol === "jefe" ? "Jefe de cobranzas" : "Asesor de cobranza"})</span></span>
            <button className="boton-salir" onClick={salir}>Cerrar sesión</button>
          </div>
        </div>
        {errorCabecera && (
          <div className="franja-error" role="alert">
            No se pudo cargar la fecha de corte ni el estado del sistema. Revisa la conexión con el servidor; las probabilidades se calculan a esa fecha.
            <button className="boton-secundario" onClick={cargarCabecera}>Reintentar</button>
          </div>
        )}
      </header>
      <main id="contenido" tabIndex={-1}>
        {ruta.vista === "contratos" && <ContratosPorAtender />}
        {ruta.vista === "detalle" && <DetallePagina codigo={ruta.codigo} />}
        {ruta.vista === "reglas" && <ReglasPagina puedeEditar={sesion.rol === "jefe"} />}
        {ruta.vista === "no_encontrada" && <NoEncontrada />}
      </main>
    </>
  );
}

function NoEncontrada() {
  return (
    <div className="pagina">
      <h1>No encontramos esa página</h1>
      <p className="subtitulo">La dirección no corresponde a ninguna pantalla o el código de contrato está mal escrito.</p>
      <p><a href="#/" className="enlace">Volver a contratos por atender</a></p>
    </div>
  );
}
