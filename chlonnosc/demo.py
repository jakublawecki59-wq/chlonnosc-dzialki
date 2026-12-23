"""Projekt przykładowy – działa bez internetu.

Działka jest FIKCYJNA (kształt i położenie wymyślone w okolicy Stęszewa,
żeby mapa pokazała realny kontekst). Wskaźniki pochodzą z fikcyjnej decyzji
data/test/decyzja_wz_przyklad.pdf.
"""
from __future__ import annotations

import copy

from .uklady import wgs84_na_plaski

_E0, _N0 = wgs84_na_plaski(52.2856, 16.7015, 2180)
# obrys względem punktu bazowego [m], przeciwnie do ruchu wskazówek zegara, krawędź 1 = front od drogi
_KSZTALT = [[0.0, 0.0], [27.5, -1.2], [29.0, 23.0], [26.0, 44.5], [1.5, 42.0]]

_W = lambda v, z, s="zatwierdzony": {"wartosc": v, "zrodlo": z, "status": s, "brak": False}  # noqa: E731
_Z = "decyzja_wz_przyklad.pdf"

PROJEKT_DEMO = {
    "nazwa": "Przykład – działka 610 (fikcyjna)",
    "dzialka": {
        "zrodlo": "dane przykładowe (fikcyjne)",
        "teryt": "000000_0.0000.610",
        "wojewodztwo": "wielkopolskie", "powiat": "poznański", "gmina": "Przykładowo", "obreb": "Testowo", "numer": "610",
        "epsg": 2180,
        "punkty": [[round(_E0 + x, 2), round(_N0 + y, 2)] for x, y in _KSZTALT],
        "krawedz_frontu": 0,
    },
    "wskazniki": {
        "przeznaczenie": _W("zabudowa mieszkaniowa jednorodzinna", _Z + ", s. 1"),
        "zabudowa_proc": _W("30", _Z + ", s. 1, pkt 1b"),
        "pbc_proc": _W("50", _Z + ", s. 2, pkt 1f"),
        "kondygnacje_max": _W("2", _Z + ", s. 1, pkt 1d"),
        "wysokosc_max": _W("9", _Z + ", s. 1, pkt 1d"),
        "wysokosc_elewacji": _W("4,5", _Z + ", s. 1, pkt 1d"),
        "linia_zabudowy_m": _W("6", _Z + ", s. 1, pkt 1a"),
        "szer_elewacji_min": _W("10", _Z + ", s. 1, pkt 1c"),
        "szer_elewacji_max": _W("16", _Z + ", s. 1, pkt 1c"),
        "dach_typ": _W("dwuspadowy lub wielospadowy", _Z + ", s. 2, pkt 1e"),
        "dach_kat_min": _W("30", _Z + ", s. 2, pkt 1e"),
        "dach_kat_max": _W("45", _Z + ", s. 2, pkt 1e"),
        "kalenica": _W("równoległa do frontu", _Z + ", s. 2, pkt 1e"),
        "parking_na_mieszk": _W("2", _Z + ", s. 2, pkt 1g"),
        "intensywnosc_min": {"wartosc": "", "zrodlo": "decyzja WZ nie określa", "status": "brak", "brak": True},
        "intensywnosc_max": {"wartosc": "", "zrodlo": "decyzja WZ nie określa", "status": "brak", "brak": True},
    },
    "zalozenia": {"wsp_pum": 0.75, "sr_mieszkanie": 120, "odsuniecie_boki": 4.0, "odsuniecie_front": 6.0},
    "checklista": {"droga": {"status": "OK", "uwagi": "zjazd z drogi gminnej dz. 611 (wg decyzji)"},
                   "media": {"status": "do sprawdzenia", "uwagi": "brak kanalizacji – zbiornik bezodpływowy"}},
    "wz": {"mpzp": False, "wniosek_przed": False, "plan_ogolny": True, "ouz": True, "wyjatek": False,
           "sasiedztwo": True, "droga": True, "media": True, "grunty": True},
    "zamierzenie": {"funkcja": "budynek mieszkalny jednorodzinny wolnostojący", "kondygnacje": "2 (parter + poddasze użytkowe)",
                    "obecne": "teren niezabudowany (łąka)", "lokale": "1", "odl_okna": "4,0", "odl_bez_okien": "4,0",
                    "dach": "dwuspadowy, 40°, kalenica równoległa do frontu", "woda": "z gminnej sieci wodociągowej",
                    "scieki": "szczelny zbiornik bezodpływowy", "energia": "z sieci elektroenergetycznej",
                    "droga": "istniejący zjazd z drogi gminnej, działka nr 611"},
    "otoczenie": {},
}


def projekt_demo() -> dict:
    return copy.deepcopy(PROJEKT_DEMO)
