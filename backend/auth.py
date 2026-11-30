"""Acceso por usuario y rol.

Los usuarios se definen en la variable USUARIOS del archivo .env, nunca en el código:

    USUARIOS=usuario:clave:rol:Nombre completo;usuario2:clave2:rol:Nombre

Roles: «asesor» (revisa y aprueba acciones) y «jefe» (además cambia las reglas de negocio).
La sesión es una cookie firmada que el navegador no puede leer desde JavaScript. Tras 5 intentos fallidos
seguidos se bloquea el ingreso unos minutos.
"""
import base64
import hashlib
import hmac
import json
import secrets
import time

from .config import variable

ROLES = ("asesor", "jefe")
DURACION_SESION = 8 * 3600        # una jornada
MAX_FALLOS = 5
VENTANA_FALLOS = 300              # segundos que se recuerdan los intentos fallidos
BLOQUEO_SEGUNDOS = 300

_SECRETO_PROCESO = secrets.token_bytes(32)
_FALLOS: dict[str, list[float]] = {}


def usuarios() -> dict[str, dict]:
    """Usuarios definidos en USUARIOS. Las entradas mal escritas se ignoran."""
    resultado = {}
    for entrada in variable("USUARIOS").split(";"):
        partes = [p.strip() for p in entrada.split(":", 3)]
        if len(partes) == 4 and all(partes) and partes[2] in ROLES:
            usuario, clave, rol, nombre = partes
            resultado[usuario.lower()] = {"usuario": usuario.lower(), "clave": clave, "rol": rol, "nombre": nombre}
    return resultado


def verificar(usuario: str, clave: str) -> dict | None:
    """Comprueba usuario y clave sin delatar cuál de los dos falló ni cuánto tarda cada caso."""
    registro = usuarios().get(usuario.strip().lower())
    esperada = (registro["clave"] if registro else secrets.token_urlsafe(12)).encode()
    correcta = hmac.compare_digest(esperada, clave.encode())
    return registro if registro and correcta else None


def _secreto() -> bytes:
    fijo = variable("SESION_SECRETO")
    return fijo.encode() if fijo else _SECRETO_PROCESO


def _firmar(carga: bytes) -> str:
    return base64.urlsafe_b64encode(hmac.new(_secreto(), carga, hashlib.sha256).digest()).decode().rstrip("=")


def crear_token(usuario: dict) -> str:
    carga = json.dumps({"u": usuario["usuario"], "exp": int(time.time()) + DURACION_SESION}).encode()
    cuerpo = base64.urlsafe_b64encode(carga).decode().rstrip("=")
    return f"{cuerpo}.{_firmar(carga)}"


def leer_token(token: str | None) -> dict | None:
    """Devuelve el usuario si el token es auténtico, no venció y el usuario sigue existiendo."""
    try:
        cuerpo, firma = (token or "").split(".", 1)
        carga = base64.urlsafe_b64decode(cuerpo + "=" * (-len(cuerpo) % 4))
        if not hmac.compare_digest(firma.encode(), _firmar(carga).encode()):
            return None
        datos = json.loads(carga)
        if datos["exp"] < time.time():
            return None
        registro = usuarios().get(datos["u"])
        return {k: v for k, v in registro.items() if k != "clave"} if registro else None
    except (ValueError, KeyError, TypeError):
        return None


def segundos_de_bloqueo(origen: str, usuario: str) -> int:
    """Segundos que faltan para poder volver a intentar. 0 si puede intentar."""
    ahora = time.time()
    clave = f"{origen}|{usuario.strip().lower()}"
    recientes = [t for t in _FALLOS.get(clave, []) if ahora - t < VENTANA_FALLOS]
    _FALLOS[clave] = recientes
    if len(recientes) >= MAX_FALLOS:
        return max(1, int(BLOQUEO_SEGUNDOS - (ahora - recientes[-1])))
    return 0


def registrar_fallo(origen: str, usuario: str) -> None:
    _FALLOS.setdefault(f"{origen}|{usuario.strip().lower()}", []).append(time.time())


def limpiar_fallos(origen: str, usuario: str) -> None:
    _FALLOS.pop(f"{origen}|{usuario.strip().lower()}", None)


def reiniciar_intentos() -> None:
    _FALLOS.clear()
