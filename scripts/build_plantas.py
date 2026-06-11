"""Procesa el Excel de Plantas de Beneficio y codifica los registros a
binario comprimido (zlib) + base64, junto con los diccionarios JSON.

Salida: imprime el tamaño y deja `plants_b64` y `dicts_json` listos para
inyectar en la plantilla HTML (ver docs/REINFO_PROYECTO.md, paso 5).

Requiere: pip install pandas openpyxl
Uso:      python scripts/build_plantas.py
"""
import base64
import json
import struct
import zlib
from pathlib import Path

import pandas as pd

from utm import utm2ll

DATA = Path(__file__).resolve().parent.parent / "data"
XLSX = DATA / "plantas_beneficio.xlsx"

# Campos que se codifican como índices contra un diccionario ordenado.
FIELDS = [
    "tipo", "depto", "prov", "dist", "estado_igafom",
    "igafom_tipo", "macro", "ana", "serfor", "sernanp",
]


def load_records(xlsx_path: Path) -> list[dict]:
    """Lee el Excel, proyecta coordenadas y filtra registros válidos."""
    df = pd.read_excel(xlsx_path, header=0)
    df = df.iloc[1:].copy()  # la fila 0 es un sub-encabezado

    records = []
    for _, row in df.iterrows():
        n = pd.to_numeric(row["Unnamed: 14"], errors="coerce")
        e = pd.to_numeric(row["Unnamed: 15"], errors="coerce")
        z = pd.to_numeric(row["PUNTO/S DE FORMALIZACIÓN "], errors="coerce")
        if pd.isna(n) or pd.isna(e) or pd.isna(z) or z == 0:
            continue
        try:
            lat, lon = utm2ll(float(e), float(n), int(z))
            if not (-20 < lat < 0 and -85 < lon < -65):  # bounding box Perú
                continue
        except Exception:
            continue
        ruc = str(row["REGISTRO ÚNICO DE CONTRIBUYENTE (RUC)"]).strip().replace(".0", "")
        ruc = ruc if ruc.isdigit() else ""
        records.append({
            "ruc": ruc[:11],
            "minero": str(row["MINERO INFORMAL"])[:70],
            "tipo": str(row["TIPO DE PERSONA "]),
            "depto": str(row["UBICACIÓN GEOGRÁFICA"]),
            "prov": str(row["Unnamed: 11"]),
            "dist": str(row["Unnamed: 12"]),
            "zona": int(z),
            "estado_igafom": str(row["ESTADO ACTUAL "]),
            "igafom_tipo": str(row["INSTRUMENTOS DE GESTIÓN AMBIENTAL PRESENTADO"])[:50],
            "macro": str(row["MACRO REGIÓN DE UBICACIÓN "]).strip(),
            "ana": str(row["ANA"]),
            "serfor": str(row["SERFOR"]),
            "sernanp": str(row["SERNANP"]),
            "lat": lat,
            "lon": lon,
        })
    return records


def encode(records: list[dict]) -> tuple[str, str]:
    """Codifica registros a (base64 zlib, dicts JSON). Layout en el .md."""
    D = {f: sorted(set(r[f] for r in records)) for f in FIELDS}

    buf = bytearray()
    buf += struct.pack("<I", len(records))
    for r in records:
        ruc_b = r["ruc"].encode()[:11].ljust(11, b"0")
        minero_b = r["minero"].encode("utf-8")[:70]
        buf += ruc_b
        buf += struct.pack("B", len(minero_b))
        buf += minero_b
        buf += struct.pack(
            "<BBHBBBBBBBBff",
            D["tipo"].index(r["tipo"]),
            D["depto"].index(r["depto"]),
            D["dist"].index(r["dist"]),
            D["prov"].index(r["prov"]),
            r["zona"],
            D["estado_igafom"].index(r["estado_igafom"]),
            D["igafom_tipo"].index(r["igafom_tipo"]),
            D["macro"].index(r["macro"]),
            D["ana"].index(r["ana"]),
            D["serfor"].index(r["serfor"]),
            D["sernanp"].index(r["sernanp"]),
            r["lat"],
            r["lon"],
        )

    b64 = base64.b64encode(zlib.compress(bytes(buf), 9)).decode()
    dicts_json = json.dumps(D, ensure_ascii=False, separators=(",", ":"))
    return b64, dicts_json


def main() -> None:
    if not XLSX.exists():
        raise SystemExit(f"No se encontró el Excel: {XLSX}")
    records = load_records(XLSX)
    b64, dicts_json = encode(records)
    print(f"Registros válidos: {len(records)}")
    print(f"base64 comprimido: {len(b64) / 1024:.1f} KB")
    print(f"diccionarios JSON: {len(dicts_json) / 1024:.1f} KB")
    # TODO(pipeline): inyectar b64 + dicts_json en la plantilla HTML.
    # Ver docs/REINFO_PROYECTO.md paso 5 (extracción de plantilla pendiente).


if __name__ == "__main__":
    main()
