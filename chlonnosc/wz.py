"""Moduł WZ: kwalifikacja (czy decyzja o warunkach zabudowy jest możliwa)
i szkic wniosku w formacie DOCX.

Stan prawny opisano według opracowań OnGeo (do weryfikacji w ustawie o planowaniu
i zagospodarowaniu przestrzennym): od 1 września 2026 r. decyzję WZ co do zasady
wydaje się tylko w gminie z planem ogólnym, a nowa zabudowa wymaga położenia
w obszarze uzupełnienia zabudowy (art. 61 ust. 1 pkt 1a). Wyjątki m.in. dla
odbudowy, rozbudowy i nadbudowy (art. 61 ust. 1a). To nie jest porada prawna.
"""
from __future__ import annotations

import io
import time

PYTANIA = [
    ("mpzp", "Czy dla działki obowiązuje miejscowy plan zagospodarowania przestrzennego?"),
    ("plan_ogolny", "Czy w gminie obowiązuje plan ogólny?"),
    ("ouz", "Czy działka leży w obszarze uzupełnienia zabudowy (plan ogólny)?"),
    ("wyjatek", "Czy inwestycja to odbudowa, rozbudowa lub nadbudowa istniejącego budynku?"),
    ("droga", "Czy działka ma dostęp do drogi publicznej?"),
    ("media", "Czy istniejące lub projektowane uzbrojenie wystarcza dla inwestycji?"),
]

ZASTRZEZENIE_PRAWNE = ("Kwalifikacja ma charakter pomocniczy i opiera się na opracowaniach OnGeo dotyczących "
                       "zmian od 1 września 2026 r. Przed złożeniem wniosku sprawdź aktualny tekst ustawy "
                       "i ustalenia planu ogólnego gminy. To nie jest porada prawna.")


def kwalifikuj(odp: dict) -> dict:
    """odp: {klucz: True/False/None}. Zwraca wynik zgodny z diagramem w docs/UML.md (sekcja 3)."""
    g = lambda k: odp.get(k)  # noqa: E731
    if g("mpzp") is True:
        return {"wynik": "niepotrzebne", "tytul": "Decyzja WZ nie jest potrzebna",
                "opis": "Dla działki obowiązuje MPZP – analizę prowadzimy według ustaleń planu."}
    if g("mpzp") is None:
        return {"wynik": "brak_danych", "tytul": "Najpierw ustal, czy obowiązuje MPZP",
                "opis": "Sprawdź Krajową Integrację MPZP (zakładka Otoczenie) albo zapytaj w gminie."}
    if g("plan_ogolny") is False:
        return {"wynik": "ryzyko", "tytul": "WZ co do zasady niemożliwe",
                "opis": "Bez planu ogólnego gminy decyzji WZ co do zasady nie wydaje się (od 1.09.2026 r.). "
                        "Rozważ wniosek o sporządzenie MPZP lub zintegrowany plan inwestycyjny."}
    if g("plan_ogolny") is None:
        return {"wynik": "brak_danych", "tytul": "Sprawdź, czy gmina ma plan ogólny",
                "opis": "Informację znajdziesz w Geoportalu Krajowym (narzędzie „Plan ogólny”) lub w gminie."}
    if g("ouz") is not True:
        if g("wyjatek") is True:
            pass
        elif g("ouz") is None:
            return {"wynik": "brak_danych", "tytul": "Sprawdź obszar uzupełnienia zabudowy",
                    "opis": "W Geoportalu Krajowym włącz warstwę „Obszary uzupełnienia zabudowy”."}
        else:
            return {"wynik": "ryzyko", "tytul": "WZ dla nowej zabudowy mało prawdopodobne",
                    "opis": "Działka poza obszarem uzupełnienia zabudowy, a inwestycja nie mieści się w wyjątkach "
                            "(odbudowa, rozbudowa, nadbudowa)."}
    braki = [n for k, n in (("droga", "dostęp do drogi publicznej"), ("media", "uzbrojenie terenu")) if g(k) is not True]
    if braki:
        return {"wynik": "do_wyjasnienia", "tytul": "Warunki do wyjaśnienia przed wnioskiem",
                "opis": "Do potwierdzenia: " + ", ".join(braki) + ". Pozostałe warunki (dobre sąsiedztwo, przepisy "
                        "odrębne) ocenia organ."}
    return {"wynik": "mozliwe", "tytul": "Można przygotować wniosek o WZ",
            "opis": "Warunki wstępne spełnione. Organ oceni jeszcze m.in. dobre sąsiedztwo i zgodność z przepisami odrębnymi."}


ZALACZNIKI = [
    "Kopia mapy zasadniczej (lub katastralnej) w skali 1:500 lub 1:1000, obejmująca teren inwestycji i obszar, na który "
    "będzie ona oddziaływać (co najmniej trzykrotność szerokości frontu działki, nie mniej niż 50 m) – 2 egz., w tym 1 z zaznaczoną inwestycją.",
    "Opisowe i graficzne określenie sposobu zagospodarowania terenu (rysunek obszaru zabudowy z aplikacji jako pomoc).",
    "Oświadczenia / warunki dostawców mediów o możliwości przyłączenia (woda, energia, kanalizacja, gaz).",
    "Pełnomocnictwo wraz z dowodem zapłaty opłaty skarbowej – jeśli wniosek składa pełnomocnik.",
    "Dowód zapłaty opłaty skarbowej za wydanie decyzji – jeśli wymagana (sprawdź w urzędzie gminy).",
]


def wniosek_docx(projekt: dict, wynik: dict, kwal: dict) -> bytes:
    """Szkic wniosku o ustalenie warunków zabudowy. Pola nieznane zostają do uzupełnienia."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    dz = projekt.get("dzialka") or {}
    zam = projekt.get("zamierzenie") or {}
    wsk = projekt.get("wskazniki") or {}
    doc = Document()
    styl = doc.styles["Normal"]
    styl.font.name = "Calibri"
    styl.font.size = Pt(10.5)

    def uzup(v, jednostka=""):
        if v in (None, ""):
            return "………………… (uzupełnij)"
        return f"{v}{(' ' + jednostka) if jednostka else ''}"

    def liczba_txt(v, nd=1):
        return f"{v:.{nd}f}".replace(".", ",") if isinstance(v, (int, float)) else None

    p = doc.add_paragraph()
    r = p.add_run("SZKIC POMOCNICZY – nie jest urzędowym formularzem. Dane przenieś na wzór wniosku "
                  "z rozporządzenia MRiT z 20 lutego 2024 r. (Dz.U. 2024 poz. 351) albo złóż wniosek przez e-Budownictwo.")
    r.font.color.rgb = RGBColor(0xB3, 0x26, 0x1E)
    r.font.size = Pt(9)

    doc.add_paragraph(f"…………………, dnia {time.strftime('%d.%m.%Y')}").alignment = WD_ALIGN_PARAGRAPH.RIGHT
    h = doc.add_heading("WNIOSEK o ustalenie warunków zabudowy", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph("Organ: " + uzup(zam.get("organ") or (f"Wójt/Burmistrz gminy {dz.get('gmina')}" if dz.get("gmina") else "")))

    doc.add_heading("1. Wnioskodawca i pełnomocnik", level=2)
    doc.add_paragraph("Imię i nazwisko / nazwa: " + uzup(""))
    doc.add_paragraph("Adres, dane kontaktowe: " + uzup(""))
    doc.add_paragraph("Pełnomocnik (jeśli jest): " + uzup(""))

    doc.add_heading("2. Teren objęty wnioskiem", level=2)
    t = doc.add_table(rows=0, cols=2)
    t.style = "Light Grid Accent 1"
    for k, v in [("Województwo / powiat / gmina", " / ".join(x for x in (dz.get("wojewodztwo"), dz.get("powiat"), dz.get("gmina")) if x) or None),
                 ("Obręb ewidencyjny", dz.get("obreb")), ("Numer działki ewidencyjnej", dz.get("numer")),
                 ("Identyfikator działki", dz.get("teryt")),
                 ("Powierzchnia działki", liczba_txt(wynik.get("pow_dzialki"), 0) and liczba_txt(wynik.get("pow_dzialki"), 0) + " m²")]:
        c = t.add_row().cells
        c[0].text, c[1].text = k, uzup(v)

    doc.add_heading("3. Charakterystyka zamierzenia", level=2)
    rows = [
        ("Rodzaj zamierzenia / funkcja", zam.get("funkcja") or (wsk.get("przeznaczenie") or {}).get("wartosc")),
        ("Planowana powierzchnia zabudowy", zam.get("pow_zabudowy") and f"{zam['pow_zabudowy']} m²"),
        ("Maks. powierzchnia zabudowy wynikająca z analizy", liczba_txt(wynik.get("max_zabudowa"), 0) and liczba_txt(wynik.get("max_zabudowa"), 0) + " m²"),
        ("Liczba kondygnacji nadziemnych", zam.get("kondygnacje")),
        ("Szerokość elewacji frontowej", zam.get("szer_elewacji") and f"{zam['szer_elewacji']} m"),
        ("Wysokość górnej krawędzi elewacji frontowej", zam.get("wys_elewacji") and f"{zam['wys_elewacji']} m"),
        ("Wysokość budynku (do kalenicy)", zam.get("wysokosc") and f"{zam['wysokosc']} m"),
        ("Geometria dachu (rodzaj, kąt, układ kalenicy)", zam.get("dach")),
        ("Powierzchnia biologicznie czynna (planowana)", zam.get("pbc") and f"{zam['pbc']} m²"),
        ("Powierzchnia użytkowa / kubatura", zam.get("pum")),
        ("Powierzchnia sprzedaży (obiekty handlowe)", zam.get("pow_sprzedazy") or "nie dotyczy"),
    ]
    t = doc.add_table(rows=0, cols=2)
    t.style = "Light Grid Accent 1"
    for k, v in rows:
        c = t.add_row().cells
        c[0].text, c[1].text = k, uzup(v)

    doc.add_heading("4. Zapotrzebowanie na media i sposób ich zapewnienia", level=2)
    t = doc.add_table(rows=0, cols=2)
    t.style = "Light Grid Accent 1"
    for k, kl in [("Woda", "woda"), ("Energia elektryczna", "energia"), ("Gaz", "gaz"), ("Ogrzewanie", "ogrzewanie"),
                  ("Ścieki", "scieki"), ("Wody opadowe", "wody_opadowe"), ("Odpady", "odpady")]:
        c = t.add_row().cells
        c[0].text, c[1].text = k, uzup(zam.get(kl))

    doc.add_heading("5. Dostęp do drogi publicznej", level=2)
    doc.add_paragraph(uzup(zam.get("droga")))

    doc.add_heading("6. Załączniki (lista kontrolna)", level=2)
    for z in ZALACZNIKI:
        doc.add_paragraph("☐ " + z)

    doc.add_heading("Wynik kwalifikacji w aplikacji", level=2)
    doc.add_paragraph(f"{kwal.get('tytul', '')}. {kwal.get('opis', '')}")
    p = doc.add_paragraph(ZASTRZEZENIE_PRAWNE)
    p.runs[0].font.size = Pt(8.5)
    p.runs[0].font.color.rgb = RGBColor(0x6A, 0x73, 0x7B)

    bufor = io.BytesIO()
    doc.save(bufor)
    return bufor.getvalue()
