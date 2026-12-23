"""Chłonność działki – lokalny serwer aplikacji.

Uruchomienie:  python serwer.py   (albo start.bat / start.sh)
Aplikacja otworzy się w przeglądarce pod adresem http://localhost:8765
Zatrzymanie:   Ctrl+C w oknie terminala.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import socket
import sys
import threading
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

KATALOG = Path(__file__).resolve().parent
sys.path.insert(0, str(KATALOG))

from chlonnosc import __version__  # noqa: E402
from chlonnosc import checklista, dxf_io, eksport, gugik, obliczenia, pdf_dokumenty, wz  # noqa: E402
from chlonnosc import konfiguracja as K  # noqa: E402
from chlonnosc.demo import projekt_demo  # noqa: E402
from chlonnosc.geometria import (MA_SHAPELY, ZlaGeometria, przeciwnie_do_zegara, punkt_wewnetrzny,  # noqa: E402
                                 samoprzeciecia, waliduj_punkty)
from chlonnosc.uklady import UKLADY, plaski_na_wgs84, przelicz, wgs84_na_plaski, zgadnij_uklad  # noqa: E402

WEB = KATALOG / "web"
MAKS_ROZMIAR = 60 * 1024 * 1024


class BladUzytkownika(Exception):
    pass


def _epsg(v) -> int | None:
    """Kod układu z projektu (liczba albo tekst „2180”); None dla układu lokalnego."""
    try:
        v = int(v)
    except (TypeError, ValueError):
        return None
    return v if v in UKLADY else None


def _na_wgs(punkty: list, epsg) -> list:
    epsg = _epsg(epsg)
    if not punkty or not epsg:
        return []
    try:
        return [list(plaski_na_wgs84(e, n, epsg)) for e, n in punkty]
    except (ValueError, OverflowError, ZeroDivisionError):
        return []


def _param_liczba(q: dict, nazwa: str) -> float:
    try:
        v = float(str(q.get(nazwa, "")).replace(",", "."))
    except ValueError:
        v = float("nan")
    if v != v or v in (float("inf"), float("-inf")):
        raise BladUzytkownika(f"Brak albo niepoprawny parametr „{nazwa}” (oczekiwano liczby).")
    return v


def oczysc_projekt(projekt) -> dict:
    """Sprawdza strukturę projektu (np. ręcznie edytowanego JSON) i zwraca bezpieczną kopię."""
    if not isinstance(projekt, dict):
        raise BladUzytkownika("Niepoprawne dane projektu.")
    for klucz in ("dzialka", "wskazniki", "zalozenia", "checklista", "wz", "zamierzenie", "otoczenie"):
        if projekt.get(klucz) is not None and not isinstance(projekt.get(klucz), dict):
            raise BladUzytkownika(f"Niepoprawny plik projektu (pole „{klucz}”).")
    projekt = dict(projekt)
    # wpisy wskaźników i checklisty muszą być słownikami
    projekt["wskazniki"] = {k: v for k, v in (projekt.get("wskazniki") or {}).items() if isinstance(v, dict)}
    projekt["checklista"] = {k: v for k, v in (projekt.get("checklista") or {}).items() if isinstance(v, dict)}
    dz = dict(projekt.get("dzialka") or {})
    try:
        dz["krawedz_frontu"] = int(dz.get("krawedz_frontu") or 0)
    except (TypeError, ValueError):
        dz["krawedz_frontu"] = 0
    projekt["dzialka"] = dz
    return projekt


def analiza(projekt: dict) -> dict:
    """Pełna analiza projektu: obliczenia, checklista, kwalifikacja WZ, geometria do mapy."""
    projekt = oczysc_projekt(projekt)
    dz = projekt["dzialka"]
    w = obliczenia.oblicz(projekt)
    pkt = checklista.ocen(projekt, w)
    kw = wz.kwalifikuj(projekt.get("wz") or {})
    epsg = dz.get("epsg")
    mapa = {"dzialka": _na_wgs(w.get("punkty") or [], epsg),
            "obszar": [_na_wgs(p, epsg) for p in (w.get("obszar_zabudowy") or [])]}
    return {"wynik": w, "checklista": pkt, "podsumowanie": checklista.podsumowanie(pkt),
            "kwalifikacja": kw, "parametr": obliczenia.parametr_ograniczajacy(w), "mapa": mapa}


def normalizuj_dzialke(d: dict) -> dict:
    """Granica zawsze przeciwnie do ruchu wskazówek zegara i krawędź frontu = najdłuższa (domyślnie)."""
    pierwotne = waliduj_punkty(d.get("punkty") or [])
    pts = przeciwnie_do_zegara(pierwotne)
    n = len(pts)
    if n >= 3 and pts != pierwotne and "krawedz_frontu" in d:
        d["krawedz_frontu"] = (n - 2 - int(d["krawedz_frontu"])) % n  # ta sama krawędź po odwróceniu kolejności
    d["punkty"] = pts
    if "krawedz_frontu" not in d and len(pts) >= 3:
        dl = [((pts[i][0] - pts[(i + 1) % len(pts)][0]) ** 2 + (pts[i][1] - pts[(i + 1) % len(pts)][1]) ** 2) for i in range(len(pts))]
        d["krawedz_frontu"] = max(range(len(pts)), key=lambda i: dl[i])
    d["epsg"] = _epsg(d.get("epsg"))
    d["wgs"] = _na_wgs(pts, d.get("epsg"))
    d["samoprzeciecia"] = bool(samoprzeciecia(pts))
    return d


class Obsluga(BaseHTTPRequestHandler):
    server_version = f"ChlonnoscDzialki/{__version__}"

    def log_message(self, fmt, *args):  # ciszej w konsoli
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("  " + (fmt % args) + "\n")

    # --- odpowiedzi -------------------------------------------------------
    def _json(self, dane, kod=200):
        b = json.dumps(dane, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def _plik(self, dane: bytes, nazwa: str, typ: str):
        self.send_response(200)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(nazwa)}")
        self.end_headers()
        self.wfile.write(dane)

    def _cialo(self) -> bytes:
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise BladUzytkownika("Niepoprawne zapytanie (długość danych).")
        if n > MAKS_ROZMIAR:
            raise BladUzytkownika("Plik jest za duży (limit 60 MB).")
        return self.rfile.read(n) if n else b""

    def _cialo_json(self) -> dict:
        try:
            return json.loads(self._cialo().decode("utf-8") or "{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise BladUzytkownika("Niepoprawne dane projektu.")

    def _bezpiecznie(self, funkcja):
        try:
            funkcja()
        except (BladUzytkownika, ZlaGeometria) as e:
            self._json({"blad": str(e)}, 400)
        except gugik.BladUslugi as e:
            self._json({"blad": str(e)}, 502)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as e:  # nic nie może wyłączyć serwera
            traceback.print_exc()
            self._json({"blad": f"Nieoczekiwany błąd programu ({e.__class__.__name__}). Spróbuj ponownie; jeśli się "
                                f"powtarza, zapisz projekt i zgłoś błąd zespołowi. Szczegóły w oknie serwera."}, 500)

    # --- GET ----------------------------------------------------------------
    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        sciezka = u.path

        def obsluz():
            if sciezka in ("/", "/index.html"):
                return self._statyczny("index.html")
            if not sciezka.startswith("/api/"):
                return self._statyczny(sciezka.lstrip("/"))
            if sciezka == "/api/status":
                return self._json({"wersja": __version__, "shapely": MA_SHAPELY, "requests": gugik.requests is not None,
                                   "wms": {k: {kk: v[kk] for kk in ("nazwa", "url", "warstwy", "podklad")} for k, v in K.WMS.items()},
                                   "wskazniki": {k: {"etykieta": e, "jednostka": j, "liczba": l} for k, (e, j, l) in obliczenia.WSKAZNIKI.items()},
                                   "checklista": [{"id": p[0], "obszar": p[1], "nazwa": p[2], "gdzie": p[3]} for p in checklista.PUNKTY],
                                   "pytania_wz": wz.PYTANIA, "zalozenia": K.DOMYSLNE_ZALOZENIA, "zastrzezenie": K.ZASTRZEZENIE,
                                   "zastrzezenie_wz": wz.ZASTRZEZENIE_PRAWNE})
            if sciezka == "/api/demo":
                p = projekt_demo()
                normalizuj_dzialke(p["dzialka"])
                return self._json(p)
            if sciezka == "/api/uldk":
                wyniki = gugik.szukaj_dzialki(q.get("q", ""))
                return self._json({"dzialki": [normalizuj_dzialke(d) for d in wyniki]})
            if sciezka == "/api/uldk_xy":
                d = gugik.dzialka_w_punkcie(_param_liczba(q, "lat"), _param_liczba(q, "lon"))
                return self._json({"dzialki": [normalizuj_dzialke(d)]})
            if sciezka == "/api/wms_warstwy":
                return self._json({"warstwy": gugik.warstwy_wms(q.get("klucz", ""))})
            if sciezka == "/api/mpzp":
                lat, lon = _param_liczba(q, "lat"), _param_liczba(q, "lon")
                return self._json(gugik.sprawdz_mpzp(*wgs84_na_plaski(lat, lon, 2180)))
            if sciezka == "/api/test_dxf":
                nazwa = Path(q.get("plik", "")).name
                plik = KATALOG / "data" / "test" / nazwa
                if not nazwa.lower().endswith(".dxf") or not plik.exists():
                    raise BladUzytkownika("Nie ma takiego pliku testowego.")
                return self._json(_odczyt_dxf(plik.read_bytes()))
            if sciezka == "/api/test_pdf":
                nazwa = Path(q.get("plik", "")).name
                plik = KATALOG / "data" / "test" / nazwa
                if not nazwa.endswith(".pdf") or not plik.exists():
                    raise BladUzytkownika("Nie ma takiego pliku testowego.")
                wynik = pdf_dokumenty.odczytaj_pdf(plik.read_bytes())
                wynik["plik"] = nazwa
                return self._json(wynik)
            self._json({"blad": "Nieznany adres."}, 404)

        self._bezpiecznie(obsluz)

    def _statyczny(self, nazwa: str):
        plik = (WEB / nazwa).resolve()
        if not str(plik).startswith(str(WEB.resolve())) or not plik.is_file():
            self.send_error(404, "Nie znaleziono")
            return
        dane = plik.read_bytes()
        typ = mimetypes.guess_type(str(plik))[0] or "application/octet-stream"
        if typ.startswith("text/") or typ in ("application/javascript",):
            typ += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(dane)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(dane)

    # --- POST ----------------------------------------------------------------
    def do_POST(self):
        u = urlparse(self.path)
        sciezka = u.path

        def obsluz():
            if sciezka == "/api/analiza":
                return self._json(analiza(self._cialo_json()))
            if sciezka == "/api/pdf":
                dane = self._cialo()
                if not dane.startswith(b"%PDF"):
                    raise BladUzytkownika("To nie jest plik PDF.")
                try:
                    wynik = pdf_dokumenty.odczytaj_pdf(dane)
                except ValueError as e:
                    raise BladUzytkownika(str(e))
                wynik["plik"] = unquote(self.headers.get("X-Nazwa-Pliku") or "dokument.pdf")
                return self._json(wynik)
            if sciezka == "/api/dxf":
                return self._json(_odczyt_dxf(self._cialo()))
            if sciezka == "/api/dxf_dzialki":
                d = self._cialo_json()
                if not isinstance(d.get("encje"), list):
                    raise BladUzytkownika("Najpierw wczytaj plik DXF.")
                kand = dxf_io.wybierz_dzialki(d.get("encje") or [], d.get("warstwy") or [])
                return self._json({"kandydaci": [{"warstwa": k["warstwa"], "punkty": k["punkty"], "powierzchnia": k["powierzchnia"],
                                                  "z_linii": k["z_linii"]} for k in kand[:30]]})
            if sciezka == "/api/normalizuj":
                return self._json(normalizuj_dzialke(self._cialo_json()))
            if sciezka == "/api/mpzp":
                d = self._cialo_json()
                epsg = _epsg(d.get("epsg"))
                if not epsg:
                    raise BladUzytkownika("Sprawdzenie MPZP wymaga działki w układzie państwowym (z ULDK albo DXF z georeferencją).")
                pts = waliduj_punkty(d.get("punkty"))
                e, n = punkt_wewnetrzny(przelicz(pts, epsg, 2180))
                wynik = gugik.sprawdz_mpzp(e, n)
                wynik["punkt_wgs"] = list(plaski_na_wgs84(e, n, 2180))
                return self._json(wynik)
            if sciezka == "/api/nmt":
                d = self._cialo_json()
                epsg = _epsg(d.get("epsg"))
                if not epsg:
                    raise BladUzytkownika("Wysokości terenu wymagają działki w układzie 1992 lub 2000 (z ULDK albo DXF z georeferencją).")
                pts = przelicz(waliduj_punkty(d.get("punkty")), epsg, 2180)
                return self._json(gugik.profil_terenu(pts))
            m = re.fullmatch(r"/api/eksport/(pdf|xlsx|dxf|json|docx)", sciezka)
            if m:
                projekt = oczysc_projekt(self._cialo_json())
                a = analiza(projekt)
                dz = projekt.get("dzialka") or {}
                baza = re.sub(r"[^\w\- ]+", "_", f"karta_dzialki_{dz.get('numer') or 'projekt'}").strip("_ ") or "karta_dzialki"
                typ = m.group(1)
                if typ == "pdf":
                    return self._plik(eksport.karta_pdf(projekt, a["wynik"], a["checklista"], a["kwalifikacja"]), baza + ".pdf", "application/pdf")
                if typ == "xlsx":
                    return self._plik(eksport.zestawienie_xlsx(projekt, a["wynik"], a["checklista"]), baza + ".xlsx",
                                      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
                if typ == "dxf":
                    return self._plik(eksport.rysunek_dxf(projekt, a["wynik"]), baza + ".dxf", "application/dxf")
                if typ == "docx":
                    return self._plik(wz.wniosek_docx(projekt, a["wynik"], a["kwalifikacja"]),
                                      f"szkic_wniosku_WZ_{dz.get('numer') or 'dzialka'}.docx".replace("/", "_"),
                                      "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
                return self._plik(eksport.projekt_json(projekt), baza + ".json", "application/json")
            self._json({"blad": "Nieznany adres."}, 404)

        self._bezpiecznie(obsluz)


def _odczyt_dxf(dane: bytes) -> dict:
    """Odczyt DXF + rozpoznanie układu współrzędnych po zakresie liczb."""
    try:
        wynik = dxf_io.wczytaj_dxf(dane)
    except ValueError as e:
        raise BladUzytkownika(str(e))
    if not wynik["encje"]:
        raise BladUzytkownika("W pliku DXF nie znaleziono linii ani polilinii (obsługiwane: LWPOLYLINE, POLYLINE, LINE). "
                              "Sprawdź, czy granica nie jest blokiem albo kreskowaniem – rozbij ją w CAD.")
    wsp = [p for e in wynik["encje"] for p in e["punkty"]]
    e_sr = sum(p[0] for p in wsp) / len(wsp)
    n_sr = sum(p[1] for p in wsp) / len(wsp)
    wynik["epsg"] = zgadnij_uklad(e_sr, n_sr)
    wynik["zamieniono_osie"] = False
    if wynik["epsg"] is None and zgadnij_uklad(n_sr, e_sr) is not None:
        # rysunek z osiami geodezyjnymi (X = północ) – zamieniamy na E, N
        wynik["epsg"] = zgadnij_uklad(n_sr, e_sr)
        wynik["zamieniono_osie"] = True
        for e in wynik["encje"]:
            e["punkty"] = [[p[1], p[0]] for p in e["punkty"]]
    wynik["znaczenia"] = {w: dxf_io.zgadnij_znaczenie(w) for w in wynik["warstwy"]}
    wynik["lista_znaczen"] = dxf_io.ZNACZENIA
    return wynik


def wolny_port(od: int) -> int:
    for p in range(od, od + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    raise SystemExit("Brak wolnego portu w zakresie %d–%d." % (od, od + 29))


def main():
    ap = argparse.ArgumentParser(description="Chłonność działki – lokalny serwer")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--bez-przegladarki", action="store_true", help="nie otwieraj przeglądarki")
    args = ap.parse_args()
    port = wolny_port(args.port)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Obsluga)
    adres = f"http://localhost:{port}"
    print("=" * 60)
    print(f"  Chłonność działki {__version__}")
    print(f"  Aplikacja działa pod adresem: {adres}")
    print("  Zatrzymanie: Ctrl+C")
    if not MA_SHAPELY:
        print("  (biblioteka shapely niedostępna – obszar zabudowy liczony metodą uproszczoną)")
    print("=" * 60)
    if not args.bez_przegladarki:
        threading.Timer(1.0, lambda: webbrowser.open(adres)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nZatrzymano serwer.")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
