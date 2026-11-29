import { useEffect, useState } from "react";
import { api, fechaLarga } from "./api";
import ContratosPorAtender from "./pages/ContratosPorAtender";
import DetallePagina from "./pages/Detalle";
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
  const [ruta, setRuta] = useState<Ruta>(leerRuta);
  const [corte, setCorte] = useState<string>("");

  useEffect(() => {
    const alCambiar = () => { setRuta(leerRuta()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", alCambiar);
    api.reglas().then((r) => setCorte(r.fecha_corte)).catch(() => undefined);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);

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
        </div>
      </header>
      <main>
        {ruta.vista === "contratos" && <ContratosPorAtender />}
        {ruta.vista === "detalle" && <DetallePagina codigo={ruta.codigo} />}
        {ruta.vista === "reglas" && <ReglasPagina />}
      </main>
    </>
  );
}
