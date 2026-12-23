"""Checklista końcowej analizy działki.

Każdy punkt ma status: OK, ryzyko, do sprawdzenia, nie dotyczy.
Punkty automatyczne wynikają z danych i obliczeń; pozostałe wypełnia użytkownik,
a program podpowiada, gdzie to sprawdzić.
"""
from __future__ import annotations

from .obliczenia import WSKAZNIKI, liczba, wartosc

STATUSY = ["do sprawdzenia", "OK", "ryzyko", "nie dotyczy"]

PUNKTY = [
    # id, obszar, nazwa, gdzie sprawdzić
    ("granica", "Geometria", "Granica działki wczytana i zamknięta", "ULDK / mapa do celów projektowych"),
    ("zrodla", "Planowanie", "Wskaźniki z dokumentu mają podane źródło", "MPZP / decyzja WZ"),
    ("obszar", "Geometria", "Po odsunięciach od granic mieści się budynek", "obliczenia, warunki techniczne"),
    ("bilans", "Wskaźniki", "Zabudowa + PBC mieszczą się na działce", "obliczenia"),
    ("intensywnosc", "Wskaźniki", "Minimalna intensywność jest osiągalna", "obliczenia"),
    ("pow_min", "Planowanie", "Działka spełnia minimalną powierzchnię z planu", "MPZP"),
    ("elewacja", "Geometria", "Szerokość obszaru zabudowy pozwala na wymaganą elewację frontową", "WZ / MPZP"),
    ("mpzp", "Planowanie", "Ustalona podstawa: MPZP albo ścieżka WZ", "Krajowa Integracja MPZP, gmina"),
    ("plan_ogolny", "Planowanie", "Plan ogólny gminy / obszar uzupełnienia zabudowy (gdy brak MPZP)", "Geoportal Krajowy, Rejestr Urbanistyczny"),
    ("droga", "Dostęp", "Dostęp do drogi publicznej (bezpośredni lub przez służebność)", "mapa ewidencyjna, KW"),
    ("media", "Media", "Woda, kanalizacja, energia, gaz w zasięgu; warunki przyłączenia", "KIUT, gestorzy sieci"),
    ("sieci", "Media", "Strefy ochronne sieci nie kolidują z obszarem zabudowy", "mapa do celów projektowych"),
    ("grunty", "Grunty", "Klasoużytki – czy potrzebne wyłączenie z produkcji rolnej/leśnej", "wypis z EGiB"),
    ("teren", "Teren", "Spadek terenu i warunki gruntowe", "NMT, wizja lokalna, opinia geotechniczna"),
    ("ochrona", "Ochrona", "Ochrona konserwatorska, przyrodnicza, strefy zalewowe", "MPZP, rejestr zabytków, ISOK"),
    ("drzewa", "Teren", "Drzewa i zieleń do zachowania", "wizja lokalna, inwentaryzacja zieleni"),
    ("kw", "Stan prawny", "Księga wieczysta, służebności, obciążenia", "ekw.ms.gov.pl"),
]


def ocen(projekt: dict, wynik: dict, otoczenie: dict | None = None) -> list[dict]:
    otoczenie = otoczenie or projekt.get("otoczenie") or {}
    reczne = projekt.get("checklista") or {}
    wsk = projekt.get("wskazniki") or {}
    auto: dict[str, tuple[str, str]] = {}

    A = wynik.get("pow_dzialki")
    auto["granica"] = ("OK", f"{A:.2f} m²") if A else ("ryzyko", "brak granicy")

    uzupelnione = [k for k, w in wsk.items() if (w or {}).get("wartosc") not in (None, "") and not (w or {}).get("brak")]
    bez_zrodla = [WSKAZNIKI.get(k, (k,))[0] for k in uzupelnione if not (wsk[k] or {}).get("zrodlo")]
    czekajace = [WSKAZNIKI.get(k, (k,))[0] for k in uzupelnione if (wsk[k] or {}).get("status") == "zaproponowany"]
    if not uzupelnione:
        auto["zrodla"] = ("do sprawdzenia", "brak wpisanych wskaźników")
    elif czekajace:
        auto["zrodla"] = ("do sprawdzenia", f"{len(czekajace)} propozycji z PDF czeka na zatwierdzenie (nie są liczone)")
    elif bez_zrodla:
        auto["zrodla"] = ("ryzyko", "bez źródła: " + ", ".join(bez_zrodla[:4]) + ("…" if len(bez_zrodla) > 4 else ""))
    else:
        auto["zrodla"] = ("OK", f"{len(uzupelnione)} wskaźników ze źródłem")

    if A:
        po = wynik.get("pow_obszaru_zabudowy") or 0
        auto["obszar"] = ("OK", f"{po:.0f} m² obszaru zabudowy") if po > 30 else ("ryzyko", f"tylko {po:.0f} m²")
        b = wynik.get("bilans_utwardzenia")
        if b is not None:
            auto["bilans"] = ("OK", f"zostaje {b:.0f} m² na dojazdy i utwardzenia") if b >= 0 else ("ryzyko", f"brakuje {-b:.0f} m²")
        if wynik.get("min_calkowita") is not None and wynik.get("max_calkowita") is not None:
            auto["intensywnosc"] = (("OK", "") if wynik["max_calkowita"] >= wynik["min_calkowita"] else ("ryzyko", "nieosiągalna"))
        else:
            auto["intensywnosc"] = ("nie dotyczy", "plan nie określa minimum") if (wsk.get("intensywnosc_min") or {}).get("brak") else None
        pm = wartosc(projekt, "min_pow_dzialki")  # pomija niezatwierdzone propozycje
        if pm is not None:
            auto["pow_min"] = ("OK", f"{A:.0f} ≥ {pm:.0f} m²") if A >= pm else ("ryzyko", f"działka za mała ({A:.0f} < {pm:.0f} m²)")
        smin = wartosc(projekt, "szer_elewacji_min")
        if wynik.get("szer_obszaru_zabudowy") is not None and smin is not None:
            auto["elewacja"] = ("OK", f"{wynik['szer_obszaru_zabudowy']:.1f} m") if wynik["szer_obszaru_zabudowy"] >= smin else ("ryzyko", f"{wynik['szer_obszaru_zabudowy']:.1f} m < {smin:.1f} m")

    mp = otoczenie.get("mpzp")
    if isinstance(mp, dict) and "jest_plan" in mp:
        if mp["jest_plan"] is None:
            auto["mpzp"] = ("do sprawdzenia", "KIMPZP: nie udało się ustalić – sprawdź w gminie")
        else:
            auto["mpzp"] = ("OK", "w punkcie jest plan miejscowy (orientacyjnie)") if mp["jest_plan"] else ("do sprawdzenia", "brak planu w KIMPZP – ścieżka WZ")
        if mp["jest_plan"]:
            auto["plan_ogolny"] = ("nie dotyczy", "działka objęta MPZP")
    teren = otoczenie.get("teren")
    if isinstance(teren, dict) and teren.get("spadek_max_proc") is not None:
        s = teren["spadek_max_proc"]
        auto["teren"] = ("OK", f"spadek do {s:.1f}%") if s < 5 else (("do sprawdzenia", f"spadek do {s:.1f}%") if s < 12 else ("ryzyko", f"spadek do {s:.1f}%"))

    out = []
    for pid, obszar, nazwa, gdzie in PUNKTY:
        a = auto.get(pid)
        r = reczne.get(pid) or {}
        if a:
            status, opis = a
            out.append({"id": pid, "obszar": obszar, "nazwa": nazwa, "gdzie": gdzie, "status": status,
                        "automatyczny": True, "opis": opis, "uwagi": r.get("uwagi", "")})
        else:
            out.append({"id": pid, "obszar": obszar, "nazwa": nazwa, "gdzie": gdzie,
                        "status": r.get("status") if r.get("status") in STATUSY else "do sprawdzenia",
                        "automatyczny": False, "opis": "", "uwagi": r.get("uwagi", "")})
    return out


def podsumowanie(punkty: list[dict]) -> dict:
    licz = {s: 0 for s in STATUSY}
    for p in punkty:
        licz[p["status"]] = licz.get(p["status"], 0) + 1
    if licz["ryzyko"]:
        ocena = "Działka wymaga wyjaśnienia ryzyk przed decyzją."
    elif licz["do sprawdzenia"]:
        ocena = "Brak wykrytych ryzyk, ale część punktów trzeba jeszcze sprawdzić."
    else:
        ocena = "Wszystkie punkty sprawdzone, bez wykrytych ryzyk."
    return {"liczby": licz, "ocena": ocena}
