# -*- coding: utf-8 -*-
"""Parchea index.html corrigiendo registros con coordenadas en el oceano.

Detecta registros cuyas lat/lon caen mas de BUFFER grados al oeste de la
costa peruana del Pacifico (claramente en el mar, no puntos costeros
legitimos), intenta zonas UTM alternativas (17/18/19) y parchea los bytes
de lat/lon en el blob base64 incrustado en el HTML.

Los registros sin correccion valida se excluyen poniendo lat=lon=0
(el motor JS los omite al estar fuera del bounding box de Peru).

Uso: python scripts/fix_ocean_coords.py [--dry-run]
"""
import base64
import re
import struct
import sys
import zlib
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "index.html"
XLSX = ROOT / "data" / "plantas_beneficio.xlsx"

sys.path.insert(0, str(ROOT / "scripts"))
from utm import utm2ll

# Longitud de la costa peruana del Pacifico verificada contra ciudades reales
COAST = [
    (-2.0, -81.6), (-4.0, -81.2), (-5.0, -81.1), (-6.0, -80.6),
    (-7.0, -79.8), (-8.0, -79.0), (-9.0, -78.5), (-10.0, -78.0),
    (-11.0, -77.7), (-12.0, -77.2), (-13.0, -76.6), (-13.7, -76.2),
    (-14.5, -75.7), (-15.5, -74.7), (-15.85, -74.2), (-16.6, -72.7),
    (-17.0, -72.1), (-17.6, -71.3), (-18.5, -70.4), (-20.0, -70.2),
]
BUFFER = 1.5   # grados: solo flagear si esta >1.5 deg al oeste de la costa


def coast_lon_at(lat: float) -> float:
    for i in range(len(COAST) - 1):
        la0, lo0 = COAST[i]
        la1, lo1 = COAST[i + 1]
        if la0 >= lat >= la1:
            t = (lat - la0) / (la1 - la0)
            return lo0 + t * (lo1 - lo0)
    return -70.0  # default conservador (interior del pais)


def clearly_ocean(lat: float, lon: float) -> bool:
    """True solo si el punto esta claramente en el Pacifico (>BUFFER deg de la costa)."""
    if not (-21.0 < lat < 0.0 and -83.0 < lon < -65.0):
        return False
    return lon < coast_lon_at(lat) - BUFFER


def in_peru_land(lat: float, lon: float) -> bool:
    """True si el punto esta en tierra peruana (no claramente en el oceano)."""
    if not (-21.0 < lat < 0.0 and -83.0 < lon < -65.0):
        return False
    return lon > coast_lon_at(lat)


def try_zones(e: float, n: float, z_orig: int):
    """Devuelve (lat, lon, zone) con la primera zona que da un punto en tierra."""
    for z in [z_orig, 18, 17, 19]:
        try:
            la, lo = utm2ll(e, n, z)
            if in_peru_land(la, lo):
                return la, lo, z
        except Exception:
            pass
    return None


def parse_records(data: bytes) -> list[dict]:
    """Parsea el buffer binario; devuelve lista con offsets de lat/lon."""
    n_rec = struct.unpack_from("<I", data, 0)[0]
    offset = 4
    fmt = "<BBHBBBBBBBBff"
    fmt_sz = struct.calcsize(fmt)
    records = []
    for _ in range(n_rec):
        offset += 11                          # RUC fijo 11 bytes
        name_len = data[offset]
        offset += 1 + name_len
        lat_off = offset + 12                 # 2B+H+8B = 12 bytes de indices antes de lat
        lon_off = lat_off + 4
        lat, lon = struct.unpack_from("<ff", data, lat_off)
        offset += fmt_sz
        records.append({"lat": lat, "lon": lon, "lat_off": lat_off, "lon_off": lon_off})
    return records


def main(dry_run: bool = False) -> None:
    html = HTML.read_text(encoding="utf-8")

    m = re.search(r"B64=.([A-Za-z0-9+/=]{50000,}).", html)
    if not m:
        sys.exit("ERROR: no se encontro B64 en index.html")

    blob_b64 = m.group(1)
    print(f"Blob B64: {len(blob_b64):,} chars")

    raw = zlib.decompress(base64.b64decode(blob_b64))
    records = parse_records(raw)
    print(f"Registros: {len(records)}")

    ocean_idx = [i for i, r in enumerate(records) if clearly_ocean(r["lat"], r["lon"])]
    print(f"Claramente en el oceano (>{BUFFER} deg de costa): {len(ocean_idx)}")
    if not ocean_idx:
        print("Nada que corregir.")
        return
    for i in ocean_idx:
        r = records[i]
        c = coast_lon_at(r["lat"])
        print(f"  [{i}] lat={r['lat']:.4f} lon={r['lon']:.4f}  costa~{c:.2f}  delta={r['lon']-c:.2f}")

    # Cargar Excel — misma lista valida que build_plantas.py
    print("Cargando Excel...")
    df = pd.read_excel(XLSX, header=0).iloc[1:].copy()
    valid_rows = []
    for _, row in df.iterrows():
        n = pd.to_numeric(row.iloc[14], errors="coerce")
        e = pd.to_numeric(row.iloc[15], errors="coerce")
        z = pd.to_numeric(row.iloc[13], errors="coerce")
        if any(pd.isna(v) for v in [n, e, z]) or z == 0:
            continue
        try:
            la, lo = utm2ll(float(e), float(n), int(z))
            if -20 < la < 0 and -85 < lo < -65:
                valid_rows.append((float(e), float(n), int(z), str(row.iloc[0])[:60]))
        except Exception:
            pass

    raw_ba = bytearray(raw)
    fixed = removed = 0

    for idx in ocean_idx:
        rec = records[idx]
        e, n, z, name = valid_rows[idx]
        result = try_zones(e, n, z)
        if result:
            new_lat, new_lon, new_z = result
            print(f"  [{idx}] CORREGIDO z={z}->{new_z}: "
                  f"({rec['lat']:.4f},{rec['lon']:.4f}) -> ({new_lat:.4f},{new_lon:.4f})  {name[:50]}")
            if not dry_run:
                struct.pack_into("<f", raw_ba, rec["lat_off"], new_lat)
                struct.pack_into("<f", raw_ba, rec["lon_off"], new_lon)
            fixed += 1
        else:
            print(f"  [{idx}] EXCLUIDO (sin zona valida): {name[:50]}")
            if not dry_run:
                struct.pack_into("<f", raw_ba, rec["lat_off"], 0.0)
                struct.pack_into("<f", raw_ba, rec["lon_off"], 0.0)
            removed += 1

    if dry_run:
        print(f"\n[DRY RUN] Corregiran={fixed}, excluiran={removed}. HTML no modificado.")
        return

    new_b64 = base64.b64encode(zlib.compress(bytes(raw_ba), 9)).decode()
    new_html = html.replace(blob_b64, new_b64, 1)
    if new_html == html:
        sys.exit("ERROR: no se pudo reemplazar el blob en el HTML")

    HTML.write_text(new_html, encoding="utf-8")
    print(f"\nindex.html actualizado. Corregidos={fixed}, excluidos={removed}.")


if __name__ == "__main__":
    main(dry_run="--dry-run" in sys.argv)
