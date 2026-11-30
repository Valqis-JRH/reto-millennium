import { FormEvent, useEffect, useRef, useState } from "react";
import { api, Sesion } from "../api";

export default function Login({ alIngresar }: { alIngresar: (s: Sesion) => void }) {
  const [usuario, setUsuario] = useState("");
  const [clave, setClave] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);
  const campoUsuario = useRef<HTMLInputElement>(null);

  useEffect(() => { campoUsuario.current?.focus(); }, []);

  const ingresar = async (e: FormEvent) => {
    e.preventDefault();
    setError(""); setEnviando(true);
    try {
      alIngresar(await api.ingresar(usuario.trim(), clave));
    } catch (err) {
      setError((err as Error).message);
      setClave("");
    } finally {
      setEnviando(false);
    }
  };

  return (
    <main className="login">
      <form className="tarjeta login-tarjeta" onSubmit={ingresar} aria-labelledby="titulo-login">
        <div className="login-marca">
          <span className="marca">Millennium</span>
          <span className="producto">Prioridad de cobranza</span>
        </div>
        <div>
          <h1 id="titulo-login" className="login-titulo">Ingresa a tu cuenta</h1>
          <p className="tenue pequeno margen-arriba-chico">Cada decisión que apruebes queda registrada a tu nombre.</p>
        </div>

        <label className="campo-login">Usuario
          <input ref={campoUsuario} type="text" value={usuario} onChange={(e) => setUsuario(e.target.value)}
            autoComplete="username" autoCapitalize="none" spellCheck={false} required maxLength={60} />
        </label>
        <label className="campo-login">Clave
          <input type="password" value={clave} onChange={(e) => setClave(e.target.value)}
            autoComplete="current-password" required maxLength={200} />
        </label>

        {error && <div role="alert" className="aviso-error">{error}</div>}

        <button className="boton-principal" type="submit" disabled={enviando || !usuario.trim() || !clave}>
          {enviando ? "Ingresando…" : "Ingresar"}
        </button>
      </form>
    </main>
  );
}
