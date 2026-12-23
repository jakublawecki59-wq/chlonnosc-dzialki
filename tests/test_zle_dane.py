"""Złe dane i nowe funkcje: program ma odpowiedzieć po polsku, a nie się wywrócić."""
import io
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from chlonnosc import dxf_io, geometria, obliczenia, pdf_dokumenty
from chlonnosc.demo import projekt_demo
from conftest import KATALOG

TEST = KATALOG / "data" / "test"
L_KSZTALT = [[0, 0], [40, 0], [40, 15], [15, 15], [15, 40], [0, 40]]  # działka wklęsła (litera L)


def projekt(pts, **wsk):
    return {"dzialka": {"punkty": pts, "krawedz_frontu": 0},
            "wskazniki": {k: {"wartosc": v, "zrodlo": "test", "status": "zatwierdzony"} for k, v in wsk.items()}}


# --- geometria -------------------------------------------------------------------------------
@pytest.mark.parametrize("pts,fragment", [
    ("nie lista", "listą"), ([[0, 0], [1, 1]], "3 różne"), ([[0, 0], [1, 1], [2, 2]], "zerową"),
    ([[0, 0], ["a", 1], [2, 2]], "nie są liczbami"), ([[0, 0], [1], [2, 2]], "dwóch"),
    ([[0, 0], [float("nan"), 1], [2, 2]], "niepoprawne"),
])
def test_waliduj_punkty(pts, fragment):
    with pytest.raises(geometria.ZlaGeometria, match=fragment):
        geometria.waliduj_punkty(pts)


def test_samoprzeciecie_wykryte_i_ostrzezenie():
    osemka = [[0, 0], [10, 10], [10, 0], [0, 10]]
    assert geometria.samoprzeciecia(osemka)
    assert not geometria.samoprzeciecia(L_KSZTALT)
    r = obliczenia.oblicz(projekt(osemka))  # symetryczna ósemka: pole 0
    assert any("przecina samą siebie" in o for o in r["ostrzezenia"])
    r = obliczenia.oblicz(projekt([[0, 0], [10, 10], [10, 0], [0, 14]]))  # niesymetryczna: liczymy z ostrzeżeniem
    assert r["pow_dzialki"] and any("przecina samą siebie" in o for o in r["ostrzezenia"])


def test_obliczenia_na_zlej_granicy_nie_wywracaja():
    r = obliczenia.oblicz(projekt([[0, 0], ["x", "y"], [1, 1]]))
    assert r["pow_dzialki"] is None and "Niepoprawna granica" in r["ostrzezenia"][0]


def test_punkt_wewnetrzny_dzialki_L():
    x, y = geometria.punkt_wewnetrzny(L_KSZTALT)
    assert geometria._w_wielokacie(x, y, L_KSZTALT)


def test_punkt_wewnetrzny_bez_shapely(monkeypatch):
    monkeypatch.setattr(geometria, "MA_SHAPELY", False)
    x, y = geometria.punkt_wewnetrzny(L_KSZTALT)
    assert geometria._w_wielokacie(x, y, L_KSZTALT)


def test_metoda_zastepcza_dla_dzialki_wkleslej(monkeypatch):
    """Bez shapely wynik dla działki w kształcie L ma być bliski dokładnemu."""
    ods = [4] * len(L_KSZTALT)
    dokladny = geometria.obszar_zabudowy(L_KSZTALT, ods)["powierzchnia"]
    monkeypatch.setattr(geometria, "MA_SHAPELY", False)
    zast = geometria.obszar_zabudowy(L_KSZTALT, ods)
    assert zast["metoda"] == "siatka" and zast["powierzchnia"] == pytest.approx(dokladny, rel=0.02)
    assert zast["ostrzezenia"]


# --- obliczenia ------------------------------------------------------------------------------
PROSTOKAT = [[0, 0], [30, 0], [30, 40], [0, 40]]


def test_kondygnacje_z_wysokosci_i_z_zalozen():
    r = obliczenia.oblicz(projekt(PROSTOKAT, intensywnosc_max="2", zabudowa_proc="30", wysokosc_max="9,5"))
    assert r["kondygnacje_przyjete"] == 3 and r["kondygnacje_zrodlo"] == "szacunek z wysokości"
    p = projekt(PROSTOKAT, zabudowa_proc="30")
    p["zalozenia"] = {"kondygnacje_domyslne": "2"}
    r = obliczenia.oblicz(p)
    assert r["kondygnacje_przyjete"] == 2 and r["max_calkowita"] == pytest.approx(min(360, r["max_zabudowa"]) * 2)


def test_pbc_moze_ograniczac_zabudowe():
    r = obliczenia.oblicz(projekt(PROSTOKAT, zabudowa_proc="80", pbc_proc="60"))
    assert r["max_zabudowa"] == pytest.approx(1200 * 0.4)
    assert r["ogranicza_zabudowe"] == "minimalna powierzchnia biologicznie czynna"


def test_propozycja_niezatwierdzona_nie_jest_liczona():
    p = projekt(PROSTOKAT)
    p["wskazniki"]["zabudowa_proc"] = {"wartosc": "30", "zrodlo": "plik.pdf, s. 1", "status": "zaproponowany"}
    assert obliczenia.oblicz(p)["max_zabudowa_plan"] is None
    p["wskazniki"]["zabudowa_proc"]["status"] = "zatwierdzony"
    assert obliczenia.oblicz(p)["max_zabudowa_plan"] == pytest.approx(360)


# --- pliki --------------------------------------------------------------------------------------
@pytest.mark.parametrize("dane,fragment", [(b"", "pusty"), (b"AC1027\x00\x00", "DWG"),
                                           (b"AutoCAD Binary DXF\r\n\x1a\x00", "binarny"), (b"to nie dxf", "ENTITIES")])
def test_dxf_zle_pliki(dane, fragment):
    with pytest.raises(ValueError, match=fragment):
        dxf_io.wczytaj_dxf(dane)


def test_dxf_z_samych_linii():
    import serwer
    w = serwer._odczyt_dxf((TEST / "dzialka_z_linii_1992.dxf").read_bytes())
    assert w["epsg"] == 2180
    kand = dxf_io.wybierz_dzialki(w["encje"], ["GRANICA_DZIALKI"])
    assert kand[0]["z_linii"] and kand[0]["powierzchnia"] == pytest.approx(916, abs=0.01)


def test_dxf_puwg2000_z_zamienionymi_osiami():
    import serwer
    w = serwer._odczyt_dxf((TEST / "dzialka_2000_osie_xy.dxf").read_bytes())
    assert w["epsg"] == 2177 and w["zamieniono_osie"]
    kand = dxf_io.wybierz_dzialki(w["encje"], ["EWID_DZIALKI"])
    assert kand[0]["powierzchnia"] == pytest.approx(916, rel=0.002)  # inna skala odwzorowania 2000 vs 1992


def test_zloz_obrysy_z_odcinkow_w_dowolnej_kolejnosci():
    odcinki = [[[10, 0], [10, 10]], [[0, 0], [10, 0]], [[0, 10], [10, 10]], [[0, 10], [0, 0]]]
    ob = dxf_io.zloz_obrysy(odcinki)
    assert len(ob) == 1 and geometria.powierzchnia(ob[0]) == pytest.approx(100)
    assert dxf_io.zloz_obrysy([[[0, 0], [1, 0]], [[5, 5], [6, 6]]]) == []  # nic się nie zamyka


def test_pdf_skan_i_realistyczna_decyzja():
    w = pdf_dokumenty.odczytaj_pdf((TEST / "skan_bez_tekstu.pdf").read_bytes())
    assert w["skan_bez_tekstu"] and not w["propozycje"]
    w = pdf_dokumenty.odczytaj_pdf((TEST / "decyzja_wz_realistyczna.pdf").read_bytes())
    naj = {k: p["wartosc"] for k, p in pdf_dokumenty.najlepsze(w["propozycje"]).items()}
    assert naj["zabudowa_proc"] == "25" and naj["linia_zabudowy_m"] == "8.0" and naj["kondygnacje_max"] == "2"
    assert naj["intensywnosc_min"] == "0.05" and naj["intensywnosc_max"] == "0.6" and naj["pbc_proc"] == "40"
    assert naj["szer_elewacji_min"] == "12.0" and naj["szer_elewacji_max"] == "18.0"


@pytest.mark.parametrize("dane", [b"%PDF-1.4\n", b"%PDF-1.7\n%%EOF", b"%PDF" + b"\x00" * 100])
def test_pdf_uszkodzony(dane):
    with pytest.raises(ValueError):
        pdf_dokumenty.odczytaj_pdf(dane)


def test_wczytaj_pdf_cli_nie_nadpisuje_zatwierdzonych(tmp_path):
    import subprocess
    import sys
    proj = tmp_path / "p.json"
    proj.write_text(json.dumps({"wskazniki": {"zabudowa_proc": {"wartosc": "99", "status": "zatwierdzony"}}}), encoding="utf-8")
    subprocess.run([sys.executable, str(KATALOG / "narzedzia" / "wczytaj_pdf.py"), str(TEST / "decyzja_wz_przyklad.pdf"),
                    "--projekt", str(proj)], check=True, capture_output=True)
    w = json.loads(proj.read_text(encoding="utf-8"))["wskazniki"]
    assert w["zabudowa_proc"]["wartosc"] == "99"
    assert w["pbc_proc"]["status"] == "zaproponowany"


# --- API ------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def adres():
    import serwer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), serwer.Obsluga)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def _zapytaj(url, dane=None, metoda=None):
    req = urllib.request.Request(url, data=dane, method=metoda or ("POST" if dane is not None else "GET"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as o:
            return o.status, o.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.mark.parametrize("sciezka", ["/api/uldk_xy?lat=abc&lon=1", "/api/uldk_xy", "/api/mpzp?lat=x", "/api/uldk?q=",
                                     "/api/test_pdf?plik=../../serwer.py", "/api/test_dxf?plik=nie_ma.dxf", "/api/wms_warstwy?klucz=zly"])
def test_api_zle_parametry_get(adres, sciezka):
    kod, tresc = _zapytaj(adres + sciezka)
    assert kod in (400, 502) and "blad" in json.loads(tresc)


@pytest.mark.parametrize("sciezka,cialo", [
    ("/api/analiza", b"[1,2,3]"), ("/api/analiza", b'{"wskazniki": "tekst"}'), ("/api/analiza", b"\xff\xfe"),
    ("/api/mpzp", b'{"punkty": [[0,0],[10,0],[0,10]]}'), ("/api/nmt", b'{"punkty": [[0,0],[10,0],[0,10]], "epsg": null}'),
    ("/api/normalizuj", b'{"punkty": [[0,0],["a",1],[2,2]]}'), ("/api/dxf", b""), ("/api/dxf", b"AC1027"),
    ("/api/pdf", b""), ("/api/pdf", b"%PDF-1.4 uszkodzony"), ("/api/dxf_dzialki", b"{}"),
])
def test_api_zle_dane_post(adres, sciezka, cialo):
    kod, tresc = _zapytaj(adres + sciezka, cialo)
    assert kod == 400, tresc
    assert json.loads(tresc)["blad"]


def test_api_analiza_z_dziwnym_projektem(adres):
    p = {"dzialka": {"punkty": [[0, 0], ["x", 1], [3, 3]], "krawedz_frontu": "abc", "epsg": "2180"},
         "wskazniki": {"zabudowa_proc": "30", "pbc_proc": {"wartosc": "abc"}}, "checklista": {"kw": "OK"}}
    kod, tresc = _zapytaj(adres + "/api/analiza", json.dumps(p).encode())
    assert kod == 200 and json.loads(tresc)["wynik"]["ostrzezenia"]


def test_api_eksport_pustego_projektu(adres):
    for typ in ("pdf", "xlsx", "dxf", "docx", "json"):
        kod, tresc = _zapytaj(adres + "/api/eksport/" + typ, b"{}")
        assert kod == 200 and len(tresc) > 50, typ


def test_api_skan_pdf_daje_podpowiedz(adres):
    kod, tresc = _zapytaj(adres + "/api/pdf", (TEST / "skan_bez_tekstu.pdf").read_bytes())
    assert kod == 200 and json.loads(tresc)["skan_bez_tekstu"]


def test_api_przyklady_dxf_i_pdf(adres):
    kod, tresc = _zapytaj(adres + "/api/test_dxf?plik=dzialka_z_linii_1992.dxf")
    assert kod == 200 and json.loads(tresc)["epsg"] == 2180
    kod, tresc = _zapytaj(adres + "/api/test_pdf?plik=decyzja_wz_realistyczna.pdf")
    assert kod == 200 and json.loads(tresc)["rodzaj"] == "WZ"


def test_api_statyczne_pliki_offline(adres):
    for s in ("/vendor/leaflet/leaflet.js", "/vendor/leaflet/leaflet.css", "/app.js", "/styl.css"):
        kod, tresc = _zapytaj(adres + s)
        assert kod == 200 and len(tresc) > 1000, s


def test_demo_przez_api_jest_kompletne(adres):
    kod, tresc = _zapytaj(adres + "/api/demo")
    demo = json.loads(tresc)
    kod, tresc = _zapytaj(adres + "/api/analiza", json.dumps(demo).encode())
    a = json.loads(tresc)
    assert kod == 200 and a["kwalifikacja"]["wynik"] == "mozliwe" and a["mapa"]["dzialka"]
    assert len(a["checklista"]) >= 15


def test_eksport_pdf_ma_rysunek_i_zastrzezenie():
    import pdfplumber
    import serwer
    from chlonnosc import eksport
    p = projekt_demo()
    serwer.normalizuj_dzialke(p["dzialka"])
    a = serwer.analiza(p)
    pdf = eksport.karta_pdf(p, a["wynik"], a["checklista"], a["kwalifikacja"])
    with pdfplumber.open(io.BytesIO(pdf)) as d:
        tekst = "".join(s.extract_text() or "" for s in d.pages)
    assert "Wyniki są szacunkiem" in tekst and "N" in tekst and "Checklista" in tekst


# --- poprawki po przeglądzie -------------------------------------------------------------------
def _siatka_2x2():
    """Cztery działki 10 × 10 m narysowane wspólnymi krawędziami (12 odcinków LINE)."""
    odc = []
    for x in (0, 10):
        for y in (0, 10, 20):
            odc.append([[x, y], [x + 10, y]])
    for y in (0, 10):
        for x in (0, 10, 20):
            odc.append([[x, y], [x, y + 10]])
    return odc


def test_dxf_wspolne_krawedzie_dzialek():
    ob = dxf_io.zloz_obrysy(_siatka_2x2())
    assert len(ob) == 4 and all(geometria.powierzchnia(o) == pytest.approx(100) for o in ob)


def test_dxf_bez_shapely_proste_obrysy(monkeypatch):
    monkeypatch.setattr(dxf_io, "MA_SHAPELY", False)
    odc = [[[10, 0], [10, 10]], [[0, 0], [10, 0]], [[0, 10], [10, 10]], [[0, 10], [0, 0]]]
    ob = dxf_io.zloz_obrysy(odc)
    assert len(ob) == 1 and geometria.powierzchnia(ob[0]) == pytest.approx(100)


@pytest.mark.parametrize("shapely", [True, False])
def test_dxf_tysiace_odcinkow_szybko(monkeypatch, shapely):
    import time
    monkeypatch.setattr(dxf_io, "MA_SHAPELY", shapely and geometria.MA_SHAPELY)
    odc = []
    for k in range(750):  # 750 kwadratów = 3000 odcinków
        x = k * 20
        odc += [[[x, 0], [x + 10, 0]], [[x + 10, 0], [x + 10, 10]], [[x + 10, 10], [x, 10]], [[x, 10], [x, 0]]]
    t = time.perf_counter()
    ob = dxf_io.zloz_obrysy(odc)
    assert len(ob) == 750 and time.perf_counter() - t < 2.0


def test_scalenie_niesasiadujacych_dzialek_to_blad(monkeypatch):
    from chlonnosc import gugik
    rek = (KATALOG / "tests" / "dane" / "uldk_tomiczki_53_2.txt").read_text(encoding="utf-8")
    wkt_multi = ("0\nMULTIPOLYGON(((0 0,100 0,100 100,0 100,0 0)),((500 500,600 500,600 600,500 600,500 500)))\n")

    rek_52_7 = (KATALOG / "tests" / "dane" / "uldk_tomiczki_52_7.txt").read_text(encoding="utf-8")

    def falszywe(url, params, **kw):
        if params["request"] == "GetAggregateArea":
            return wkt_multi
        return rek_52_7 if "52/7" in params["id"] else rek

    monkeypatch.setattr(gugik, "_pobierz", falszywe)
    with pytest.raises(gugik.BladUslugi, match="graniczą"):
        gugik.szukaj_dzialki("Tomiczki 53/2, 52/7")
    with pytest.raises(gugik.BladUslugi, match="już na liście"):
        gugik.szukaj_dzialki("Tomiczki 53/2, 53/2")


def test_checklista_pomija_niezatwierdzone_i_nieznane_mpzp():
    from chlonnosc import checklista
    p = projekt(PROSTOKAT)
    p["wskazniki"]["min_pow_dzialki"] = {"wartosc": "5000", "zrodlo": "x.pdf, s. 1", "status": "zaproponowany"}
    p["otoczenie"] = {"mpzp": {"jest_plan": None}}
    pkt = {x["id"]: x for x in checklista.ocen(p, obliczenia.oblicz(p))}
    assert pkt["pow_min"]["status"] == "do sprawdzenia" and not pkt["pow_min"]["automatyczny"]
    assert "nie udało się ustalić" in pkt["mpzp"]["opis"]


def test_wz_wniosek_przed_w_gminie_z_planem_ogolnym_pyta_o_ouz():
    from chlonnosc import wz
    odp = {"mpzp": False, "wniosek_przed": True, "plan_ogolny": True, "ouz": False, "wyjatek": False}
    assert wz.kwalifikuj(odp)["wynik"] == "ryzyko"
    odp = {"mpzp": False, "wniosek_przed": True, "plan_ogolny": False, "sasiedztwo": True, "droga": True,
           "media": True, "grunty": True}
    assert wz.kwalifikuj(odp)["wynik"] == "mozliwe"
