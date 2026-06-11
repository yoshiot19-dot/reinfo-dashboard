"""Lectura de shapefiles del Catastro Minero (CMI_WGS84_*S) y simplificación.

Lee polígonos (.shp) y atributos (.dbf) sin dependencias externas y aplica
Ramer-Douglas-Peucker para reducir vértices antes de embeber en el HTML.
"""
import math
import struct

ESTADOS_CAT = ["TITULADO", "TRAMITE", "EXTINGUIDO", "BLOQUEADO", "OTROS"]


def read_shp(path: str) -> list[dict]:
    """Lee geometrías de un .shp (solo polígonos: tipos 5, 15, 25)."""
    shapes = []
    with open(path, "rb") as f:
        header = f.read(100)
        file_len = struct.unpack(">i", header[24:28])[0] * 2
        f.seek(100)
        pos = 100
        while pos < file_len - 8:
            try:
                hdr = f.read(8)
                if len(hdr) < 8:
                    break
                content_len = struct.unpack(">i", hdr[4:8])[0] * 2
                pos += 8
                content = f.read(content_len)
                pos += content_len
                if len(content) < 44:
                    continue
                stype = struct.unpack("<i", content[0:4])[0]
                if stype not in (5, 15, 25):
                    continue
                num_parts = struct.unpack("<i", content[36:40])[0]
                num_points = struct.unpack("<i", content[40:44])[0]
                off = 44
                parts = [
                    struct.unpack("<i", content[off + i * 4 : off + i * 4 + 4])[0]
                    for i in range(num_parts)
                ]
                off += num_parts * 4
                points = [
                    struct.unpack("<2d", content[off + i * 16 : off + i * 16 + 16])
                    for i in range(num_points)
                ]
                shapes.append({"parts": parts, "points": points})
            except Exception:
                break
    return shapes


def read_dbf(path: str) -> list[dict]:
    """Lee registros de atributos de un .dbf (encoding latin-1)."""
    with open(path, "rb") as f:
        f.read(4)
        num_records = struct.unpack("<I", f.read(4))[0]
        header_size = struct.unpack("<H", f.read(2))[0]
        record_size = struct.unpack("<H", f.read(2))[0]
        f.read(20)
        fields = []
        while True:
            b = f.read(1)
            if b == b"\r":
                break
            name = (b + f.read(10)).rstrip(b"\x00").decode("latin-1")
            f.read(1)  # field type
            f.read(4)
            length = struct.unpack("B", f.read(1))[0]
            f.read(15)
            fields.append((name, length))
        f.seek(header_size)
        records = []
        for _ in range(num_records):
            if f.read(1) == b"*":  # registro borrado
                f.read(record_size - 1)
                continue
            rec = {}
            for name, length in fields:
                rec[name] = f.read(length).decode("latin-1").strip()
            records.append(rec)
    return records


def rdp(pts: list, tol: float) -> list:
    """Simplificación de polilínea Ramer-Douglas-Peucker."""
    if len(pts) <= 2:
        return pts
    dmax = 0
    idx = 0
    end = len(pts) - 1
    x0, y0 = pts[0]
    x1, y1 = pts[end]
    dx = x1 - x0
    dy = y1 - y0
    denom = dx * dx + dy * dy
    for i in range(1, end):
        xi, yi = pts[i]
        if denom == 0:
            d = math.sqrt((xi - x0) ** 2 + (yi - y0) ** 2)
        else:
            t = max(0, min(1, ((xi - x0) * dx + (yi - y0) * dy) / denom))
            d = math.sqrt((xi - x0 - t * dx) ** 2 + (yi - y0 - t * dy) ** 2)
        if d > dmax:
            dmax, idx = d, i
    if dmax > tol:
        return rdp(pts[: idx + 1], tol)[:-1] + rdp(pts[idx:], tol)
    return [pts[0], pts[end]]
