"""Odczyt i zapis plików DXF bez dodatkowych bibliotek.

Odczyt: encje LWPOLYLINE, POLYLINE/VERTEX, LINE, TEXT/MTEXT (tylko treść do
podpowiedzi numerów działek). Łuki (bulge) są pomijane – dla map do celów
projektowych granice działek są łamanymi.
Zapis: DXF R12 (AC1009), czytany przez Archicada, AutoCAD-a, QGIS i BricsCAD.
"""
from __future__ import annotations

import re

from .geometria import oczysc, powierzchnia

ZNACZENIA = ["–", "granica działki", "budynki istniejące", "linia zabudowy", "drogi", "sieci uzbrojenia", "inne"]


def _pary(tekst: str):
    linie = tekst.splitlines()
    for i in range(0, len(linie) - 1, 2):
        kod = linie[i].strip()
        if kod.lstrip("-").isdigit():
            yield int(kod), linie[i + 1].strip()


def wczytaj_dxf(dane: bytes | str) -> dict:
    """Zwraca {"encje": [...], "warstwy": {nazwa: liczba}, "teksty": [...]}."""
    if isinstance(dane, bytes):
        for kod in ("utf-8", "cp1250", "latin-1"):
            try:
                tekst = dane.decode(kod)
                break
            except UnicodeDecodeError:
                continue
    else:
        tekst = dane
    encje: list[dict] = []
    teksty: list[dict] = []
    w_encjach = False
    biezaca: dict | None = None
    poli: dict | None = None
    wierzcholek: list | None = None

    def zamknij():
        nonlocal biezaca
        if biezaca is not None:
            if biezaca["typ"] == "tekst":
                if biezaca.get("tresc"):
                    teksty.append(biezaca)
            elif len(biezaca["punkty"]) >= 2:
                encje.append(biezaca)
        biezaca = None

    for kod, war in _pary(tekst):
        if kod == 2 and war == "ENTITIES":
            w_encjach = True
            continue
        if not w_encjach:
            continue
        if kod == 0:
            if wierzcholek is not None and poli is not None:
                poli["punkty"].append(wierzcholek)
                wierzcholek = None
            if war == "VERTEX" and poli is not None:
                wierzcholek = [0.0, 0.0]
                continue
            if war == "SEQEND" and poli is not None:
                if len(poli["punkty"]) >= 2:
                    encje.append(poli)
                poli = None
                continue
            zamknij()
            if war == "LWPOLYLINE":
                biezaca = {"typ": "polilinia", "warstwa": "0", "punkty": [], "zamknieta": False}
            elif war == "LINE":
                biezaca = {"typ": "linia", "warstwa": "0", "punkty": [[0.0, 0.0], [0.0, 0.0]], "zamknieta": False}
            elif war == "POLYLINE":
                poli = {"typ": "polilinia", "warstwa": "0", "punkty": [], "zamknieta": False}
            elif war in ("TEXT", "MTEXT"):
                biezaca = {"typ": "tekst", "warstwa": "0", "tresc": "", "punkt": [0.0, 0.0]}
            elif war == "ENDSEC":
                w_encjach = False
            continue
        if wierzcholek is not None:
            if kod == 10:
                wierzcholek[0] = float(war)
            elif kod == 20:
                wierzcholek[1] = float(war)
            continue
        if poli is not None and biezaca is None:
            if kod == 8:
                poli["warstwa"] = war
            elif kod == 70:
                poli["zamknieta"] = (int(war) & 1) == 1
            continue
        if biezaca is None:
            continue
        try:
            if kod == 8:
                biezaca["warstwa"] = war
            elif biezaca["typ"] == "polilinia":
                if kod == 70:
                    biezaca["zamknieta"] = (int(war) & 1) == 1
                elif kod == 10:
                    biezaca["punkty"].append([float(war), 0.0])
                elif kod == 20 and biezaca["punkty"]:
                    biezaca["punkty"][-1][1] = float(war)
            elif biezaca["typ"] == "linia":
                if kod in (10, 20, 11, 21):
                    idx = 0 if kod in (10, 20) else 1
                    biezaca["punkty"][idx][0 if kod in (10, 11) else 1] = float(war)
            elif biezaca["typ"] == "tekst":
                if kod in (1, 3):
                    biezaca["tresc"] += re.sub(r"\\[A-Za-z][^;]*;|[{}]", "", war)
                elif kod == 10:
                    biezaca["punkt"][0] = float(war)
                elif kod == 20:
                    biezaca["punkt"][1] = float(war)
        except ValueError:
            continue
    zamknij()
    if poli is not None and len(poli["punkty"]) >= 2:
        encje.append(poli)

    # polilinia otwarta, której koniec pokrywa się z początkiem, też jest zamknięta
    for e in encje:
        p = e["punkty"]
        if e["typ"] == "polilinia" and len(p) > 3 and abs(p[0][0] - p[-1][0]) < 1e-3 and abs(p[0][1] - p[-1][1]) < 1e-3:
            e["zamknieta"] = True
    warstwy: dict[str, int] = {}
    for e in encje:
        warstwy[e["warstwa"]] = warstwy.get(e["warstwa"], 0) + 1
    return {"encje": encje, "warstwy": warstwy, "teksty": teksty}


def zgadnij_znaczenie(nazwa: str) -> str:
    u = nazwa.upper()
    if re.search(r"DZIA|GRAN|PARC|EWID", u):
        return "granica działki"
    if re.search(r"LINIA|LZAB|L_ZAB", u):
        return "linia zabudowy"
    if re.search(r"BUD", u):
        return "budynki istniejące"
    if re.search(r"DROG|JEZDN|ULIC|KD", u):
        return "drogi"
    if re.search(r"SIEC|WOD|KAN|GAZ|ENER|ELEK|TELE|CIEP|UZBR|SUiT|SUIT", u, re.I):
        return "sieci uzbrojenia"
    return "–"


def wybierz_dzialki(encje: list[dict], warstwy_granic: list[str]) -> list[dict]:
    """Zamknięte wieloboki na warstwach granic, od największego."""
    kand = [e for e in encje if e["warstwa"] in warstwy_granic and e["typ"] == "polilinia"
            and e["zamknieta"] and len(e["punkty"]) >= 3]
    for e in kand:
        e["punkty"] = oczysc(e["punkty"])
        e["powierzchnia"] = powierzchnia(e["punkty"])
    return sorted(kand, key=lambda e: -e["powierzchnia"])


# --- zapis -----------------------------------------------------------------
def _tekst_dxf(t: str) -> str:
    return "".join(ch if 32 <= ord(ch) < 127 else f"\\U+{ord(ch):04X}" for ch in str(t))


class ZapisDxf:
    """Prosty zapis DXF R12 z warstwami."""

    def __init__(self):
        self.warstwy: dict[str, int] = {}
        self.encje: list[str] = []

    def warstwa(self, nazwa: str, kolor: int = 7):
        self.warstwy.setdefault(nazwa, kolor)

    def polilinia(self, warstwa: str, pts: list, zamknieta: bool = True):
        self.warstwa(warstwa)
        s = [f"0\nPOLYLINE\n8\n{warstwa}\n66\n1\n70\n{1 if zamknieta else 0}\n10\n0\n20\n0\n30\n0"]
        for x, y in pts:
            s.append(f"0\nVERTEX\n8\n{warstwa}\n10\n{x:.3f}\n20\n{y:.3f}\n30\n0")
        s.append(f"0\nSEQEND\n8\n{warstwa}")
        self.encje.append("\n".join(s))

    def tekst(self, warstwa: str, punkt: list, wysokosc: float, tresc: str, obrot: float = 0):
        self.warstwa(warstwa)
        self.encje.append(f"0\nTEXT\n8\n{warstwa}\n10\n{punkt[0]:.3f}\n20\n{punkt[1]:.3f}\n30\n0\n40\n{wysokosc:.3f}\n1\n{_tekst_dxf(tresc)}\n50\n{obrot:.2f}")

    def jako_tekst(self) -> str:
        naglowek = "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n9\n$INSUNITS\n70\n6\n0\nENDSEC"
        tabela = (f"0\nSECTION\n2\nTABLES\n0\nTABLE\n2\nLAYER\n70\n{len(self.warstwy)}\n"
                  + "\n".join(f"0\nLAYER\n2\n{n}\n70\n0\n62\n{k}\n6\nCONTINUOUS" for n, k in self.warstwy.items())
                  + "\n0\nENDTAB\n0\nENDSEC")
        encje = "0\nSECTION\n2\nENTITIES\n" + "\n".join(self.encje) + "\n0\nENDSEC\n0\nEOF\n"
        return "\n".join([naglowek, tabela, encje])
