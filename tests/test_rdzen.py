"""Testy rdzenia: układy, geometria, obliczenia, checklista, WZ (bez internetu)."""
import pytest

from chlonnosc import checklista, obliczenia, wz
from chlonnosc.demo import projekt_demo
from chlonnosc.geometria import obszar_zabudowy, powierzchnia, wkt_na_wielokaty
from chlonnosc.uklady import plaski_na_wgs84, wgs84_na_plaski, zgadnij_uklad

PROSTOKAT = [[0, 0], [30, 0], [30, 40], [0, 40]]


def projekt(pts=PROSTOKAT, **wsk):
    return {"dzialka": {"punkty": pts, "krawedz_frontu": 0},
            "wskazniki": {k: {"wartosc": v, "zrodlo": "test"} for k, v in wsk.items()}}


def test_pkin_w_ukladzie_1992():
    e, n = wgs84_na_plaski(52.2319, 21.0067, 2180)
    assert e == pytest.approx(637000, abs=2) and n == pytest.approx(486991, abs=2)


@pytest.mark.parametrize("epsg", [2176, 2177, 2178, 2179, 2180])
def test_przeliczenie_tam_i_z_powrotem(epsg):
    lat, lon = {2176: (51.1, 15.0), 2177: (52.3, 17.0), 2178: (52.2, 21.0), 2179: (50.0, 23.5), 2180: (52.29, 16.7)}[epsg]
    e, n = wgs84_na_plaski(lat, lon, epsg)
    lat2, lon2 = plaski_na_wgs84(e, n, epsg)
    assert lat2 == pytest.approx(lat, abs=1e-6) and lon2 == pytest.approx(lon, abs=1e-6)
    assert zgadnij_uklad(e, n) == epsg


def test_wkt_srid_i_powierzchnia():
    w, srid = wkt_na_wielokaty("SRID=2180;POLYGON((0 0,10 0,10 10,0 10,0 0))")
    assert srid == 2180 and powierzchnia(w[0]) == pytest.approx(100)


@pytest.mark.parametrize("pts", [PROSTOKAT, PROSTOKAT[::-1]])
def test_obszar_zabudowy_niezalezny_od_kierunku(pts):
    # krawędź 0 w obu wariantach to inna krawędź, ale odsunięcia 6/4/4/4 dają ten sam typ wyniku
    oz = obszar_zabudowy(pts, [6, 4, 4, 4])
    assert oz["powierzchnia"] > 0 and not oz["ostrzezenia"]


def test_obliczenia_prostokat():
    r = obliczenia.oblicz(projekt(zabudowa_proc="30", intensywnosc_max="0,6", pbc_proc="50", kondygnacje_max="2", linia_zabudowy_m="6"))
    assert r["pow_dzialki"] == pytest.approx(1200)
    assert r["pow_obszaru_zabudowy"] == pytest.approx(22 * 30)
    assert r["max_zabudowa"] == pytest.approx(360)
    assert r["max_calkowita"] == pytest.approx(720)
    assert r["min_pbc"] == pytest.approx(600)
    assert r["bilans_utwardzenia"] == pytest.approx(240)


def test_obszar_ogranicza_zabudowe_na_waskiej_dzialce():
    r = obliczenia.oblicz(projekt([[0, 0], [14, 0], [14, 50], [0, 50]], zabudowa_proc="60"))
    assert r["max_zabudowa"] == pytest.approx(r["pow_obszaru_zabudowy"])
    assert "obszar" in r["ogranicza_zabudowe"]


def test_bledne_dane_nie_wywalaja():
    for p in [{}, {"dzialka": {"punkty": [[0, 0], [1, 1]]}}, projekt(zabudowa_proc="abc", kondygnacje_max="")]:
        r = obliczenia.oblicz(p)
        checklista.ocen(p, r)
        obliczenia.parametr_ograniczajacy(r)


def test_odsuniecia_reczne():
    p = projekt()
    p["zalozenia"] = {"odsuniecia_reczne": {"1": "0"}}
    r = obliczenia.oblicz(p)
    assert r["odsuniecia"][1] == 0


def test_checklista_ryzyko_za_malej_dzialki():
    p = projekt(min_pow_dzialki="2000")
    pkt = {x["id"]: x for x in checklista.ocen(p, obliczenia.oblicz(p))}
    assert pkt["pow_min"]["status"] == "ryzyko"
    assert checklista.podsumowanie(list(pkt.values()))["liczby"]["ryzyko"] >= 1


@pytest.mark.parametrize("odp,wynik", [
    ({"mpzp": True}, "niepotrzebne"), ({}, "brak_danych"),
    ({"mpzp": False, "plan_ogolny": False}, "ryzyko"),
    ({"mpzp": False, "plan_ogolny": True, "ouz": True, "sasiedztwo": True, "droga": True, "media": True, "grunty": True}, "mozliwe"),
    ({"mpzp": False, "plan_ogolny": True, "ouz": True, "droga": True, "media": True}, "do_wyjasnienia"),
    ({"mpzp": False, "plan_ogolny": True, "ouz": False, "wyjatek": False}, "ryzyko"),
    ({"mpzp": False, "plan_ogolny": True, "ouz": False, "wyjatek": True, "sasiedztwo": True, "droga": True,
      "media": True, "grunty": True}, "mozliwe"),
    ({"mpzp": False, "wniosek_przed": True, "plan_ogolny": False, "sasiedztwo": True, "droga": True,
      "media": True, "grunty": True}, "mozliwe"),
    ({"mpzp": False, "plan_ogolny": True, "ouz": True, "sasiedztwo": True, "droga": False}, "ryzyko"),
    ({"mpzp": False, "plan_ogolny": None}, "brak_danych"),
    ("zle dane", "brak_danych"),
])
def test_kwalifikacja_wz(odp, wynik):
    assert wz.kwalifikuj(odp)["wynik"] == wynik


def test_demo_kompletne():
    p = projekt_demo()
    r = obliczenia.oblicz(p)
    assert 1100 < r["pow_dzialki"] < 1300 and r["max_zabudowa"] > 0


def test_dzialka_wklesla_bez_bledu():
    L = [[0, 0], [40, 0], [40, 15], [15, 15], [15, 40], [0, 40]]
    oz = obszar_zabudowy(L, [4] * 6)
    # dokładnie ok. 399–403 m² (dwa ramiona 32×7 m i 7×32 m)
    assert 390 < oz["powierzchnia"] < 410
