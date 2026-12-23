"""Połączenia z usługami GUGiK: ULDK, WMS (GetCapabilities, GetFeatureInfo), NMT.

Każda odpowiedź jest zapisywana w folderze cache/, więc ponowne otwarcie
projektu działa szybciej i bez sieci. Błędy sieci zamieniamy na czytelne
komunikaty (wyjątek BladUslugi), aplikacja nigdy nie powinna się przez nie wysypać.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import xml.etree.ElementTree as ET

from . import konfiguracja as K
from .geometria import oczysc, powierzchnia, wkt_na_wielokaty
from .uklady import plaski_na_wgs84, wgs84_na_plaski

try:
    import requests
except Exception:  # pragma: no cover
    requests = None


class BladUslugi(Exception):
    """Usługa niedostępna albo zwróciła błąd – komunikat jest dla użytkownika."""


# --- cache -------------------------------------------------------------------
def _klucz(url: str, params: dict) -> str:
    return hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()


def _pobierz(url: str, params: dict, binarnie: bool = False, cache: bool = True):
    K.KATALOG_CACHE.mkdir(exist_ok=True)
    plik = K.KATALOG_CACHE / (_klucz(url, params) + (".bin" if binarnie else ".txt"))
    if cache and plik.exists() and time.time() - plik.stat().st_mtime < K.CACHE_DNI * 86400:
        return plik.read_bytes() if binarnie else plik.read_text(encoding="utf-8")
    if requests is None:
        raise BladUslugi("Brak biblioteki requests – zainstaluj zależności z requirements.txt.")
    try:
        r = requests.get(url, params=params, timeout=K.TIMEOUT_S,
                         headers={"User-Agent": "chlonnosc-dzialki/1.0 (projekt studencki)"})
    except requests.RequestException as e:
        raise BladUslugi(f"Nie udało się połączyć z usługą ({url.split('/')[2]}). Sprawdź internet. Szczegóły: {e.__class__.__name__}")
    if r.status_code != 200:
        raise BladUslugi(f"Usługa {url.split('/')[2]} zwróciła błąd HTTP {r.status_code}.")
    if binarnie:
        dane = r.content
        if cache:
            plik.write_bytes(dane)
        return dane
    r.encoding = r.encoding or "utf-8"
    tekst = r.text
    if cache and tekst.strip():
        plik.write_text(tekst, encoding="utf-8")
    return tekst


# --- ULDK ----------------------------------------------------------------------
POLA = ["geom_wkt", "teryt", "voivodeship", "county", "commune", "region", "parcel"]


def parsuj_odpowiedz_uldk(tekst: str) -> list[dict]:
    """Odpowiedź ULDK: pierwsza linia to status (0 / liczba wyników / -1 błąd),
    kolejne linie to rekordy z polami rozdzielonymi znakiem |."""
    linie = [l.strip() for l in tekst.strip().splitlines() if l.strip()]
    if not linie:
        raise BladUslugi("ULDK zwróciła pustą odpowiedź.")
    status = linie[0]
    if status.startswith("-1"):
        opis = status.split(" ", 1)[1] if " " in status else "brak wyników"
        raise BladUslugi(f"ULDK: {opis.strip() or 'nie znaleziono działki'}.")
    rekordy = []
    for linia in linie[1:]:
        pola = linia.split("|")
        if not any("POLYGON" in p.upper() for p in pola):
            continue
        rek = dict(zip(POLA, pola + [""] * (len(POLA) - len(pola))))
        rekordy.append(rek)
    if not rekordy:
        raise BladUslugi("Nie znaleziono działki o podanym numerze.")
    return rekordy


def _rekord_na_dzialke(rek: dict) -> dict:
    wielokaty, srid = wkt_na_wielokaty(rek["geom_wkt"])
    srid = srid or 2180
    pts = max(wielokaty, key=powierzchnia)
    pts = _popraw_kolejnosc_osi(oczysc(pts), srid)
    return {
        "zrodlo": "ULDK GUGiK",
        "teryt": rek.get("teryt", ""),
        "wojewodztwo": rek.get("voivodeship", ""),
        "powiat": rek.get("county", ""),
        "gmina": rek.get("commune", ""),
        "obreb": rek.get("region", ""),
        "numer": rek.get("parcel", ""),
        "epsg": srid,
        "punkty": oczysc(pts),
        "wiele_czesci": len(wielokaty) > 1,
        "pobrano": time.strftime("%Y-%m-%d %H:%M"),
    }


def _w_polsce(lat: float, lon: float) -> bool:
    return 48.5 <= lat <= 55.5 and 13.5 <= lon <= 24.5


def _popraw_kolejnosc_osi(pts: list, srid: int) -> list:
    """Zabezpieczenie: jeśli po przeliczeniu działka nie leży w Polsce,
    usługa podała osie w odwrotnej kolejności (N, E) – zamieniamy je."""
    if srid == 4326 or not pts:
        return pts
    e = sum(p[0] for p in pts) / len(pts)
    n = sum(p[1] for p in pts) / len(pts)
    try:
        if _w_polsce(*plaski_na_wgs84(e, n, srid)):
            return pts
        if _w_polsce(*plaski_na_wgs84(n, e, srid)):
            return [[p[1], p[0]] for p in pts]
    except (ValueError, KeyError, ZeroDivisionError):
        pass
    return pts


_RE_ID = re.compile(r"^\d{6}_\d\.\d{4}\.")


def szukaj_dzialki(zapytanie: str) -> list[dict]:
    """Szuka działki po pełnym identyfikatorze (np. 302101_2.0001.123/4)
    albo po nazwie obrębu i numerze (np. „Tomiczki 610”).
    Kilka identyfikatorów rozdzielonych przecinkami → działki łączone (GetAggregateArea)."""
    z = re.sub(r"\s+", " ", zapytanie.strip())
    if not z:
        raise BladUslugi("Podaj numer działki, np. „Tomiczki 610” albo pełny identyfikator.")
    czesci = [c.strip() for c in z.split(",") if c.strip()]
    if len(czesci) > 1 and all(_RE_ID.match(c) for c in czesci):
        tekst = _pobierz(K.ULDK_URL, {"request": "GetAggregateArea", "id": ",".join(czesci), "result": "geom_wkt"})
        rek = parsuj_odpowiedz_uldk(tekst)[0]
        dz = _rekord_na_dzialke({"geom_wkt": rek["geom_wkt"]})
        dz.update({"teryt": ",".join(czesci), "numer": " + ".join(c.split(".")[-1] for c in czesci)})
        return [dz]
    zadanie = "GetParcelById" if _RE_ID.match(z) else "GetParcelByIdOrNr"
    tekst = _pobierz(K.ULDK_URL, {"request": zadanie, "id": z, "result": K.ULDK_POLA})
    return [_rekord_na_dzialke(r) for r in parsuj_odpowiedz_uldk(tekst)]


def dzialka_w_punkcie(lat: float, lon: float) -> dict:
    e, n = wgs84_na_plaski(lat, lon, 2180)
    try:
        tekst = _pobierz(K.ULDK_URL, {"request": "GetParcelByXY", "xy": f"{e:.2f},{n:.2f}", "result": K.ULDK_POLA})
        return _rekord_na_dzialke(parsuj_odpowiedz_uldk(tekst)[0])
    except BladUslugi:
        # zapasowo odwrotna kolejność osi
        tekst = _pobierz(K.ULDK_URL, {"request": "GetParcelByXY", "xy": f"{n:.2f},{e:.2f}", "result": K.ULDK_POLA})
        return _rekord_na_dzialke(parsuj_odpowiedz_uldk(tekst)[0])


# --- WMS ---------------------------------------------------------------------------
def warstwy_wms(klucz: str) -> list[dict]:
    """Nazwy warstw z GetCapabilities (żeby nie zgadywać ich nazw)."""
    usl = K.WMS[klucz]
    xml = _pobierz(usl["url"], {"SERVICE": "WMS", "REQUEST": "GetCapabilities", "VERSION": "1.3.0"})
    try:
        root = ET.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
    except ET.ParseError:
        raise BladUslugi(f"Usługa {usl['nazwa']} zwróciła niepoprawne GetCapabilities.")
    out = []
    for warstwa in root.iter():
        if warstwa.tag.endswith("Layer"):
            nazwa = tytul = None
            for dz in warstwa:
                if dz.tag.endswith("Name"):
                    nazwa = (dz.text or "").strip()
                elif dz.tag.endswith("Title"):
                    tytul = (dz.text or "").strip()
            if nazwa:
                out.append({"nazwa": nazwa, "tytul": tytul or nazwa})
    return out


def informacja_wms(klucz: str, lat: float, lon: float, warstwy: str | None = None) -> str:
    """GetFeatureInfo w punkcie – zwraca czysty tekst (bez znaczników HTML)."""
    usl = K.WMS[klucz]
    e, n = wgs84_na_plaski(lat, lon, 2180)
    d = 5.0
    lay = warstwy or usl["warstwy"]
    params = {
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetFeatureInfo",
        "LAYERS": lay, "QUERY_LAYERS": lay, "CRS": "EPSG:2180",
        # WMS 1.3.0 + EPSG:2180: kolejność osi północ, wschód
        "BBOX": f"{n - d},{e - d},{n + d},{e + d}",
        "WIDTH": 101, "HEIGHT": 101, "I": 50, "J": 50, "INFO_FORMAT": "text/html", "FEATURE_COUNT": 10,
    }
    html = _pobierz(usl["url"], params)
    tekst = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    tekst = re.sub(r"<[^>]+>", " ", tekst)
    tekst = re.sub(r"&nbsp;", " ", tekst)
    return re.sub(r"\s+", " ", tekst).strip()


def sprawdz_mpzp(lat: float, lon: float) -> dict:
    """Orientacyjnie: czy w punkcie jest plan miejscowy w Krajowej Integracji MPZP."""
    tekst = informacja_wms("mpzp", lat, lon)
    jest = bool(re.search(r"uchwa|plan|przeznaczeni|symbol", tekst, re.I)) and len(tekst) > 40
    return {"jest_plan": jest, "opis": tekst[:1500], "zrodlo": "KIMPZP GetFeatureInfo",
            "uwaga": "Wynik orientacyjny – potwierdź w gminie lub w Rejestrze Urbanistycznym."}


# --- NMT -------------------------------------------------------------------------
def wysokosc_terenu(e: float, n: float) -> float | None:
    """Wysokość terenu [m n.p.m.] w punkcie układu 1992 (usługa GetHbyXY)."""
    x, y = (n, e) if K.NMT_KOLEJNOSC_XY_GEODEZYJNA else (e, n)
    tekst = _pobierz(K.NMT_URL, {"request": "GetHbyXY", "x": f"{x:.2f}", "y": f"{y:.2f}"})
    m = re.search(r"-?\d+(?:\.\d+)?", tekst)
    if not m:
        return None
    h = float(m.group())
    return h if -50 < h < 2600 else None  # zakres wysokości w Polsce


def profil_terenu(punkty_2180: list) -> dict:
    """Wysokości w narożnikach działki i największy spadek między nimi."""
    wys = []
    for e, n in punkty_2180[:20]:
        try:
            wys.append({"punkt": [e, n], "h": wysokosc_terenu(e, n)})
        except BladUslugi:
            wys.append({"punkt": [e, n], "h": None})
    ok = [w for w in wys if w["h"] is not None]
    if len(ok) < 2:
        raise BladUslugi("Nie udało się pobrać wysokości terenu z NMT.")
    hmin = min(w["h"] for w in ok)
    hmax = max(w["h"] for w in ok)
    spadek = 0.0
    for i, a in enumerate(ok):
        for b in ok[i + 1:]:
            dl = ((a["punkt"][0] - b["punkt"][0]) ** 2 + (a["punkt"][1] - b["punkt"][1]) ** 2) ** 0.5
            if dl > 1:
                spadek = max(spadek, abs(a["h"] - b["h"]) / dl * 100)
    return {"wysokosci": wys, "h_min": hmin, "h_max": hmax, "roznica": hmax - hmin, "spadek_max_proc": spadek,
            "zrodlo": "NMT GUGiK (GetHbyXY)"}


def na_wgs84(punkty: list, epsg: int) -> list:
    if epsg in (4326, None):
        return punkty
    return [list(plaski_na_wgs84(e, n, epsg)) for e, n in punkty]
