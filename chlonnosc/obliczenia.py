"""Obliczenia chłonności działki.

Wejście: projekt (słownik zapisany przez aplikację, patrz model danych w docs/UML.md).
Wyjście: słownik wyników z ostrzeżeniami i parametrem ograniczającym.
"""
from __future__ import annotations

import math

from . import konfiguracja as K
from .geometria import (ZlaGeometria, kierunek_krawedzi, krawedzie, obszar_zabudowy, obwod, powierzchnia,
                        srodek_ciezkosci, waliduj_punkty, wymiary_prostokata_otaczajacego, wymiary_wzdluz)

# Orientacyjna wysokość kondygnacji do szacunku liczby kondygnacji z maks. wysokości budynku [m]
WYSOKOSC_KONDYGNACJI = 3.0

# Definicja wskaźników: klucz → (etykieta, jednostka, czy liczba)
WSKAZNIKI = {
    "przeznaczenie": ("Przeznaczenie terenu / rodzaj zabudowy", "symbol", False),
    "zabudowa_proc": ("Maks. powierzchnia zabudowy", "% działki", True),
    "intensywnosc_min": ("Min. intensywność zabudowy", "–", True),
    "intensywnosc_max": ("Maks. intensywność zabudowy", "–", True),
    "pbc_proc": ("Min. powierzchnia biologicznie czynna", "% działki", True),
    "kondygnacje_max": ("Maks. liczba kondygnacji nadziemnych", "szt.", True),
    "wysokosc_max": ("Maks. wysokość zabudowy", "m", True),
    "wysokosc_elewacji": ("Wysokość górnej krawędzi elewacji frontowej", "m", True),
    "linia_zabudowy_m": ("Linia zabudowy – odległość od drogi", "m", True),
    "szer_elewacji_min": ("Min. szerokość elewacji frontowej", "m", True),
    "szer_elewacji_max": ("Maks. szerokość elewacji frontowej", "m", True),
    "dach_typ": ("Rodzaj dachu", "", False),
    "dach_kat_min": ("Min. kąt nachylenia dachu", "°", True),
    "dach_kat_max": ("Maks. kąt nachylenia dachu", "°", True),
    "kalenica": ("Układ kalenicy względem drogi", "", False),
    "parking_na_mieszk": ("Miejsca postojowe na 1 mieszkanie", "szt.", True),
    "min_pow_dzialki": ("Min. powierzchnia nowo wydzielanej działki", "m²", True),
}


def liczba(v) -> float | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    s = str(v).strip().replace(" ", "").replace(",", ".")
    try:
        x = float(s)
        return x if math.isfinite(x) else None
    except ValueError:
        return None


def wartosc(projekt: dict, klucz: str) -> float | None:
    """Wartość liczbowa wskaźnika lub None (pusty, „plan nie określa”, nieliczbowy)."""
    w = (projekt.get("wskazniki") or {}).get(klucz) or {}
    if not isinstance(w, dict) or w.get("brak"):
        return None
    if w.get("status") == "zaproponowany":
        return None  # propozycja z PDF czeka na zatwierdzenie użytkownika – nie liczymy jej
    return liczba(w.get("wartosc"))


def zalozenie(projekt: dict, klucz: str) -> float | None:
    """Założenie użytkownika albo wartość domyślna z konfiguracji (None, gdy domyślnej nie ma)."""
    v = liczba((projekt.get("zalozenia") or {}).get(klucz))
    if v is not None:
        return v
    d = K.DOMYSLNE_ZALOZENIA.get(klucz)
    return float(d) if d is not None else None


def odsuniecia_krawedzi(projekt: dict, pts: list) -> list[float]:
    """Odsunięcie dla każdej krawędzi: front = linia zabudowy (lub założenie), reszta = boki.
    Użytkownik może nadpisać wartość dla dowolnej krawędzi (zalozenia.odsuniecia_reczne)."""
    n = len(pts)
    front = int((projekt.get("dzialka") or {}).get("krawedz_frontu") or 0) % max(n, 1)
    lz = wartosc(projekt, "linia_zabudowy_m")
    d_front = lz if lz is not None else zalozenie(projekt, "odsuniecie_front")
    d_boki = zalozenie(projekt, "odsuniecie_boki")
    reczne = (projekt.get("zalozenia") or {}).get("odsuniecia_reczne") or {}
    out = []
    for i in range(n):
        d = d_front if i == front else d_boki
        r = liczba(reczne.get(str(i)))
        out.append(r if r is not None else d)
    return out


def oblicz(projekt: dict) -> dict:
    dz = projekt.get("dzialka") or {}
    r: dict = {"ostrzezenia": [], "uwagi": []}
    if not dz.get("punkty"):
        r["ostrzezenia"].append("Brak granicy działki – wyszukaj działkę w ULDK, wczytaj DXF albo kliknij „Przykład”.")
        r["pow_dzialki"] = None
        return r
    try:
        pts = waliduj_punkty(dz.get("punkty"))
    except ZlaGeometria as e:
        r["ostrzezenia"].append(f"Niepoprawna granica działki: {e}")
        r["pow_dzialki"] = None
        return r

    A = powierzchnia(pts)
    kr = krawedzie(pts)
    front = int(dz.get("krawedz_frontu") or 0) % len(pts)
    szer, gleb = wymiary_prostokata_otaczajacego(pts, front)
    r.update({
        "pow_dzialki": A, "obwod": obwod(pts), "punkty": pts, "srodek": srodek_ciezkosci(pts),
        "krawedzie": [{"nr": k["nr"], "dlugosc": k["dlugosc"], "azymut": k["azymut"]} for k in kr],
        "krawedz_frontu": front, "dl_frontu": kr[front]["dlugosc"], "szerokosc": szer, "glebokosc": gleb,
    })

    # obszar dopuszczalnej zabudowy
    ods = odsuniecia_krawedzi(projekt, pts)
    oz = obszar_zabudowy(pts, ods)
    r.update({"odsuniecia": ods, "obszar_zabudowy": oz["wielokaty"], "pow_obszaru_zabudowy": oz["powierzchnia"],
              "metoda_obszaru": oz["metoda"]})
    r["ostrzezenia"] += oz["ostrzezenia"]
    if oz["powierzchnia"] <= 0.5:
        r["ostrzezenia"].append("Po odsunięciach od granic nie zostaje miejsce na budynek – sprawdź odsunięcia i kształt działki.")

    zab_proc = wartosc(projekt, "zabudowa_proc")
    i_max = wartosc(projekt, "intensywnosc_max")
    i_min = wartosc(projekt, "intensywnosc_min")
    pbc_proc = wartosc(projekt, "pbc_proc")
    kond = wartosc(projekt, "kondygnacje_max")
    r["kondygnacje_zrodlo"] = "dokument" if kond is not None else None
    if kond is None:
        kz = zalozenie(projekt, "kondygnacje_domyslne")
        h = wartosc(projekt, "wysokosc_max")
        if kz is not None and kz > 0:
            kond = kz
            r["kondygnacje_zrodlo"] = "założenie"
            r["uwagi"].append(f"Liczba kondygnacji przyjęta z założeń projektowych: {kz:g}.")
        elif h is not None and h > 0:
            kond = float(max(1, math.floor(h / WYSOKOSC_KONDYGNACJI)))
            r["kondygnacje_zrodlo"] = "szacunek z wysokości"
            r["uwagi"].append(f"Dokument nie podaje liczby kondygnacji – przyjęto {kond:g} z maks. wysokości "
                              f"{h:g} m (ok. {WYSOKOSC_KONDYGNACJI:g} m na kondygnację). Możesz to zmienić w założeniach.")
    r["kondygnacje_przyjete"] = kond
    parking = wartosc(projekt, "parking_na_mieszk")

    for nazwa, v, lo, hi in (("Maks. powierzchnia zabudowy", zab_proc, 0, 100), ("PBC", pbc_proc, 0, 100),
                             ("Intensywność maks.", i_max, 0, 10), ("Liczba kondygnacji", kond, 0, 30)):
        if v is not None and not (lo <= v <= hi):
            r["ostrzezenia"].append(f"{nazwa}: wartość {v} wygląda na błędną (oczekiwano {lo}–{hi}).")

    # powierzchnia zabudowy: limit z planu i limit geometryczny
    lim_zab = []
    if zab_proc is not None:
        lim_zab.append(("wskaźnik powierzchni zabudowy", A * zab_proc / 100))
    if oz["powierzchnia"] > 0:
        lim_zab.append(("obszar dopuszczalnej zabudowy (odsunięcia od granic)", oz["powierzchnia"]))
    if pbc_proc is not None and lim_zab:
        # zabudowa nie może zająć terenu, który musi pozostać biologicznie czynny
        lim_zab.append(("minimalna powierzchnia biologicznie czynna", A * (1 - pbc_proc / 100)))
    r["max_zabudowa_plan"] = A * zab_proc / 100 if zab_proc is not None else None
    if lim_zab:
        nazwa, v = min(lim_zab, key=lambda x: x[1])
        r["max_zabudowa"] = v
        r["ogranicza_zabudowe"] = nazwa if len(lim_zab) > 1 else None
    else:
        r["max_zabudowa"] = None
        r["ogranicza_zabudowe"] = None

    # powierzchnia całkowita
    lim_calk = []
    if i_max is not None:
        lim_calk.append(("maksymalna intensywność zabudowy", A * i_max))
    if r["max_zabudowa"] is not None and kond is not None:
        lim_calk.append(("powierzchnia zabudowy × liczba kondygnacji", r["max_zabudowa"] * kond))
    if lim_calk:
        nazwa, v = min(lim_calk, key=lambda x: x[1])
        r["max_calkowita"] = v
        r["ogranicza_calkowita"] = nazwa if len(lim_calk) > 1 else None
    else:
        r["max_calkowita"] = None
        r["ogranicza_calkowita"] = None

    r["min_calkowita"] = A * i_min if i_min is not None else None
    if r["min_calkowita"] is not None and r["max_calkowita"] is not None and r["max_calkowita"] < r["min_calkowita"]:
        r["ostrzezenia"].append("Minimalnej intensywności zabudowy nie da się osiągnąć przy pozostałych ograniczeniach.")

    r["min_pbc"] = A * pbc_proc / 100 if pbc_proc is not None else None
    if r["max_zabudowa"] is not None and r["min_pbc"] is not None:
        r["bilans_utwardzenia"] = A - r["max_zabudowa"] - r["min_pbc"]
        if r["bilans_utwardzenia"] < 0:
            r["ostrzezenia"].append("Zabudowa i powierzchnia biologicznie czynna razem przekraczają powierzchnię działki – "
                                    "realna zabudowa będzie mniejsza.")
            r["max_zabudowa_bilans"] = A - r["min_pbc"]
    else:
        r["bilans_utwardzenia"] = None

    wsp = zalozenie(projekt, "wsp_pum")
    sr = zalozenie(projekt, "sr_mieszkanie")
    r["wsp_pum"], r["sr_mieszkanie"] = wsp, sr
    r["pum"] = r["max_calkowita"] * wsp if r["max_calkowita"] is not None else None
    r["mieszkania"] = int(r["pum"] // sr) if r["pum"] is not None and sr > 0 else None
    r["miejsca_postojowe"] = math.ceil(r["mieszkania"] * parking) if r["mieszkania"] is not None and parking is not None else None
    przezn = str(((projekt.get("wskazniki") or {}).get("przeznaczenie") or {}).get("wartosc") or "").lower()
    if r["mieszkania"] is not None and ("jednorodzin" in przezn or "mn" == przezn.strip("0123456789 ")):
        r["uwagi"].append("Teren zabudowy jednorodzinnej: liczba mieszkań to wartość teoretyczna – w praktyce dom "
                          "jednorodzinny ma 1–2 lokale.")

    # zgodności geometryczne
    pmin = wartosc(projekt, "min_pow_dzialki")
    if pmin is not None and A < pmin:
        r["ostrzezenia"].append(f"Działka ({A:.0f} m²) jest mniejsza niż minimalna powierzchnia działki z planu ({pmin:.0f} m²).")
    smin = wartosc(projekt, "szer_elewacji_min")
    if smin is not None and oz["wielokaty"]:
        ux, uy = kierunek_krawedzi(pts, front)
        szer_obszaru = max(wymiary_wzdluz(w, ux, uy)[0] for w in oz["wielokaty"])
        r["szer_obszaru_zabudowy"] = szer_obszaru
        if szer_obszaru + 1e-6 < smin:
            r["ostrzezenia"].append(f"Obszar zabudowy ma ok. {szer_obszaru:.1f} m szerokości wzdłuż frontu – mniej niż wymagana "
                                    f"minimalna szerokość elewacji frontowej ({smin:.1f} m).")
    return r


def parametr_ograniczajacy(r: dict) -> str:
    if r.get("ogranicza_calkowita") or r.get("ogranicza_zabudowe"):
        czesci = []
        if r.get("ogranicza_zabudowe"):
            czesci.append(f"powierzchnię zabudowy ogranicza {r['ogranicza_zabudowe']}")
        if r.get("ogranicza_calkowita"):
            czesci.append(f"powierzchnię całkowitą ogranicza {r['ogranicza_calkowita']}")
        return "; ".join(czesci).capitalize() + "."
    return "Uzupełnij wskaźniki, aby wskazać parametr ograniczający."
