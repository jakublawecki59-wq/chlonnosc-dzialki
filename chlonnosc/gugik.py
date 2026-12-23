"""Połączenia z usługami GUGiK: ULDK, WMS (GetCapabilities, GetFeatureInfo), NMT.

Poprawne odpowiedzi są zapisywane w folderze cache/, więc ponowne otwarcie
projektu działa szybciej i bez sieci. Odpowiedzi z błędem NIE trafiają do
pamięci podręcznej (serwery powiatów bywają chwilowo niedostępne – kolejna
próba ma szansę się udać). Błędy sieci zamieniamy na czytelne komunikaty
(wyjątek BladUslugi), aplikacja nigdy nie powinna się przez nie wysypać.

Format odpowiedzi sprawdzony na żywo 23.12.2026 (obręb Tomiczki, gm. Stęszew):
  ULDK GetParcelById / GetParcelByXY:  "0\\n<pola rozdzielone |>"
  ULDK GetParcelByIdOrNr:              "<liczba wyników>\\n<rekord>\\n<rekord>…"
  ULDK brak działki:                   "-1 brak wyników\\n<diagnostyka serwera powiatu>"
  ULDK GetAggregateArea (niesąsiednie): "Blad zapytania st_union"
  KIMPZP GetFeatureInfo bez planu:      "<gmina>: brak wyniku dla wskazanego obszaru"
  NMT GetHByPointList:                  "x y h,x y h" (x = północ, y = wschód w PUWG 1992)
"""
from __future__ import annotations

import hashlib
import html as html_mod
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


# --- pobieranie i pamięć podręczna ----------------------------------------------
def _klucz(url: str, params: dict) -> str:
    return hashlib.sha1((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()


def _dekoduj(dane: bytes) -> str:
    """Serwery GUGiK nie zawsze podają kodowanie (KIMPZP: sam „text/html”),
    a requests przyjmuje wtedy ISO-8859-1. Próbujemy UTF-8, potem cp1250."""
    for kod in ("utf-8", "cp1250"):
        try:
            return dane.decode(kod)
        except UnicodeDecodeError:
            continue
    return dane.decode("latin-1")


def _pobierz(url: str, params: dict, binarnie: bool = False, cache: bool = True, poprawna=None):
    """GET z pamięcią podręczną. `poprawna(tekst) -> bool` decyduje, czy odpowiedź zapisać."""
    plik = K.KATALOG_CACHE / (_klucz(url, params) + (".bin" if binarnie else ".txt"))
    if cache and plik.exists() and time.time() - plik.stat().st_mtime < K.CACHE_DNI * 86400:
        try:
            return plik.read_bytes() if binarnie else plik.read_text(encoding="utf-8")
        except OSError:
            pass
    if requests is None:
        raise BladUslugi("Brak biblioteki requests – uruchom program przez start.bat, który ją zainstaluje.")
    host = url.split("/")[2]
    try:
        r = requests.get(url, params=params, timeout=K.TIMEOUT_S,
                         headers={"User-Agent": "chlonnosc-dzialki/1.1 (projekt studencki)"})
    except requests.Timeout:
        raise BladUslugi(f"Usługa {host} nie odpowiedziała w {K.TIMEOUT_S} s. Spróbuj ponownie za chwilę.")
    except requests.RequestException:
        raise BladUslugi(f"Brak połączenia z usługą {host}. Sprawdź internet – obliczenia, PDF i eksport "
                         "działają dalej bez sieci.")
    if r.status_code != 200:
        raise BladUslugi(f"Usługa {host} zwróciła błąd HTTP {r.status_code}. Spróbuj ponownie później.")
    dane = r.content if binarnie else _dekoduj(r.content)
    if cache and (dane if binarnie else dane.strip()) and (poprawna is None or poprawna(dane)):
        try:
            K.KATALOG_CACHE.mkdir(exist_ok=True)
            if binarnie:
                plik.write_bytes(dane)
            else:
                plik.write_text(dane, encoding="utf-8")
        except OSError:
            pass  # brak zapisu do cache nie przeszkadza w pracy
    return dane


# --- ULDK ----------------------------------------------------------------------
POLA = K.ULDK_POLA.split(",")
_RE_ID = re.compile(r"^\d{6}_\d\.\d{4}\.\S+$")
_RE_NR = re.compile(r"^\d+[A-Za-z]?(?:/\d+[A-Za-z]?)?$")


def _uldk_poprawna(tekst: str) -> bool:
    """Do pamięci podręcznej trafia tylko odpowiedź ze statusem ≥ 0 (znaleziono)."""
    pierwsza = tekst.strip().split("\n", 1)[0].strip()
    return pierwsza.isdigit()


def parsuj_odpowiedz_uldk(tekst: str, pola: list[str] | None = None, zadanie: str = "") -> list[dict]:
    """Pierwsza linia: status (0 / liczba wyników / -1 + opis) albo komunikat błędu;
    kolejne linie: rekordy z polami rozdzielonymi „|” w kolejności z parametru result."""
    pola = pola or POLA
    linie = [l.strip() for l in (tekst or "").strip().splitlines() if l.strip()]
    if not linie:
        raise BladUslugi("ULDK zwróciła pustą odpowiedź – spróbuj ponownie za chwilę.")
    status = linie[0]
    if status.startswith("-1"):
        diag = " ".join(linie[1:]).lower()
        if "nie zwróciła odpowiedzi" in diag or "timeout" in diag:
            serwer = re.search(r"https?://([^/\s]+)", diag)
            raise BladUslugi("Serwer ewidencji powiatu" + (f" ({serwer.group(1)})" if serwer else "") +
                             " nie odpowiedział albo działki o tym numerze nie ma. Spróbuj ponownie za chwilę, "
                             "sprawdź numer albo kliknij działkę na mapie.")
        raise BladUslugi("ULDK nie znalazła działki. Sprawdź numer i obręb (z polskimi znakami) "
                         "albo kliknij działkę na mapie.")
    if not re.fullmatch(r"\d+", status):
        if "st_union" in status.lower():
            raise BladUslugi("Nie udało się połączyć działek – ULDK łączy tylko działki, które ze sobą graniczą.")
        if "niepoprawny parametr" in status.lower():
            raise BladUslugi("ULDK odrzuciła zapytanie (niepoprawny parametr). Sprawdź format numeru działki.")
        raise BladUslugi(f"ULDK zwróciła błąd: {status[:160]}")
    rekordy = []
    for linia in linie[1:]:
        wartosci = linia.split("|")
        rek = dict(zip(pola, wartosci + [""] * (len(pola) - len(wartosci))))
        if "geom_wkt" in pola and "POLYGON" not in rek.get("geom_wkt", "").upper():
            continue
        rekordy.append(rek)
    if not rekordy:
        raise BladUslugi("ULDK nie zwróciła geometrii działki." if "geom_wkt" in pola else "ULDK nie znalazła działki.")
    return rekordy


def _rekord_na_dzialke(rek: dict) -> dict:
    try:
        wielokaty, srid = wkt_na_wielokaty(rek["geom_wkt"])
    except (ValueError, IndexError, KeyError):
        raise BladUslugi("ULDK zwróciła geometrię, której nie da się odczytać.")
    wielokaty = [w for w in wielokaty if len(w) >= 3]
    if not wielokaty:
        raise BladUslugi("ULDK zwróciła pustą geometrię działki.")
    srid = srid or 2180  # ULDK domyślnie zwraca PUWG 1992; GetAggregateArea pomija prefiks SRID
    pts = _popraw_kolejnosc_osi(oczysc(max(wielokaty, key=powierzchnia)), srid)
    return {
        "zrodlo": "ULDK GUGiK",
        "teryt": rek.get("teryt", ""),
        "wojewodztwo": rek.get("voivodeship", ""),
        "powiat": rek.get("county", ""),
        "gmina": rek.get("commune", ""),
        "obreb": rek.get("region", ""),
        "numer": rek.get("parcel", ""),
        "epsg": srid,
        "punkty": pts,
        "wiele_czesci": len(wielokaty) > 1,
        "pobrano": time.strftime("%Y-%m-%d %H:%M"),
        # działki składowe (dla działki scalonej – kilka); interfejs pokazuje je na liście
        "skladowe": [{"teryt": rek.get("teryt", ""), "numer": rek.get("parcel", ""), "pow": powierzchnia(pts)}]
        if rek.get("teryt") else [],
    }


def _w_polsce(lat: float, lon: float) -> bool:
    return 48.5 <= lat <= 55.5 and 13.5 <= lon <= 24.5


def _popraw_kolejnosc_osi(pts: list, srid: int) -> list:
    """Zabezpieczenie: jeśli działka po przeliczeniu nie leży w Polsce,
    usługa podała osie w kolejności (N, E) – zamieniamy je."""
    if srid not in (2176, 2177, 2178, 2179, 2180) or not pts:
        return pts
    e = sum(p[0] for p in pts) / len(pts)
    n = sum(p[1] for p in pts) / len(pts)
    try:
        if _w_polsce(*plaski_na_wgs84(e, n, srid)):
            return pts
        if _w_polsce(*plaski_na_wgs84(n, e, srid)):
            return [[p[1], p[0]] for p in pts]
    except (ValueError, KeyError, ZeroDivisionError, OverflowError):
        pass
    return pts


def _uldk(params: dict, pola: list[str] | None = None) -> list[dict]:
    zadanie = params.get("request", "")
    tekst = _pobierz(K.ULDK_URL, params, poprawna=_uldk_poprawna)
    return parsuj_odpowiedz_uldk(tekst, pola, zadanie)


def _rozbij_nazwe_numer(z: str) -> tuple[str, str] | None:
    """„Tomiczki 53/2” → („Tomiczki”, „53/2”); None, gdy to nie ten format."""
    czesci = z.rsplit(" ", 1)
    if len(czesci) == 2 and _RE_NR.match(czesci[1]) and czesci[0].strip():
        return czesci[0].strip(), czesci[1]
    return None


def _jedna_dzialka(z: str) -> list[dict]:
    if _RE_ID.match(z):
        return [_rekord_na_dzialke(r) for r in _uldk({"request": "GetParcelById", "id": z, "result": K.ULDK_POLA})]
    nn = _rozbij_nazwe_numer(z)
    if not nn:
        raise BladUslugi("Nie rozumiem zapytania. Wpisz obręb i numer działki (np. „Tomiczki 53/2”) "
                         "albo pełny identyfikator (np. „302114_5.0017.53/2”).")
    try:
        return [_rekord_na_dzialke(r) for r in _uldk({"request": "GetParcelByIdOrNr", "id": z, "result": K.ULDK_POLA})]
    except BladUslugi as blad:
        if "nie znalazła" not in str(blad):
            raise
        # rozróżnij „zły obręb” od „zły numer”
        obreb, numer = nn
        try:
            obreby = _uldk({"request": "GetRegionByNameOrId", "id": obreb, "result": "teryt,region,commune"},
                           ["teryt", "region", "commune"])
        except BladUslugi:
            raise BladUslugi(f"Nie znaleziono obrębu „{obreb}”. Sprawdź pisownię (z polskimi znakami) "
                             "albo użyj pełnego identyfikatora działki.")
        opis = "; ".join(f"{o['region']} (gm. {o['commune']}, {o['teryt']})" for o in obreby[:3])
        raise BladUslugi(f"W obrębie {opis} ULDK nie znalazła działki nr {numer}. Sprawdź numer (np. czy nie ma "
                         "części „/1”) albo kliknij działkę na mapie. Jeśli numer jest pewny, serwer powiatu mógł "
                         "chwilowo nie odpowiedzieć – spróbuj za chwilę.")


def szukaj_dzialki(zapytanie: str) -> list[dict]:
    """Szuka działki po pełnym identyfikatorze albo po nazwie obrębu i numerze.

    Kilka działek po przecinku lub średniku → działka scalona (GetAggregateArea), np.
    „302114_5.0017.53/2, 302114_5.0017.52/7” albo „Tomiczki 53/2, 52/7”.
    """
    z = re.sub(r"\s+", " ", (zapytanie or "").strip())
    if not z:
        raise BladUslugi("Podaj numer działki, np. „Tomiczki 53/2”, albo pełny identyfikator.")
    czesci = [c.strip() for c in re.split(r"[,;]", z) if c.strip()]
    if len(czesci) == 1:
        return _jedna_dzialka(czesci[0])
    if len(czesci) > 20:
        raise BladUslugi("Można połączyć najwyżej 20 działek naraz.")

    # kilka działek: ustal identyfikator każdej, potem złącz geometrie
    obreb_poprz = None
    pierwsza = None
    ids = []
    skladowe = []
    suma_pow = 0.0
    for c in czesci:
        if not _RE_ID.match(c) and _RE_NR.match(c) and obreb_poprz:
            c = f"{obreb_poprz} {c}"  # „Tomiczki 53/2, 52/7” – obręb z poprzedniej części
        nn = _rozbij_nazwe_numer(c)
        if nn:
            obreb_poprz = nn[0]
        znalezione = _jedna_dzialka(c)
        if len(znalezione) > 1:
            raise BladUslugi(f"„{c}” pasuje do kilku działek (obręby o tej samej nazwie). Użyj pełnych identyfikatorów.")
        pierwsza = pierwsza or znalezione[0]
        if znalezione[0]["teryt"] in ids:
            raise BladUslugi(f"Działka {znalezione[0]['numer']} jest już na liście łączonych działek.")
        ids.append(znalezione[0]["teryt"])
        suma_pow += powierzchnia(znalezione[0]["punkty"])
        skladowe += znalezione[0]["skladowe"]
    rek = _uldk({"request": "GetAggregateArea", "id": ",".join(ids), "result": "geom_wkt"}, ["geom_wkt"])[0]
    dz = _rekord_na_dzialke(rek)
    # działki niesąsiadujące: ULDK zwraca MULTIPOLYGON, a liczylibyśmy tylko największą część
    if dz["wiele_czesci"] or abs(powierzchnia(dz["punkty"]) - suma_pow) > 0.01 * suma_pow:
        raise BladUslugi("Nie udało się połączyć działek – ULDK łączy tylko działki, które ze sobą graniczą. "
                         "Te działki nie tworzą jednego obszaru; analizuj je osobno.")
    for k in ("wojewodztwo", "powiat", "gmina", "obreb"):
        dz[k] = pierwsza.get(k, "")
    dz.update({"teryt": ",".join(ids), "numer": " + ".join(i.split(".", 2)[-1] for i in ids),
               "zrodlo": "ULDK GUGiK (działki połączone)", "skladowe": skladowe})
    return [dz]


def dzialka_w_punkcie(lat: float, lon: float) -> dict:
    """Działka w punkcie kliknięcia (GetParcelByXY, xy = E,N w PUWG 1992 – sprawdzone na żywo)."""
    if not _w_polsce(lat, lon):
        raise BladUslugi("Kliknięty punkt leży poza Polską – ULDK obejmuje tylko działki w Polsce.")
    e, n = wgs84_na_plaski(lat, lon, 2180)
    try:
        rek = _uldk({"request": "GetParcelByXY", "xy": f"{e:.2f},{n:.2f}", "result": K.ULDK_POLA})[0]
    except BladUslugi as blad:
        if "nie znalazła" in str(blad):
            raise BladUslugi("W tym miejscu ULDK nie zwróciła działki (np. teren poza ewidencją albo chwilowa "
                             "przerwa serwera powiatu). Kliknij jeszcze raz albo wyszukaj po numerze.")
        raise
    return _rekord_na_dzialke(rek)


# --- WMS ---------------------------------------------------------------------------
def _nie_wyjatek_wms(tekst: str) -> bool:
    return "ServiceException" not in tekst[:3000]


def warstwy_wms(klucz: str) -> list[dict]:
    """Nazwy warstw z GetCapabilities (żeby nie zgadywać ich nazw)."""
    if klucz not in K.WMS:
        raise BladUslugi("Nieznana usługa WMS.")
    usl = K.WMS[klucz]
    xml = _pobierz(usl["url"], {"SERVICE": "WMS", "REQUEST": "GetCapabilities", "VERSION": "1.3.0"},
                   poprawna=_nie_wyjatek_wms)
    try:
        root = ET.fromstring(xml.encode("utf-8"))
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


def informacja_wms(klucz: str, e: float, n: float, warstwy: str | None = None) -> str:
    """GetFeatureInfo w punkcie (E, N w PUWG 1992) – zwraca surowy HTML odpowiedzi."""
    usl = K.WMS[klucz]
    d = 5.0
    lay = warstwy or usl.get("warstwy_info") or usl["warstwy"]
    params = {
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetFeatureInfo",
        "LAYERS": lay, "QUERY_LAYERS": lay, "CRS": "EPSG:2180", "STYLES": "",
        # WMS 1.3.0 + EPSG:2180: kolejność osi północ, wschód
        "BBOX": f"{n - d:.2f},{e - d:.2f},{n + d:.2f},{e + d:.2f}",
        "WIDTH": 101, "HEIGHT": 101, "I": 50, "J": 50, "INFO_FORMAT": "text/html", "FEATURE_COUNT": 10,
    }
    return _pobierz(usl["url"], params, poprawna=_nie_wyjatek_wms)


def _czysty_tekst(html: str) -> str:
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html_mod.unescape(t)).strip()


def parsuj_mpzp(html: str) -> dict:
    """Odpowiedź KIMPZP → {"jest_plan": True/False/None, "plany": [...], "opis": str}.

    True  – w punkcie jest plan (tabela z polem „tytul”),
    False – usługa odpowiada „brak wyniku dla wskazanego obszaru”,
    None  – nie da się ustalić (błąd usługi, nieznany format)."""
    tekst = _czysty_tekst(html or "")
    if re.search(r"brak wyniku", tekst, re.I):
        return {"jest_plan": False, "plany": [], "opis": tekst[:300]}
    plany = []
    for tabela in re.findall(r"<table[^>]*>(.*?)</table>", html or "", re.S | re.I):
        naglowki = [_czysty_tekst(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", tabela, re.S | re.I)]
        for wiersz in re.findall(r"<tr[^>]*>(.*?)</tr>", tabela, re.S | re.I):
            komorki = [_czysty_tekst(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", wiersz, re.S | re.I)]
            if not komorki or len(komorki) != len(naglowki):
                continue
            r = dict(zip(naglowki, komorki))
            if not r.get("tytul"):
                continue
            czysc = lambda v: "" if v in ("Null", "null", "") else v  # noqa: E731
            plany.append({
                "tytul": czysc(r.get("tytul", "")),
                "status": czysc(r.get("status_title", "")),
                "obowiazuje_od": czysc(r.get("obowiazujeOd", "")),
                "typ": czysc(r.get("typPlanu_title", "")),
                "dokument": czysc(r.get("dokumentUchwalajacy_href", "")).strip('[]"'),
                "rysunek": czysc(r.get("rysunek_href", "")).strip('[]"'),
            })
    if plany:
        return {"jest_plan": True, "plany": plany, "opis": "; ".join(p["tytul"] for p in plany)[:600]}
    return {"jest_plan": None, "plany": [], "opis": tekst[:300]}


def sprawdz_mpzp(e: float, n: float) -> dict:
    """Orientacyjnie: czy w punkcie (PUWG 1992) jest plan miejscowy w Krajowej Integracji MPZP."""
    wynik = parsuj_mpzp(informacja_wms("mpzp", e, n))
    wynik.update({"zrodlo": "Krajowa Integracja MPZP (GetFeatureInfo)",
                  "sprawdzono": time.strftime("%Y-%m-%d"),
                  "uwaga": "Wynik orientacyjny – nie każda gmina przekazuje plany do integracji. "
                           "Potwierdź w gminie (wypis i wyrys) lub w Rejestrze Urbanistycznym."})
    return wynik


# --- NMT -------------------------------------------------------------------------
def _nmt_poprawna(tekst: str) -> bool:
    return bool(re.search(r"\d", tekst)) and "error" not in tekst.lower()


def _wysokosc_ok(h: float) -> float | None:
    return h if -50 < h < 2600 else None  # zakres wysokości w Polsce


def wysokosci_terenu(punkty_2180: list) -> list[float | None]:
    """Wysokości [m n.p.m.] w punktach PUWG 1992 jednym zapytaniem GetHByPointList.
    Usługa stosuje geodezyjną kolejność osi: para „x y” = „północ wschód”."""
    if not punkty_2180:
        return []
    lista = ",".join(f"{n:.2f} {e:.2f}" for e, n in punkty_2180)
    tekst = _pobierz(K.NMT_URL, {"request": "GetHByPointList", "list": lista}, poprawna=_nmt_poprawna)
    trojki = [t.split() for t in tekst.strip().split(",") if t.strip()]
    if len(trojki) != len(punkty_2180) or any(len(t) < 3 for t in trojki):
        raise BladUslugi("Usługa NMT zwróciła odpowiedź w nieoczekiwanym formacie.")
    out = []
    for t in trojki:
        try:
            out.append(_wysokosc_ok(float(t[2])))
        except ValueError:
            out.append(None)
    return out


def wysokosc_terenu(e: float, n: float) -> float | None:
    """Wysokość terenu w jednym punkcie PUWG 1992 (GetHbyXY, x = północ)."""
    x, y = (n, e) if K.NMT_KOLEJNOSC_XY_GEODEZYJNA else (e, n)
    tekst = _pobierz(K.NMT_URL, {"request": "GetHbyXY", "x": f"{x:.2f}", "y": f"{y:.2f}"}, poprawna=_nmt_poprawna)
    m = re.search(r"-?\d+(?:\.\d+)?", tekst)
    return _wysokosc_ok(float(m.group())) if m else None


def profil_terenu(punkty_2180: list) -> dict:
    """Wysokości w narożnikach działki i największy spadek między nimi."""
    pts = punkty_2180[:40]
    try:
        hs = wysokosci_terenu(pts)
    except BladUslugi:
        hs = []
        for e, n in pts:  # zapasowo punkt po punkcie
            try:
                hs.append(wysokosc_terenu(e, n))
            except BladUslugi:
                hs.append(None)
    wys = [{"punkt": list(p), "h": h} for p, h in zip(pts, hs)]
    ok = [w for w in wys if w["h"] is not None]
    if len(ok) < 2:
        raise BladUslugi("Nie udało się pobrać wysokości terenu z NMT GUGiK. Spróbuj ponownie później.")
    hmin = min(w["h"] for w in ok)
    hmax = max(w["h"] for w in ok)
    spadek = 0.0
    for i, a in enumerate(ok):
        for b in ok[i + 1:]:
            dl = ((a["punkt"][0] - b["punkt"][0]) ** 2 + (a["punkt"][1] - b["punkt"][1]) ** 2) ** 0.5
            if dl > 1:
                spadek = max(spadek, abs(a["h"] - b["h"]) / dl * 100)
    return {"wysokosci": [w["h"] for w in wys], "h_min": hmin, "h_max": hmax, "roznica": hmax - hmin,
            "spadek_max_proc": spadek, "zrodlo": "NMT GUGiK (GetHByPointList)", "sprawdzono": time.strftime("%Y-%m-%d")}


def na_wgs84(punkty: list, epsg: int) -> list:
    if epsg in (4326, None):
        return punkty
    return [list(plaski_na_wgs84(e, n, epsg)) for e, n in punkty]
