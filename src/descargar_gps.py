"""Descarga el historial GPS y los eventos de cada vehiculo desde la API de Millennium.

Uso:
    python descargar_gps.py codigos.txt --desde 2026-01-01 --hasta 2026-11-28

- codigos.txt: un code por linea (6 letras y 4 numeros, por ejemplo AAAAAA0000).
- El token va en un archivo .env (MTK_API_KEY=mtk_...). Nunca se escribe en el codigo ni se sube al repositorio.
- Cada tramo se guarda en data/raw/<code>/<desde>_<hasta>.json. Si el archivo ya existe se salta,
  asi que se puede cortar y volver a correr sin repetir peticiones.
- El limite de la API (240 por minuto) es COMPARTIDO entre equipos: por defecto usa solo 60 por minuto
  y espera lo que diga Retry-After cuando responde 429. Usa --simular para contar peticiones antes de bajar.
- Si la API responde 422 range_too_large, reduce el tamano del tramo a la mitad y reintenta.
"""
import argparse
import gzip
import threading
from concurrent.futures import ThreadPoolExecutor
import json
import os
import re
import sys
import time
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

BASE_URL = os.environ.get("MTK_BASE_URL", "https://millenniumtracker.com/api/integrations/v1")
LIMA = ZoneInfo("America/Lima")
CODE_RE = re.compile(r"^[A-Za-z]{6}[0-9]{4}$")


RAIZ = Path(__file__).resolve().parent.parent


def cargar_env(ruta=RAIZ / ".env"):
    """Lee MTK_API_KEY de .env sin depender de librerias externas."""
    p = Path(ruta)
    if not p.exists():
        return
    for linea in p.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        k, v = linea.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


class Limitador:
    """Deja pasar como maximo `max_por_min` peticiones en cualquier ventana de 60 segundos."""

    def __init__(self, max_por_min):
        self.max = max_por_min
        self.marcas = deque()
        self.candado = threading.Lock()

    def esperar(self):
        with self.candado:
            ahora = time.monotonic()
            while self.marcas and ahora - self.marcas[0] >= 60:
                self.marcas.popleft()
            if len(self.marcas) >= self.max:
                time.sleep(max(0.0, 60 - (ahora - self.marcas[0])) + 0.05)
            self.marcas.append(time.monotonic())


class ErrorFatal(Exception):
    pass


class Cliente:
    def __init__(self, token, max_por_min=200, limite_eventos=2000):
        self.token = token
        self.local = threading.local()
        self.escritura = threading.Lock()
        self.lim = Limitador(max_por_min)
        self.limite_eventos = limite_eventos
        self.errores = RAIZ / "data/errores.jsonl"

    def sesion(self):
        if not hasattr(self.local, "s"):
            self.local.s = requests.Session()
            self.local.s.headers["X-API-Key"] = self.token
        return self.local.s

    def pedir(self, code, desde, hasta, page=1):
        """Una peticion con reintentos. Devuelve (json, None) o (None, codigo_de_error)."""
        params = {
            "from": desde.isoformat(),
            "to": hasta.isoformat(),
            "limit": self.limite_eventos,
            "page": page,
        }
        url = f"{BASE_URL}/code/{code}"
        ultimo = "agotados_los_reintentos"
        for intento in range(6):
            self.lim.esperar()
            try:
                r = self.sesion().get(url, params=params, timeout=60)
            except requests.RequestException as e:
                time.sleep(2 ** intento)
                ultimo = f"red:{type(e).__name__}"
                continue
            if r.status_code == 200:
                try:
                    return r.json(), None
                except ValueError:                       # 30 nov: la API a veces devuelve un JSON cortado; se reintenta y si sigue, se anota
                    time.sleep(2 ** intento)
                    ultimo = "respuesta_json_incompleta"
                    continue
            if r.status_code == 429:
                time.sleep(float(r.headers.get("Retry-After", 5)) + 0.5)
                continue
            if r.status_code in (401, 403):
                raise ErrorFatal(f"{r.status_code}: revisa el token y que tenga el permiso 'code'")
            if r.status_code >= 500:
                time.sleep(2 ** intento)
                ultimo = f"http_{r.status_code}"
                continue
            try:
                motivo = r.json().get("error") or r.json().get("message") or str(r.status_code)
            except ValueError:
                motivo = str(r.status_code)
            return None, str(motivo)
        return None, ultimo

    def tramo(self, code, desde, hasta):
        """Descarga un tramo completo, uniendo todas las paginas de eventos."""
        data, err = self.pedir(code, desde, hasta, page=1)
        if err:
            return None, err
        pagina = 1
        while data.get("eventos", {}).get("hasMore"):
            pagina += 1
            extra, err = self.pedir(code, desde, hasta, page=pagina)
            if err:
                return None, err
            data["eventos"]["items"].extend(extra.get("eventos", {}).get("items", []))
            data["eventos"]["hasMore"] = extra.get("eventos", {}).get("hasMore", False)
        data["eventos"]["count"] = len(data["eventos"].get("items", []))
        return data, None

    def registrar_error(self, code, desde, hasta, motivo):
        self.errores.parent.mkdir(parents=True, exist_ok=True)
        with self.escritura, self.errores.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"code": code, "desde": desde.isoformat(), "hasta": hasta.isoformat(),
                                "error": motivo}, ensure_ascii=False) + "\n")


def inicio_dia(d):
    return datetime(d.year, d.month, d.day, tzinfo=LIMA)


def existe(carpeta, base):
    return (carpeta / f"{base}.json.gz").exists() or (carpeta / f"{base}.json").exists()


def bajar_vehiculo(cliente, code, n, total, desde_dt, hasta_dt, dias, salida, dry):
    """Descarga todos los tramos de un vehiculo. Devuelve (guardados, saltados, pendientes)."""
    carpeta = salida / code
    if not dry:
        carpeta.mkdir(parents=True, exist_ok=True)
    cursor = desde_dt
    guardados = saltados = pendientes = 0
    while cursor < hasta_dt:
        fin = min(cursor + timedelta(days=dias), hasta_dt)
        base = f"{cursor:%Y%m%d}_{fin:%Y%m%d}"
        if existe(carpeta, base):
            saltados += 1
            cursor = fin
            continue
        if dry:
            pendientes += 1
            cursor = fin
            continue
        data, err = cliente.tramo(code, cursor, fin)
        if err and "range_too_large" in err and dias > 1:
            dias = max(1, dias // 2)
            print(f"  tramo demasiado grande, bajo a {dias} dia(s)")
            continue  # reintenta el mismo cursor con tramo mas corto
        if err in ("code_not_found", "code_not_unique", "invalid_code"):
            print(f"[{n}/{total}] {code}: {err}, se omite")
            cliente.registrar_error(code, cursor, fin, err)
            break
        if err:
            print(f"  {code} {cursor:%Y-%m-%d}: {err}")
            cliente.registrar_error(code, cursor, fin, err)
            cursor = fin
            continue
        archivo = carpeta / f"{base}.json.gz"
        tmp = archivo.with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as f:
            json.dump(data, f, ensure_ascii=False)
        tmp.replace(archivo)
        guardados += 1
        cursor = fin
    if not dry:
        print(f"[{n}/{total}] {code}: {guardados} tramos nuevos, {saltados} ya estaban", flush=True)
    return guardados, saltados, pendientes


def descargar(cliente, codes, desde, hasta, dias, salida, dry=False, por_minuto=60, hilos=1):
    desde_dt, hasta_dt = inicio_dia(desde), inicio_dia(hasta) + timedelta(days=1)
    args = [(cliente, c, n, len(codes), desde_dt, hasta_dt, dias, salida, dry) for n, c in enumerate(codes, 1)]
    with ThreadPoolExecutor(max_workers=max(1, hilos)) as ex:
        res = list(ex.map(lambda a: bajar_vehiculo(*a), args))
    if dry:
        pendientes = sum(r[2] for r in res)
        minutos = pendientes / max(1, por_minuto)
        print(f"Simulacion: {len(codes)} vehiculos, {pendientes} peticiones pendientes "
              f"(sin contar paginas extra de eventos), unos {minutos:.0f} min a {por_minuto}/min.")
        print("El limite de la API es compartido con todos los equipos: confirma el alcance antes de bajar.")


def leer_codes(ruta):
    codes, malos = [], []
    crudo = Path(ruta).read_bytes()
    # PowerShell guarda con "echo >" en UTF-16: se detecta y se lee bien
    texto = crudo.decode("utf-16") if crudo[:2] in (b"\xff\xfe", b"\xfe\xff") else crudo.decode("utf-8-sig")
    for linea in texto.splitlines():
        c = linea.strip().upper()
        if not c:
            continue
        (codes if CODE_RE.match(c) else malos).append(c)
    if malos:
        print(f"Se ignoran {len(malos)} codes con formato invalido, por ejemplo: {malos[:3]}")
    return list(dict.fromkeys(codes))


def main():
    cargar_env()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("codigos", nargs="?", default=str(RAIZ / "data/codigos.txt"), help="archivo con un code por linea")
    ap.add_argument("--desde", default=date(2026, 8, 31), type=date.fromisoformat, help="AAAA-MM-DD (hora de Lima)")
    ap.add_argument("--hasta", default=date(2026, 11, 1), type=date.fromisoformat, help="AAAA-MM-DD, incluido")
    ap.add_argument("--dias", type=int, default=7, help="dias por peticion (baja solo si la API dice range_too_large)")
    ap.add_argument("--por-minuto", type=int, default=60,
                    help="peticiones por minuto. La API permite 240 pero el limite es COMPARTIDO: no lo agotes")
    ap.add_argument("--simular", action="store_true", help="solo cuenta cuantas peticiones haria, sin llamar a la API")
    ap.add_argument("--hilos", type=int, default=1,
                    help="vehiculos en paralelo (la espera es del servidor; 4-8 acelera mucho sin pasar el limite)")
    ap.add_argument("--salida", default=str(RAIZ / "data/gps"))
    a = ap.parse_args()

    token = os.environ.get("MTK_API_KEY")
    if not token and not a.simular:
        sys.exit("Falta MTK_API_KEY. Ponla en un archivo .env (ver .env.example).")
    if a.hasta < a.desde:
        sys.exit("--hasta no puede ser anterior a --desde")
    codes = leer_codes(a.codigos)
    if not codes:
        sys.exit("No hay codes validos en el archivo.")
    cliente = Cliente(token or "", max_por_min=a.por_minuto)
    try:
        descargar(cliente, codes, a.desde, a.hasta, max(1, a.dias), Path(a.salida),
                  dry=a.simular, por_minuto=a.por_minuto, hilos=a.hilos)
    except ErrorFatal as e:
        sys.exit(f"Se detiene: {e}")
    except KeyboardInterrupt:
        sys.exit("Interrumpido. Al volver a correr se retoma donde quedo.")


if __name__ == "__main__":
    main()
