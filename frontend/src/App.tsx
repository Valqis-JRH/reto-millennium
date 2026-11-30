import { useEffect, useState } from "react";
import { api, fechaLarga, SESION_VENCIDA, Sesion } from "./api";
import ContratosPorAtender from "./pages/ContratosPorAtender";
import DetallePagina from "./pages/Detalle";
import Login from "./pages/Login";
import ReglasPagina from "./pages/Reglas";

type Ruta = { vista: "contratos" } | { vista: "detalle"; codigo: string } | { vista: "reglas" };

function leerRuta(): Ruta {
  const h = window.location.hash.replace(/^#\/?/, "");
  if (h.startsWith("contrato/")) return { vista: "detalle", codigo: decodeURIComponent(h.slice(9)) };
  if (h === "reglas") return { vista: "reglas" };
  return { vista: "contratos" };
}

export const ir = (destino: string) => { window.location.hash = destino; };

export default function App() {
  const [sesion, setSesion] = useState<Sesion | null | undefined>(undefined);   // undefined: todavía comprobando
  const [ruta, setRuta] = useState<Ruta>(leerRuta);
  const [corte, setCorte] = useState<string>("");

  useEffect(() => {
    api.sesion().then(setSesion).catch(() => setSesion(null));
    const alVencer = () => setSesion(null);
    window.addEventListener(SESION_VENCIDA, alVencer);
    return () => window.removeEventListener(SESION_VENCIDA, alVencer);
  }, []);

  useEffect(() => {
    const alCambiar = () => { setRuta(leerRuta()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);

  useEffect(() => {
    if (sesion) api.reglas().then((r) => setCorte(r.fecha_corte)).catch(() => undefined);
  }, [sesion]);

  const salir = async () => {
    try { await api.salir(); } finally { setSesion(null); setCorte(""); ir(""); }
  };

  if (sesion === undefined) return <div className="estado-mensaje">Cargando…</div>;
  if (sesion === null) return <Login alIngresar={setSesion} />;

  const enReglas = ruta.vista === "reglas";
  return (
    <>
      <header className="barra">
        <div className="barra-contenido">
          <div className="marca-bloque">
            <span className="marca">Millennium</span>
            <span className="producto">Cobranza preventiva</span>
          </div>
          <nav aria-label="Secciones">
            <a href="#/" className={!enReglas ? "activo" : ""}>Contratos por atender</a>
            <a href="#/reglas" className={enReglas ? "activo" : ""}>Reglas de negocio</a>
          </nav>
          {corte && <div className="corte">Datos hasta el <strong>{fechaLarga(corte)}</strong></div>}
          <div className="usuario-barra">
            <span><strong>{sesion.nombre}</strong> · {sesion.rol === "jefe" ? "Jefe de cobranzas" : "Asesor de cobranza"}</span>
            <button className="boton-salir" onClick={salir}>Cerrar sesión</button>
          </div>
        </div>
      </header>
      <main>
        {ruta.vista === "contratos" && <ContratosPorAtender />}
        {ruta.vista === "detalle" && <DetallePagina codigo={ruta.codigo} />}
        {ruta.vista === "reglas" && <ReglasPagina puedeEditar={sesion.rol === "jefe"} />}
      </main>
    </>
  );
}
