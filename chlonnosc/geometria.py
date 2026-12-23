"""Geometria działki w układzie płaskim (metry).

Wielokąt to lista punktów [E, N] bez powtórzonego pierwszego punktu.
Obszar dopuszczalnej zabudowy:
  * jeśli jest zainstalowana biblioteka shapely – wynik dokładny dla każdego
    kształtu działki (działka minus pasy o szerokości odsunięć wzdłuż krawędzi),
  * bez shapely – obcinanie półpłaszczyznami (dokładne dla działek wypukłych,
    dla wklęsłych wynik przybliżony i oznaczony ostrzeżeniem).
"""
from __future__ import annotations

import math
import re

try:  # biblioteka opcjonalna
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    MA_SHAPELY = True
except Exception:  # pragma: no cover - zależy od środowiska
    MA_SHAPELY = False

Punkt = list  # [E, N]


# --- kontrola danych ---------------------------------------------------------
class ZlaGeometria(ValueError):
    """Granica działki jest niepoprawna – komunikat jest dla użytkownika."""


def waliduj_punkty(pts) -> list[Punkt]:
    """Sprawdza listę punktów z zewnątrz (JSON, DXF, projekt) i zwraca oczyszczoną granicę.
    Rzuca ZlaGeometria z polskim komunikatem zamiast błędu programu."""
    if not isinstance(pts, list):
        raise ZlaGeometria("Granica działki musi być listą punktów [E, N].")
    out = []
    for i, p in enumerate(pts, start=1):
        if not isinstance(p, (list, tuple)) or len(p) < 2:
            raise ZlaGeometria(f"Punkt {i} granicy nie ma dwóch współrzędnych.")
        try:
            x, y = float(p[0]), float(p[1])
        except (TypeError, ValueError):
            raise ZlaGeometria(f"Punkt {i} granicy ma współrzędne, które nie są liczbami.")
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ZlaGeometria(f"Punkt {i} granicy ma niepoprawne współrzędne.")
        out.append([x, y])
    out = oczysc(out)
    if len(out) < 3:
        raise ZlaGeometria("Granica działki musi mieć co najmniej 3 różne punkty.")
    if powierzchnia(out) < 1e-3:
        if samoprzeciecia(out):
            raise ZlaGeometria("Granica działki przecina samą siebie (kształt „ósemki”) – sprawdź kolejność punktów.")
        raise ZlaGeometria("Granica działki ma zerową powierzchnię (punkty leżą na jednej linii).")
    return out


def _przecinaja_sie(a, b, c, d) -> bool:
    def orient(p, q, r):
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    return o1 * o2 < 0 and o3 * o4 < 0


def samoprzeciecia(pts: list[Punkt]) -> list[tuple[int, int]]:
    """Pary krawędzi, które się przecinają (granica „ósemka”). Pusta lista = granica poprawna."""
    n = len(pts)
    out = []
    if n > 400:  # duże obrysy: sprawdzenie przez shapely, jeśli jest
        if MA_SHAPELY and not Polygon(pts).is_valid:
            out.append((0, 0))
        return out
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue  # krawędzie sąsiednie przez punkt zamykający
            if _przecinaja_sie(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                out.append((i, j))
    return out


def punkt_wewnetrzny(pts: list[Punkt]) -> Punkt:
    """Punkt na pewno wewnątrz działki (środek ciężkości działki w kształcie L leży poza nią)."""
    if MA_SHAPELY:
        try:
            p = Polygon(pts)
            if not p.is_valid:
                p = p.buffer(0)
            rp = p.representative_point()
            return [rp.x, rp.y]
        except Exception:  # pragma: no cover
            pass
    c = srodek_ciezkosci(pts)
    if _w_wielokacie(c[0], c[1], pts):
        return c
    # linia pozioma przez środek: środek najdłuższego odcinka wewnątrz
    y = c[1]
    xs = []
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    xs.sort()
    odcinki = [(xs[k], xs[k + 1]) for k in range(0, len(xs) - 1, 2)]
    if odcinki:
        a, b = max(odcinki, key=lambda o: o[1] - o[0])
        return [(a + b) / 2, y]
    return c


# --- podstawowe miary --------------------------------------------------------
def oczysc(pts: list) -> list[Punkt]:
    """Usuwa zdublowane kolejne punkty i powtórzony punkt zamykający."""
    out: list[Punkt] = []
    for p in pts:
        q = [float(p[0]), float(p[1])]
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > 1e-6:
            out.append(q)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def pole_ze_znakiem(pts: list[Punkt]) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2


def powierzchnia(pts: list[Punkt]) -> float:
    return abs(pole_ze_znakiem(pts)) if len(pts) >= 3 else 0.0


def obwod(pts: list[Punkt]) -> float:
    n = len(pts)
    if n < 2:
        return 0.0
    return sum(math.dist(pts[i], pts[(i + 1) % n]) for i in range(n))


def przeciwnie_do_zegara(pts: list[Punkt]) -> list[Punkt]:
    return list(pts) if pole_ze_znakiem(pts) >= 0 else list(reversed(pts))


def srodek_ciezkosci(pts: list[Punkt]) -> Punkt:
    a = pole_ze_znakiem(pts)
    if abs(a) < 1e-12:
        return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
    cx = cy = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        c = x1 * y2 - x2 * y1
        cx += (x1 + x2) * c
        cy += (y1 + y2) * c
    return [cx / (6 * a), cy / (6 * a)]


def krawedzie(pts: list[Punkt]) -> list[dict]:
    """Lista krawędzi z długością i azymutem (0° = północ, zgodnie z zegarem)."""
    n = len(pts)
    out = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dl = math.dist(a, b)
        az = (math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])) + 360) % 360
        out.append({"nr": i, "od": a, "do": b, "dlugosc": dl, "azymut": az})
    return out


def czy_wypukly(pts: list[Punkt]) -> bool:
    n = len(pts)
    if n < 4:
        return True
    znak = 0
    for i in range(n):
        a, b, c = pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        z = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(z) < 1e-9:
            continue
        s = 1 if z > 0 else -1
        if znak == 0:
            znak = s
        elif s != znak:
            return False
    return True


def kierunek_krawedzi(pts: list[Punkt], nr_krawedzi: int) -> tuple[float, float]:
    kr = krawedzie(pts)[nr_krawedzi % len(pts)]
    return ((kr["do"][0] - kr["od"][0]) / (kr["dlugosc"] or 1), (kr["do"][1] - kr["od"][1]) / (kr["dlugosc"] or 1))


def wymiary_wzdluz(pts: list[Punkt], ux: float, uy: float) -> tuple[float, float]:
    """Wymiar wzdłuż kierunku (ux, uy) i w poprzek niego."""
    rzut_u = [p[0] * ux + p[1] * uy for p in pts]
    rzut_v = [-p[0] * uy + p[1] * ux for p in pts]
    return max(rzut_u) - min(rzut_u), max(rzut_v) - min(rzut_v)


def wymiary_prostokata_otaczajacego(pts: list[Punkt], nr_krawedzi: int) -> tuple[float, float]:
    """Szerokość (wzdłuż krawędzi frontowej) i głębokość działki."""
    ux, uy = kierunek_krawedzi(pts, nr_krawedzi)
    rzut_u = [p[0] * ux + p[1] * uy for p in pts]
    rzut_v = [-p[0] * uy + p[1] * ux for p in pts]
    return max(rzut_u) - min(rzut_u), max(rzut_v) - min(rzut_v)


# --- obszar dopuszczalnej zabudowy ------------------------------------------
def _przytnij(wielokat: list[Punkt], a: Punkt, b: Punkt, d: float) -> list[Punkt]:
    """Sutherland–Hodgman: zostaw część po lewej stronie prostej a→b przesuniętej o d do środka."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    dl = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / dl, dx / dl  # normalna w lewo (do środka dla obrysu CCW)
    c = (a[0] + nx * d) * nx + (a[1] + ny * d) * ny

    def wnetrze(p):
        return p[0] * nx + p[1] * ny >= c - 1e-9

    def przeciecie(p, q):
        fp = p[0] * nx + p[1] * ny - c
        fq = q[0] * nx + q[1] * ny - c
        t = fp / (fp - fq) if fp != fq else 0.0
        return [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]

    out: list[Punkt] = []
    n = len(wielokat)
    for i in range(n):
        p, q = wielokat[i], wielokat[(i + 1) % n]
        if wnetrze(q):
            if not wnetrze(p):
                out.append(przeciecie(p, q))
            out.append(q)
        elif wnetrze(p):
            out.append(przeciecie(p, q))
    return out


def obszar_zabudowy(pts: list[Punkt], odsuniecia: list[float]) -> dict:
    """Obszar, w którym może stanąć budynek.

    odsuniecia – odległość [m] od każdej krawędzi działki (ta sama kolejność co punkty).
    Zwraca {"wielokaty": [[...], ...], "powierzchnia": m², "metoda": str, "ostrzezenia": [...]}.
    """
    pts = oczysc(pts)
    ostrz: list[str] = []
    if len(pts) < 3:
        return {"wielokaty": [], "powierzchnia": 0.0, "metoda": "brak", "ostrzezenia": ["Brak poprawnej granicy działki."]}
    n = len(pts)
    ods = [max(0.0, float(odsuniecia[i])) if i < len(odsuniecia) else 0.0 for i in range(n)]
    if pole_ze_znakiem(pts) < 0:
        # obrys zgodny z zegarem: odwracamy punkty, a odsunięcia przypisujemy tym samym krawędziom
        pts = pts[::-1]
        ods = [ods[(n - 2 - j) % n] for j in range(n)]

    if samoprzeciecia(pts):
        ostrz.append("Granica działki przecina samą siebie (kształt „ósemki”) – sprawdź kolejność punktów. "
                     "Wynik obszaru zabudowy jest przybliżony.")
    if MA_SHAPELY:
        try:
            dz = Polygon(pts)
            if not dz.is_valid:
                dz = dz.buffer(0)
            pasy = [LineString([pts[i], pts[(i + 1) % len(pts)]]).buffer(ods[i]) for i in range(len(pts)) if ods[i] > 0]
            wynik = dz.difference(unary_union(pasy)) if pasy else dz
            geoms = getattr(wynik, "geoms", [wynik])
            wielokaty = [[list(c) for c in list(g.exterior.coords)[:-1]] for g in geoms
                         if g.geom_type == "Polygon" and not g.is_empty and g.area > 0.01]
            return {"wielokaty": wielokaty, "powierzchnia": float(wynik.area), "metoda": "shapely", "ostrzezenia": ostrz}
        except Exception:  # pragma: no cover - błąd GEOS: liczymy metodą zastępczą
            pass

    if not czy_wypukly(pts):
        w = _obszar_siatka(pts, ods)
        w["ostrzezenia"] = ostrz + w["ostrzezenia"]
        return w

    wynik = list(pts)
    for i in range(len(pts)):
        if ods[i] > 0:
            wynik = _przytnij(wynik, pts[i], pts[(i + 1) % len(pts)], ods[i])
            if not wynik:
                break
    pole = powierzchnia(wynik) if len(wynik) >= 3 else 0.0
    return {"wielokaty": [wynik] if pole > 0.01 else [], "powierzchnia": pole, "metoda": "półpłaszczyzny", "ostrzezenia": ostrz}


def _w_wielokacie(x: float, y: float, pts: list[Punkt]) -> bool:
    wew = False
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            wew = not wew
    return wew


def _odl_od_odcinka(x: float, y: float, a: Punkt, b: Punkt) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    d2 = dx * dx + dy * dy
    t = 0.0 if d2 == 0 else max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / d2))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


def _obszar_siatka(pts: list[Punkt], ods: list[float], maks_komorek: int = 60_000) -> dict:
    """Działka wklęsła bez shapely: siatka punktów (ta sama definicja co w shapely –
    odległość od każdej krawędzi ≥ odsunięcie). Wynik w postaci pasów prostokątów."""
    n = len(pts)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, y0 = min(xs), min(ys)
    szer, wys = max(xs) - x0, max(ys) - y0
    krok = max(0.1, math.sqrt(szer * wys / maks_komorek))
    nx, ny = int(szer / krok) + 1, int(wys / krok) + 1
    kraw = [(pts[i], pts[(i + 1) % n], ods[i]) for i in range(n) if ods[i] > 0]
    pasy: list[list[Punkt]] = []
    pole = 0.0
    for j in range(ny):
        y = y0 + (j + 0.5) * krok
        start = None
        for i in range(nx + 1):
            ok = False
            if i < nx:
                x = x0 + (i + 0.5) * krok
                ok = _w_wielokacie(x, y, pts) and all(_odl_od_odcinka(x, y, a, b) >= d for a, b, d in kraw)
            if ok and start is None:
                start = i
            elif not ok and start is not None:
                xa, xb, ya, yb = x0 + start * krok, x0 + i * krok, y0 + j * krok, y0 + (j + 1) * krok
                pasy.append([[xa, ya], [xb, ya], [xb, yb], [xa, yb]])
                pole += (i - start) * krok * krok
                start = None
    # scal pasy leżące jeden nad drugim o tych samych końcach (mniej wielokątów do rysunku)
    scalone: list[list[Punkt]] = []
    for p in pasy:
        for q in scalone:
            if abs(q[0][0] - p[0][0]) < 1e-9 and abs(q[1][0] - p[1][0]) < 1e-9 and abs(q[2][1] - p[0][1]) < 1e-9:
                q[2][1] = q[3][1] = p[2][1]
                break
        else:
            scalone.append([list(c) for c in p])
    return {"wielokaty": scalone, "powierzchnia": pole, "metoda": "siatka",
            "ostrzezenia": [f"Działka wklęsła – obszar zabudowy policzono na siatce {krok:.2f} m (dokładność ok. ±{krok * 100:.0f} cm "
                            "na krawędziach). Biblioteka shapely da wynik dokładny."]}


# --- WKT ------------------------------------------------------------------------
_RE_SRID = re.compile(r"SRID=(\d+);", re.I)


def wkt_na_wielokaty(wkt: str) -> tuple[list[list[Punkt]], int | None]:
    """Prosty parser WKT: POLYGON i MULTIPOLYGON (tylko pierścienie zewnętrzne)."""
    srid = None
    m = _RE_SRID.search(wkt)
    if m:
        srid = int(m.group(1))
        wkt = wkt[m.end():]
    wkt = wkt.strip()
    typ = wkt.split("(", 1)[0].strip().upper()
    if typ not in ("POLYGON", "MULTIPOLYGON"):
        raise ValueError(f"Nieobsługiwany typ geometrii: {typ or wkt[:20]}")
    tresc = wkt[wkt.index("("):]
    wielokaty: list[list[Punkt]] = []
    # pierścienie to najgłębsze nawiasy
    for pierscien in re.findall(r"\(([^()]+)\)", tresc):
        pts = []
        for para in pierscien.split(","):
            liczby = para.split()
            if len(liczby) >= 2:
                pts.append([float(liczby[0]), float(liczby[1])])
        wielokaty.append(oczysc(pts))
    if typ == "POLYGON":
        wielokaty = wielokaty[:1]
    else:
        # w MULTIPOLYGON zostaw pierścienie zewnętrzne (pierwszy w każdym wielokącie)
        zewn = []
        for blok in re.findall(r"\(\(([^()]+)\)", tresc):
            pts = [[float(v.split()[0]), float(v.split()[1])] for v in blok.split(",") if len(v.split()) >= 2]
            zewn.append(oczysc(pts))
        wielokaty = zewn or wielokaty
    return wielokaty, srid


def wielokat_na_wkt(pts: list[Punkt]) -> str:
    zam = pts + [pts[0]]
    return "POLYGON((" + ",".join(f"{x:.2f} {y:.2f}" for x, y in zam) + "))"
