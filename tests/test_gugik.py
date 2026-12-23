"""Testy usług GUGiK bez internetu – na prawdziwych odpowiedziach zapisanych 23.12.2026 (tests/dane).

Testy na żywo (z internetem) uruchamiasz osobno:
    Windows:      set GUGIK_NA_ZYWO=1 && python -m pytest -q tests/test_gugik.py
    macOS/Linux:  GUGIK_NA_ZYWO=1 python -m pytest -q tests/test_gugik.py
"""
import os

import pytest

from chlonnosc import gugik
from chlonnosc import konfiguracja as K
from chlonnosc.geometria import powierzchnia
from conftest import KATALOG

DANE = KATALOG / "tests" / "dane"
NA_ZYWO = pytest.mark.skipif(not os.environ.get("GUGIK_NA_ZYWO"), reason="test z internetem – ustaw GUGIK_NA_ZYWO=1")


def plik(nazwa):
    return (DANE / nazwa).read_text(encoding="utf-8")


# --- parser ULDK ------------------------------------------------------------------
def test_uldk_dzialka_po_nazwie_obrebu():
    rek = gugik.parsuj_odpowiedz_uldk(plik("uldk_tomiczki_53_2.txt"))
    assert len(rek) == 1 and rek[0]["parcel"] == "53/2" and rek[0]["commune"] == "Stęszew"
    dz = gugik._rekord_na_dzialke(rek[0])
    assert dz["epsg"] == 2180 and dz["obreb"] == "Tomiczki" and dz["teryt"] == "302114_5.0017.53/2"
    assert powierzchnia(dz["punkty"]) == pytest.approx(30059.4, abs=1)


def test_uldk_agregacja_bez_srid():
    rek = gugik.parsuj_odpowiedz_uldk(plik("uldk_agregacja.txt"), ["geom_wkt"])
    dz = gugik._rekord_na_dzialke(rek[0])
    assert dz["epsg"] == 2180  # GetAggregateArea nie podaje SRID – przyjmujemy PUWG 1992
    assert powierzchnia(dz["punkty"]) > 30059  # dwie działki razem


@pytest.mark.parametrize("nazwa,fragment", [
    ("uldk_brak_wynikow.txt", "nie znalazła"),
    ("uldk_serwer_powiatu.txt", "powiatu"),
    ("uldk_st_union.txt", "graniczą"),
])
def test_uldk_bledy_po_polsku(nazwa, fragment):
    with pytest.raises(gugik.BladUslugi, match=fragment):
        gugik.parsuj_odpowiedz_uldk(plik(nazwa))


@pytest.mark.parametrize("tekst", ["", "   ", "niepoprawny parametr GetCommuneByNameOrId", "0\n"])
def test_uldk_dziwne_odpowiedzi(tekst):
    with pytest.raises(gugik.BladUslugi):
        gugik.parsuj_odpowiedz_uldk(tekst)


def test_uldk_zla_geometria():
    with pytest.raises(gugik.BladUslugi):
        gugik._rekord_na_dzialke({"geom_wkt": "SRID=2180;POLYGON((1 2,3"})


def test_szukaj_rozbija_zapytanie(monkeypatch):
    wywolania = []

    def falszywe(url, params, **kw):
        wywolania.append(params)
        if params["request"] == "GetAggregateArea":
            return plik("uldk_agregacja.txt")
        return plik("uldk_tomiczki_52_7.txt" if "52/7" in params["id"] else "uldk_tomiczki_53_2.txt")

    monkeypatch.setattr(gugik, "_pobierz", falszywe)
    d = gugik.szukaj_dzialki("Tomiczki 53/2, 52/7")[0]
    assert [w["id"] for w in wywolania[:2]] == ["Tomiczki 53/2", "Tomiczki 52/7"]  # obręb przejęty z pierwszej części
    assert wywolania[-1]["request"] == "GetAggregateArea" and wywolania[-1]["result"] == "geom_wkt"
    assert d["gmina"] == "Stęszew" and "+" in d["numer"]
    assert [x["numer"] for x in d["skladowe"]] == ["53/2", "52/7"]
    assert sum(x["pow"] for x in d["skladowe"]) == pytest.approx(powierzchnia(d["punkty"]), rel=0.01)


@pytest.mark.parametrize("zapytanie", ["", "   ", "abc", "Tomiczki"])
def test_szukaj_zle_zapytanie_bez_sieci(zapytanie, monkeypatch):
    monkeypatch.setattr(gugik, "_pobierz", lambda *a, **k: pytest.fail("nie powinno pytać usługi"))
    with pytest.raises(gugik.BladUslugi):
        gugik.szukaj_dzialki(zapytanie)


def test_zly_obreb_ma_osobny_komunikat(monkeypatch):
    monkeypatch.setattr(gugik, "_pobierz", lambda url, params, **k: "-1 brak wyników\n")
    with pytest.raises(gugik.BladUslugi, match="obrębu „Tomiczkii”"):
        gugik.szukaj_dzialki("Tomiczkii 610")


def test_klikniecie_poza_polska():
    with pytest.raises(gugik.BladUslugi, match="poza Polską"):
        gugik.dzialka_w_punkcie(48.85, 2.35)


# --- pamięć podręczna i brak sieci --------------------------------------------------------
class _Odp:
    def __init__(self, tekst, kod=200):
        self.content = tekst.encode("utf-8")
        self.status_code = kod


def test_bledy_nie_trafiaja_do_cache(monkeypatch, tmp_path):
    monkeypatch.setattr(K, "KATALOG_CACHE", tmp_path)
    monkeypatch.setattr(gugik.requests, "get", lambda *a, **k: _Odp("-1 brak wyników\nusługa nie zwróciła odpowiedzi"))
    with pytest.raises(gugik.BladUslugi):
        gugik.szukaj_dzialki("302114_5.0017.610")
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(gugik.requests, "get", lambda *a, **k: _Odp(plik("uldk_tomiczki_53_2.txt")))
    gugik.szukaj_dzialki("302114_5.0017.53/2")
    assert len(list(tmp_path.iterdir())) == 1
    # druga próba bez sieci – z pamięci podręcznej
    monkeypatch.setattr(gugik.requests, "get", lambda *a, **k: pytest.fail("powinno być z cache"))
    assert gugik.szukaj_dzialki("302114_5.0017.53/2")[0]["numer"] == "53/2"


def test_brak_internetu_czytelny_komunikat(monkeypatch, tmp_path):
    monkeypatch.setattr(K, "KATALOG_CACHE", tmp_path)

    def bez_sieci(*a, **k):
        raise gugik.requests.ConnectionError("brak")

    monkeypatch.setattr(gugik.requests, "get", bez_sieci)
    with pytest.raises(gugik.BladUslugi, match="internet"):
        gugik.szukaj_dzialki("Tomiczki 53/2")
    with pytest.raises(gugik.BladUslugi):
        gugik.sprawdz_mpzp(336000, 498400)


def test_dekodowanie_utf8_bez_charset():
    tekst = "Plan „Park Golęcin” – Łódź".encode("utf-8")
    assert gugik._dekoduj(tekst) == "Plan „Park Golęcin” – Łódź"
    assert gugik._dekoduj("Stęszew".encode("cp1250")) == "Stęszew"


# --- KIMPZP i NMT ---------------------------------------------------------------------------
def test_mpzp_jest_plan():
    w = gugik.parsuj_mpzp(plik("kimpzp_poznan.html"))
    assert w["jest_plan"] is True
    assert "Park Golęcin" in w["plany"][0]["tytul"] and w["plany"][0]["dokument"].startswith("https://")


def test_mpzp_brak_planu():
    w = gugik.parsuj_mpzp(plik("kimpzp_brak.html"))
    assert w["jest_plan"] is False


@pytest.mark.parametrize("html", ["", "<ServiceExceptionReport>błąd</ServiceExceptionReport>",
                                  "<html><body>FeatureInfoCollection - layer name: 'app.AktPlanowania'</body></html>"])
def test_mpzp_nie_wiadomo(html):
    assert gugik.parsuj_mpzp(html)["jest_plan"] is None


def test_nmt_lista_punktow(monkeypatch):
    zapytania = []

    def falszywe(url, params, **kw):
        zapytania.append(params)
        return plik("nmt_lista.txt")

    monkeypatch.setattr(gugik, "_pobierz", falszywe)
    t = gugik.profil_terenu([[336000, 498400], [335950, 498300]])
    assert zapytania[0]["list"] == "498400.00 336000.00,498300.00 335950.00"  # kolejność N E
    assert t["wysokosci"] == [100.5, 100.6] and t["roznica"] == pytest.approx(0.1)


# --- na żywo (opcjonalnie) -------------------------------------------------------------------
@NA_ZYWO
def test_na_zywo_tomiczki():
    d = gugik.szukaj_dzialki("Tomiczki 53/2")[0]
    assert d["gmina"] == "Stęszew" and d["epsg"] == 2180
    assert gugik.dzialka_w_punkcie(*gugik.na_wgs84([[336000, 498400]], 2180)[0])["numer"] == "53/2"
    assert gugik.sprawdz_mpzp(336000, 498400)["jest_plan"] is False
    assert 80 < gugik.profil_terenu([[336000, 498400], [335950, 498300]])["h_min"] < 120


@NA_ZYWO
def test_na_zywo_dzialka_610_tomiczki():
    """Przypadek z zadania: w ULDK obręb Tomiczki nie ma działki nr 610 (stan 23.12.2026)."""
    with pytest.raises(gugik.BladUslugi, match="nie znalazła działki nr 610"):
        gugik.szukaj_dzialki("Tomiczki 610")
