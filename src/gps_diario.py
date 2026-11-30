"""Convierte los JSON del API (data/gps/<codigo>/*.json.gz) en una tabla diaria por vehiculo.
Salida: data/procesado/gps_diario.csv  (una fila por vehiculo y dia, hora de Lima).
Cada segmento 'drive'/'stop' se reparte entre los dias que cruza; los km se asignan al dia de inicio del viaje.
Los dias sin ningun segmento quedan con cobertura 0 (= sin datos; NO se interpreta como inactividad)."""
import gzip, json, sys
from pathlib import Path
import numpy as np, pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
GPS = RAIZ / "data/gps"; SALIDA = RAIZ / "data/procesado/gps_diario.csv"
LIMA = "America/Lima"
HORA_INI_NOCHE, HORA_FIN_NOCHE = 22, 6     # "trabajo nocturno" = manejo entre 22:00 y 06:00 (hora Lima)
TIPOS_EVENTO = {"Posible Manipulacion": "ev_manip", "Frenado brusco": "ev_frenado", "Aceleracion brusca": "ev_acel",
                "Giro brusco": "ev_giro", "Crash Detection": "ev_crash", "Energía Externa Desconectada": "ev_energia",
                "Error Cobertura": "ev_cobertura"}
# Millennium (29 nov): "Posible Manipulacion" sola no dice nada del cliente. Solo cuenta como senal si en el mismo
# vehiculo le sigue una desconexion de energia dentro de 60 s: casi seguro alguien desconecto el GPS.
SEG_CADENA = 60
# Auditoria 30 nov: el campo "timestamp" de los recorridos viene adelantado 5 h respecto de la hora real.
# La hora real es la del campo "formatted" (y la de las posiciones): con ella la flota casi no maneja a las 3-4 a. m.
# y tiene su pico de 5 a 8 p. m. Los eventos ("time") si vienen en UTC real y no se corrigen.
DESFASE_TS = 5 * 3600
KM_MIN_VIAJE = 0.5      # movimientos de menos de 500 m (acomodar el auto, ruido del GPS) no cuentan como viaje

def km(it):
    for s in it.get("stats", []):
        if s.get("key") == "distance":
            try: return float(str(s["value"]).split()[0])
            except ValueError: return 0.0
    return 0.0

def vmax(it):
    for s in it.get("stats", []):
        if s.get("key") == "speed_max":
            try: return float(str(s["value"]).split()[0])
            except ValueError: return np.nan
    return np.nan

def repartir(t0, t1):
    """Reparte [t0,t1] (epoch UTC) por dia de Lima -> lista (fecha, segundos)."""
    a, b = pd.Timestamp(t0, unit="s", tz="UTC").tz_convert(LIMA), pd.Timestamp(t1, unit="s", tz="UTC").tz_convert(LIMA)
    out = []
    while a < b:
        fin = min(b, (a.normalize() + pd.Timedelta(days=1)))
        out.append((a.normalize().tz_localize(None), (fin - a).total_seconds())); a = fin
    return out

def noche(a, fin):
    """Segundos de [a, fin) (mismo dia, hora Lima) que caen entre 22:00 y 06:00."""
    d0 = a.normalize(); tramos = [(d0, d0 + pd.Timedelta(hours=HORA_FIN_NOCHE)), (d0 + pd.Timedelta(hours=HORA_INI_NOCHE), d0 + pd.Timedelta(days=1))]
    return sum(max(0.0, (min(fin, y) - max(a, x)).total_seconds()) for x, y in tramos)

def repartir_noche(t0, t1):
    a, b = pd.Timestamp(t0, unit="s", tz="UTC").tz_convert(LIMA), pd.Timestamp(t1, unit="s", tz="UTC").tz_convert(LIMA)
    out = []
    while a < b:
        fin = min(b, (a.normalize() + pd.Timedelta(days=1)))
        out.append((a.normalize().tz_localize(None), noche(a, fin))); a = fin
    return out

def procesar(code):
    segs, evs, vistos, vev = [], [], set(), set()
    for f in sorted((GPS / code).glob("*.json.gz")):
        d = json.load(gzip.open(f, "rt", encoding="utf-8"))
        for it in d["historial"]["items"]:
            if it["status"] not in ("drive", "stop"): continue
            t0, t1 = it["start"]["time"]["timestamp"] - DESFASE_TS, it["end"]["time"]["timestamp"] - DESFASE_TS
            k = (it["status"], t0)
            if k in vistos or t1 < t0: continue
            vistos.add(k); segs.append((it["status"], t0, t1, km(it), vmax(it)))
        for e in d["eventos"]["items"]:
            if e["id"] in vev: continue
            vev.add(e["id"]); evs.append((e["type"], (e.get("message") or "").strip(), e["time"]))
    filas = {}
    def fila(dia): return filas.setdefault(dia, dict(vehiculo=code, fecha=dia, seg_mov=0., seg_noche=0., seg_par=0., km=0., viajes=0, par_max_h=0., vel_max=np.nan))
    for st, t0, t1, k_, v_ in segs:
        for dia, s in repartir(t0, t1):
            r = fila(dia)
            if st == "drive": r["seg_mov"] += s
            else: r["seg_par"] += s; r["par_max_h"] = max(r["par_max_h"], s / 3600)
        if st == "drive":
            for dia, s in repartir_noche(t0, t1): fila(dia)["seg_noche"] += s
            dia0 = pd.Timestamp(t0, unit="s", tz="UTC").tz_convert(LIMA).normalize().tz_localize(None)
            r = fila(dia0); r["km"] += k_; r["viajes"] += int(k_ >= KM_MIN_VIAJE)
            r["vel_max"] = np.nanmax([r["vel_max"], v_]) if not np.isnan(v_) else r["vel_max"]
    manip = sorted(pd.Timestamp(t) for _, m, t in evs if m == "Posible Manipulacion")
    for _, m, t in evs:                                   # cadena manipulacion -> energia desconectada en <= 60 s
        if m != "Energía Externa Desconectada": continue
        te = pd.Timestamp(t); i = np.searchsorted(manip, te, side="right")
        if i and (te - manip[i - 1]).total_seconds() <= SEG_CADENA:
            r = fila(te.tz_localize("UTC").tz_convert(LIMA).normalize().tz_localize(None))
            r["ev_desconexion"] = r.get("ev_desconexion", 0) + 1
    for tipo, msg, t in evs:
        dia = pd.Timestamp(t, tz="UTC").tz_convert(LIMA).normalize().tz_localize(None)   # eventos vienen en UTC
        r = fila(dia)
        col = TIPOS_EVENTO.get(msg) or ("ev_exceso_vel" if tipo == "overspeed" else "ev_noct" if tipo == "night_driving"
                                        else "ev_offline" if tipo == "offline_duration" else "ev_otro")
        r[col] = r.get(col, 0) + 1
    return pd.DataFrame(filas.values())

CACHE = RAIZ / "data/procesado/gps_diario_vehiculos_v4"   # v4: corrige desfase de 5 h y viajes >= 0.5 km
COLS_EV = ["ev_manip", "ev_frenado", "ev_acel", "ev_giro", "ev_crash", "ev_energia", "ev_cobertura", "ev_desconexion",
           "ev_exceso_vel", "ev_noct", "ev_offline", "ev_otro"]

def al_dia(code, f):
    """El cache sirve si existe y es mas nuevo que todo lo descargado de ese vehiculo
    (si la descarga sigue en curso, el vehiculo se vuelve a procesar)."""
    if not f.exists(): return False
    crudos = list((GPS / code).glob("*.json.gz"))
    return not crudos or f.stat().st_mtime >= max(x.stat().st_mtime for x in crudos)

def main(codigos=None, max_seg=None):
    """Procesa cada vehiculo una sola vez (queda en cache) y une todo en gps_diario.csv.
    Es reanudable: si se corta o se pasa de `max_seg`, la siguiente corrida sigue donde quedo."""
    import time
    t0 = time.time(); CACHE.mkdir(parents=True, exist_ok=True)
    codigos = codigos or sorted(p.name for p in GPS.iterdir() if p.is_dir())
    hechos = 0
    for c in codigos:
        f = CACHE / f"{c}.csv"
        if al_dia(c, f): continue
        if max_seg and time.time() - t0 > max_seg: break
        df = procesar(c)
        if df.empty:                                       # vehiculo sin segmentos en lo descargado
            df = pd.DataFrame(columns=["vehiculo", "fecha", "seg_mov", "seg_noche", "seg_par", "km", "viajes", "par_max_h", "vel_max"])
        df.to_csv(f, index=False); hechos += 1
    pendientes = [c for c in codigos if not al_dia(c, CACHE / f"{c}.csv")]
    listos = [pd.read_csv(CACHE / f"{c}.csv", parse_dates=["fecha"]) for c in codigos if (CACHE / f"{c}.csv").exists()]
    listos = [x for x in listos if len(x)]
    if listos:
        out = pd.concat(listos, ignore_index=True)
        for c in COLS_EV:
            if c not in out: out[c] = 0
        out[COLS_EV] = out[COLS_EV].fillna(0)
        out["cobertura"] = ((out.seg_mov + out.seg_par) / 86400).clip(upper=1)
        out.to_csv(SALIDA, index=False)
    print(f"procesados ahora: {hechos} | listos: {len(listos)} | pendientes: {len(pendientes)}")
    return pendientes

if __name__ == "__main__":
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ms = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--max-seg=")), None)
    main(args or None, ms)
