"""Przeliczanie współrzędnych: PUWG 1992 (EPSG:2180), PUWG 2000 (EPSG:2176–2179) ↔ WGS84.

Odwzorowanie Gaussa–Krügera na elipsoidzie GRS80 (wzory szeregowe wg Snydera,
"Map Projections – A Working Manual"). Dokładność w pasie odwzorowania jest
rzędu milimetrów do centymetrów – wystarczająca do wyświetlania na mapie
i zapytań do usług. Obliczenia powierzchni wykonujemy zawsze w układzie
płaskim (metry), bez przeliczania.

Wewnętrznie używamy kolejności (E, N) = (wschód, północ).
"""
from __future__ import annotations

import math

A_GRS80 = 6378137.0
F_GRS80 = 1 / 298.257222101

UKLADY = {
    2180: {"lon0": 19.0, "k0": 0.9993, "fe": 500000.0, "fn": -5300000.0, "nazwa": "PUWG 1992"},
    2176: {"lon0": 15.0, "k0": 0.999923, "fe": 5500000.0, "fn": 0.0, "nazwa": "PUWG 2000 strefa 5"},
    2177: {"lon0": 18.0, "k0": 0.999923, "fe": 6500000.0, "fn": 0.0, "nazwa": "PUWG 2000 strefa 6"},
    2178: {"lon0": 21.0, "k0": 0.999923, "fe": 7500000.0, "fn": 0.0, "nazwa": "PUWG 2000 strefa 7"},
    2179: {"lon0": 24.0, "k0": 0.999923, "fe": 8500000.0, "fn": 0.0, "nazwa": "PUWG 2000 strefa 8"},
}

_e2 = F_GRS80 * (2 - F_GRS80)
_ep2 = _e2 / (1 - _e2)
_e4, _e6 = _e2 ** 2, _e2 ** 3


def _m(phi: float) -> float:
    """Długość łuku południka od równika do szerokości phi [rad]."""
    return A_GRS80 * (
        (1 - _e2 / 4 - 3 * _e4 / 64 - 5 * _e6 / 256) * phi
        - (3 * _e2 / 8 + 3 * _e4 / 32 + 45 * _e6 / 1024) * math.sin(2 * phi)
        + (15 * _e4 / 256 + 45 * _e6 / 1024) * math.sin(4 * phi)
        - (35 * _e6 / 3072) * math.sin(6 * phi)
    )


def wgs84_na_plaski(lat: float, lon: float, epsg: int = 2180) -> tuple[float, float]:
    """Szerokość i długość geograficzna [°] → (E, N) w metrach."""
    p = UKLADY[epsg]
    phi, lam = math.radians(lat), math.radians(lon)
    lam0 = math.radians(p["lon0"])
    n = A_GRS80 / math.sqrt(1 - _e2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = _ep2 * math.cos(phi) ** 2
    a = (lam - lam0) * math.cos(phi)
    k0 = p["k0"]
    e = k0 * n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * _ep2) * a ** 5 / 120)
    nn = k0 * (_m(phi) + n * math.tan(phi) * (
        a * a / 2 + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24
        + (61 - 58 * t + t * t + 600 * c - 330 * _ep2) * a ** 6 / 720))
    return e + p["fe"], nn + p["fn"]


def plaski_na_wgs84(e: float, n: float, epsg: int = 2180) -> tuple[float, float]:
    """(E, N) w metrach → (szerokość, długość) [°]."""
    p = UKLADY[epsg]
    k0 = p["k0"]
    x = e - p["fe"]
    y = n - p["fn"]
    m = y / k0
    mu = m / (A_GRS80 * (1 - _e2 / 4 - 3 * _e4 / 64 - 5 * _e6 / 256))
    e1 = (1 - math.sqrt(1 - _e2)) / (1 + math.sqrt(1 - _e2))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu)
            + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    c1 = _ep2 * math.cos(phi1) ** 2
    t1 = math.tan(phi1) ** 2
    n1 = A_GRS80 / math.sqrt(1 - _e2 * math.sin(phi1) ** 2)
    r1 = A_GRS80 * (1 - _e2) / (1 - _e2 * math.sin(phi1) ** 2) ** 1.5
    d = x / (n1 * k0)
    phi = phi1 - (n1 * math.tan(phi1) / r1) * (
        d * d / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * _ep2) * d ** 4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * _ep2 - 3 * c1 * c1) * d ** 6 / 720)
    lam = math.radians(p["lon0"]) + (
        d - (1 + 2 * t1 + c1) * d ** 3 / 6
        + (5 - 2 * c1 + 28 * t1 - 3 * c1 * c1 + 8 * _ep2 + 24 * t1 * t1) * d ** 5 / 120) / math.cos(phi1)
    return math.degrees(phi), math.degrees(lam)


def zgadnij_uklad(e: float, n: float) -> int | None:
    """Rozpoznaje układ po zakresie współrzędnych (dla plików DXF od geodety).

    W PUWG 2000 pierwsza cyfra wschodniej współrzędnej to numer strefy (5–8),
    a północna leży w zakresie ok. 5,4–6,1 mln m. W PUWG 1992 obie współrzędne
    mieszczą się w zakresie ok. 100 tys.–900 tys. m. Zwraca None dla
    współrzędnych lokalnych (np. rysunek w okolicach 0,0).
    """
    if 5_000_000 <= n <= 6_200_000 and 5_000_000 <= e < 9_000_000:
        strefa = int(e // 1_000_000)
        return {5: 2176, 6: 2177, 7: 2178, 8: 2179}.get(strefa)
    if 100_000 <= e <= 900_000 and 100_000 <= n <= 900_000:
        return 2180
    return None


def przelicz(punkty: list[list[float]], z_epsg: int, na_epsg: int) -> list[list[float]]:
    """Przelicza listę punktów (E, N) między układami płaskimi."""
    if z_epsg == na_epsg:
        return [list(p) for p in punkty]
    wynik = []
    for e, n in punkty:
        lat, lon = plaski_na_wgs84(e, n, z_epsg)
        wynik.append(list(wgs84_na_plaski(lat, lon, na_epsg)))
    return wynik
