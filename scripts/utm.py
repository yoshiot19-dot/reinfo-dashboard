"""Conversión de coordenadas UTM WGS84 → lat/lon (hemisferio sur).

Usado por el pipeline de regeneración para proyectar los puntos de los
Excel (zonas UTM 17/18/19 S) a coordenadas geográficas para el mapa.
"""
import math


def utm2ll(e: float, n: float, zone: int) -> tuple[float, float]:
    """Convierte UTM WGS84 a (lat, lon). zone = 17, 18 o 19. Hemisferio sur.

    Devuelve la latitud y longitud redondeadas a 5 decimales (~1 m).
    """
    a = 6378137.0
    f = 1 / 298.257223563
    b = a * (1 - f)
    e2 = 1 - (b / a) ** 2
    ep2 = e2 / (1 - e2)
    k0 = 0.9996
    x = e - 500000.0
    y = n - 10000000.0  # falso norte del hemisferio sur
    lon0 = math.radians((zone - 1) * 6 - 180 + 3)
    M = y / k0
    mu = M / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    phi1 = (
        mu
        + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
        + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
        + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
    )
    N1 = a / math.sqrt(1 - e2 * math.sin(phi1) ** 2)
    T1 = math.tan(phi1) ** 2
    C1 = ep2 * math.cos(phi1) ** 2
    R1 = a * (1 - e2) / (1 - e2 * math.sin(phi1) ** 2) ** 1.5
    D = x / (N1 * k0)
    lat = phi1 - (N1 * math.tan(phi1) / R1) * (
        D ** 2 / 2 - (5 + 3 * T1 + 10 * C1 - 4 * C1 ** 2 - 9 * ep2) * D ** 4 / 24
    )
    lon_r = (
        D
        - (1 + 2 * T1 + C1) * D ** 3 / 6
        + (5 - 2 * C1 + 28 * T1 - 3 * C1 ** 2 + 8 * ep2 + 24 * T1 ** 2) * D ** 5 / 120
    ) / math.cos(phi1)
    return round(math.degrees(lat), 5), round(math.degrees(lon0 + lon_r), 5)
