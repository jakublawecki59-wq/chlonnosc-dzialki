"""Moduł WZ: kwalifikacja (czy decyzja o warunkach zabudowy jest możliwa)
i szkic wniosku w formacie DOCX.

Podstawa prawna (sprawdzona 23.12.2026 w tekstach z ISAP / API Sejmu, nie w poradnikach):

* u.p.z.p. – ustawa z dnia 27 marca 2003 r. o planowaniu i zagospodarowaniu przestrzennym,
  tekst jednolity Dz.U. 2026 poz. 538:
    - art. 61 ust. 1 – warunki łączne wydania decyzji WZ: pkt 1 „dobre sąsiedztwo”,
      pkt 1a teren w obszarze uzupełnienia zabudowy, pkt 2 dostęp do drogi publicznej,
      pkt 3 wystarczające uzbrojenie, pkt 4 brak potrzeby zgody na zmianę przeznaczenia
      gruntów rolnych i leśnych, pkt 5 zgodność z przepisami odrębnymi,
    - art. 61 ust. 1a – warunku z pkt 1a (obszar uzupełnienia zabudowy) nie stosuje się do:
      zmiany zagospodarowania terenu innej niż budowa obiektu, odbudowy, rozbudowy
      i nadbudowy oraz terenów zamkniętych,
    - art. 61 ust. 5a – obszar analizowany: 3 × szerokość frontu, min. 50 m, maks. 200 m.
* ustawa z dnia 7 lipca 2023 r. o zmianie u.p.z.p. (Dz.U. 2023 poz. 1688), art. 59:
    - ust. 2 – sprawy wszczęte przed utratą mocy studium: bez wymogu obszaru uzupełnienia zabudowy,
    - ust. 3 – decyzja WZ na wniosek złożony od 1 września 2026 r. jest możliwa, jeżeli
      w gminie wszedł w życie plan ogólny (data zmieniona z „1 lipca 2026 r.” przez
      art. 5 pkt 9 ustawy z dnia 30 kwietnia 2026 r., Dz.U. 2026 poz. 781),
    - ust. 4 – wyjątek dla terenów zamkniętych.
* Wzór wniosku: rozporządzenie Ministra Rozwoju i Technologii z dnia 20 lutego 2024 r.
  (Dz.U. 2024 poz. 351) – szkic DOCX odwzorowuje kolejność sekcji formularza (1–11, A, B).

Program nie udziela porad prawnych – kwalifikacja jest pomocą do rozmowy z urzędem.
"""
from __future__ import annotations

import io
import time

PYTANIA = [
    ("mpzp", "Czy dla działki obowiązuje miejscowy plan zagospodarowania przestrzennego?"),
    ("wniosek_przed", "Czy wniosek o WZ złożono przed 1 września 2026 r. (sprawa już trwa)?"),
    ("plan_ogolny", "Czy w gminie wszedł w życie plan ogólny gminy?"),
    ("ouz", "Czy działka leży w obszarze uzupełnienia zabudowy wyznaczonym w planie ogólnym?"),
    ("wyjatek", "Czy inwestycja to odbudowa, rozbudowa lub nadbudowa albo zmiana zagospodarowania terenu bez budowy nowego obiektu?"),
    ("sasiedztwo", "Czy co najmniej jedna działka sąsiednia, dostępna z tej samej drogi publicznej, jest zabudowana („dobre sąsiedztwo”)?"),
    ("droga", "Czy działka ma dostęp do drogi publicznej (bezpośrednio lub przez służebność)?"),
    ("media", "Czy istniejące lub projektowane uzbrojenie terenu wystarcza dla inwestycji?"),
    ("grunty", "Czy teren NIE wymaga zgody na zmianę przeznaczenia gruntów rolnych lub leśnych?"),
]

PODSTAWA = {
    "plan_ogolny": "art. 59 ust. 3 ustawy z 7.07.2023 r. (Dz.U. 2023 poz. 1688) w brzmieniu Dz.U. 2026 poz. 781",
    "ouz": "art. 61 ust. 1 pkt 1a u.p.z.p. (t.j. Dz.U. 2026 poz. 538)",
    "wyjatek": "art. 61 ust. 1a u.p.z.p.",
    "wniosek_przed": "art. 59 ust. 2 ustawy z 7.07.2023 r.",
    "sasiedztwo": "art. 61 ust. 1 pkt 1 u.p.z.p.",
    "droga": "art. 61 ust. 1 pkt 2 u.p.z.p.",
    "media": "art. 61 ust. 1 pkt 3 i ust. 5 u.p.z.p.",
    "grunty": "art. 61 ust. 1 pkt 4 u.p.z.p.",
}

ZASTRZEZENIE_PRAWNE = ("Kwalifikacja ma charakter pomocniczy. Oparto ją na art. 61 u.p.z.p. (t.j. Dz.U. 2026 poz. 538) "
                       "i art. 59 ustawy z 7 lipca 2023 r. (Dz.U. 2023 poz. 1688, zm. Dz.U. 2026 poz. 781): od 1 września "
                       "2026 r. decyzję WZ wydaje się tylko w gminie z planem ogólnym, a nowa zabudowa wymaga położenia "
                       "w obszarze uzupełnienia zabudowy. Przed złożeniem wniosku sprawdź aktualny tekst ustawy i ustalenia "
                       "planu ogólnego gminy. To nie jest porada prawna.")


def kwalifikuj(odp: dict) -> dict:
    """odp: {klucz: True/False/None}. Zwraca wynik zgodny z diagramem w docs/UML.md (sekcja 3)."""
    odp = odp if isinstance(odp, dict) else {}
    g = lambda k: odp.get(k) if odp.get(k) in (True, False) else None  # noqa: E731

    def wynik(kod, tytul, opis, podstawy=()):
        return {"wynik": kod, "tytul": tytul, "opis": opis, "podstawa": [PODSTAWA[p] for p in podstawy if p in PODSTAWA]}

    if g("mpzp") is True:
        return wynik("niepotrzebne", "Decyzja WZ nie jest potrzebna",
                     "Dla działki obowiązuje MPZP – analizę prowadzimy według ustaleń planu (wypis i wyrys z gminy).")
    if g("mpzp") is None:
        return wynik("brak_danych", "Najpierw ustal, czy obowiązuje MPZP",
                     "Sprawdź Krajową Integrację MPZP (krok „Otoczenie”) albo zapytaj w gminie o wypis z planu.")
    uwagi = []
    if g("wniosek_przed") is True and g("plan_ogolny") is not True:
        # wniosek sprzed 1.09.2026 w gminie bez planu ogólnego – studium jeszcze obowiązuje
        uwagi.append("Wniosek złożony przed 1.09.2026 r. – wymóg planu ogólnego nie dotyczy (art. 59 ust. 3 obejmuje wnioski "
                     "od tej daty), a w sprawie wszczętej przed utratą mocy studium nie stosuje się wymogu obszaru "
                     "uzupełnienia zabudowy (art. 59 ust. 2).")
    else:
        if g("wniosek_przed") is True:
            uwagi.append("Gmina ma już plan ogólny, więc studium straciło moc – wymóg obszaru uzupełnienia zabudowy "
                         "stosuje się, chyba że sprawę wszczęto, zanim plan ogólny wszedł w życie (art. 59 ust. 2).")
        if g("plan_ogolny") is False:
            return wynik("ryzyko", "WZ nie zostanie wydana",
                         "Od 1 września 2026 r. decyzję WZ wydaje się tylko w gminie, w której wszedł w życie plan ogólny. "
                         "Rozważ wniosek o sporządzenie MPZP albo zintegrowany plan inwestycyjny.", ["plan_ogolny"])
        if g("plan_ogolny") is None:
            return wynik("brak_danych", "Sprawdź, czy gmina ma plan ogólny",
                         "Informację znajdziesz w Rejestrze Urbanistycznym, Geoportalu Krajowym albo w gminie.", ["plan_ogolny"])
        if g("wyjatek") is True:
            uwagi.append("Odbudowa, rozbudowa, nadbudowa i zmiana zagospodarowania bez budowy obiektu nie wymagają "
                         "obszaru uzupełnienia zabudowy (art. 61 ust. 1a).")
        elif g("ouz") is False:
            return wynik("ryzyko", "WZ dla nowej zabudowy niemożliwa",
                         "Działka leży poza obszarem uzupełnienia zabudowy, a inwestycja nie jest odbudową, rozbudową ani "
                         "nadbudową. Nowy budynek wymaga MPZP albo zintegrowanego planu inwestycyjnego.", ["ouz", "wyjatek"])
        elif g("ouz") is None:
            return wynik("brak_danych", "Sprawdź obszar uzupełnienia zabudowy",
                         "Obszary uzupełnienia zabudowy wyznacza plan ogólny gminy – sprawdź jego rysunek w Rejestrze "
                         "Urbanistycznym lub w gminie.", ["ouz"])
    braki = [(n, k) for k, n in (("sasiedztwo", "zabudowana działka sąsiednia (dobre sąsiedztwo)"),
                                 ("droga", "dostęp do drogi publicznej"), ("media", "wystarczające uzbrojenie terenu"),
                                 ("grunty", "brak potrzeby zgody na zmianę przeznaczenia gruntów rolnych/leśnych"))
             if g(k) is not True]
    nie = [k for _, k in braki if g(k) is False]
    if nie:
        return wynik("ryzyko", "Nie jest spełniony warunek konieczny",
                     "Niespełnione: " + ", ".join(n for n, k in braki if k in nie) + ". Warunki z art. 61 ust. 1 muszą "
                     "być spełnione łącznie." + (" " + " ".join(uwagi) if uwagi else ""), nie)
    if braki:
        return wynik("do_wyjasnienia", "Warunki do wyjaśnienia przed wnioskiem",
                     "Do potwierdzenia: " + ", ".join(n for n, _ in braki) + ". Zgodność z przepisami odrębnymi ocenia organ."
                     + (" " + " ".join(uwagi) if uwagi else ""), [k for _, k in braki])
    return wynik("mozliwe", "Można przygotować wniosek o WZ",
                 "Warunki wstępne spełnione. Organ przeprowadzi analizę urbanistyczną w obszarze analizowanym "
                 "(3 × szerokość frontu, min. 50 m, maks. 200 m) i oceni zgodność z przepisami odrębnymi."
                 + (" " + " ".join(uwagi) if uwagi else ""),
                 ["sasiedztwo", "droga", "media", "grunty"])


# Załączniki wg pkt 10 formularza (Dz.U. 2024 poz. 351)
ZALACZNIKI = [
    "Mapa zasadnicza lub, w przypadku jej braku, mapa ewidencyjna (elektroniczna w państwowym układzie odniesień albo papierowa).",
    "Określenie planowanego sposobu zagospodarowania terenu wraz z oznaczeniem frontu terenu oraz charakterystyki zabudowy "
    "(przeznaczenie, gabaryty, powierzchnia terenu podlegającego przekształceniu) – w formie graficznej "
    "(pomocniczo: rysunek DXF / karta działki z aplikacji).",
    "Określenie granic terenu na kopii mapy wraz z wymiarami – jeśli teren inwestycji jest częścią działki.",
    "Dokumenty potwierdzające dostęp do infrastruktury technicznej (energia, woda, ścieki) – jeśli istniejące uzbrojenie nie wystarcza.",
    "Kopia decyzji o środowiskowych uwarunkowaniach – jeśli jest wymagana.",
    "Pełnomocnictwo wraz z dowodem zapłaty opłaty skarbowej – jeśli wnioskodawca działa przez pełnomocnika.",
    "Potwierdzenie uiszczenia opłaty skarbowej – jeśli wynika z ustawy o opłacie skarbowej.",
    "Inne, np. dokumenty potwierdzające dostęp do drogi publicznej (służebność), licencja mapy.",
]


def wniosek_docx(projekt: dict, wynik: dict, kwal: dict) -> bytes:
    """Szkic wniosku o ustalenie warunków zabudowy. Bez danych osobowych – pola wnioskodawcy zostają puste."""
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
    CZERWONY = RGBColor(0xB3, 0x26, 0x1E)
    SZARY = RGBColor(0x6A, 0x73, 0x7B)

    # nagłówek na każdej stronie – nikt nie pomyli szkicu z urzędowym formularzem
    nag = doc.sections[0].header.paragraphs[0]
    r = nag.add_run("SZKIC POMOCNICZY – nie jest urzędowym formularzem (Dz.U. 2024 poz. 351)")
    r.bold = True
    r.font.color.rgb = CZERWONY
    r.font.size = Pt(9)
    nag.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def uzup(v, jednostka=""):
        if v in (None, "", False):
            return "………………… (uzupełnij)"
        return f"{v}{(' ' + jednostka) if jednostka else ''}"

    def liczba_txt(v, nd=0, jedn="m²"):
        return (f"{v:,.{nd}f}".replace(",", " ").replace(".", ",") + f" {jedn}") if isinstance(v, (int, float)) else None

    def tabela(wiersze):
        t = doc.add_table(rows=0, cols=2)
        t.style = "Table Grid"
        for k, v in wiersze:
            c = t.add_row().cells
            c[0].text, c[1].text = k, uzup(v)
            for run in c[0].paragraphs[0].runs:
                run.font.size = Pt(9.5)
        return t

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("SZKIC POMOCNICZY")
    r.bold = True
    r.font.size = Pt(20)
    r.font.color.rgb = CZERWONY
    p = doc.add_paragraph()
    r = p.add_run("Dokument przygotowany programem „Chłonność działki” jako pomoc przy wypełnianiu urzędowego formularza "
                  "wniosku o ustalenie warunków zabudowy (rozporządzenie MRiT z 20 lutego 2024 r., Dz.U. 2024 poz. 351). "
                  "Przenieś dane na formularz urzędu albo złóż wniosek przez portal e-Budownictwo. Dane osobowe wpisz "
                  "dopiero w formularzu – program ich nie zbiera ani nie zapisuje.")
    r.font.size = Pt(9)
    r.font.color.rgb = SZARY

    h = doc.add_heading("Wniosek o ustalenie warunków zabudowy – szkic", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_heading("1. Organ", level=2)
    doc.add_paragraph(uzup(zam.get("organ") or (f"Wójt / Burmistrz / Prezydent – gmina {dz.get('gmina')}" if dz.get("gmina") else "")))
    doc.add_heading("2. Rodzaj wniosku", level=2)
    doc.add_paragraph("☒ ustalenie warunków zabudowy    ☐ ustalenie lokalizacji inwestycji celu publicznego")
    doc.add_heading("3–5. Dane wnioskodawcy, adres do korespondencji, pełnomocnik", level=2)
    doc.add_paragraph("Wpisz w formularzu urzędowym (program celowo nie przechowuje danych osobowych).")

    doc.add_heading("6. Teren objęty wnioskiem", level=2)
    tabela([("Identyfikator działki / działek ewidencyjnych", dz.get("teryt")),
            ("Województwo / powiat / gmina", " / ".join(x for x in (dz.get("wojewodztwo"), dz.get("powiat"), dz.get("gmina")) if x)),
            ("Obręb ewidencyjny", dz.get("obreb")), ("Numer działki ewidencyjnej", dz.get("numer")),
            ("Powierzchnia działki (z granicy w aplikacji)", liczba_txt(wynik.get("pow_dzialki")))])

    doc.add_heading("7. Charakterystyka inwestycji", level=2)
    tabela([("7.1. Nazwa inwestycji", zam.get("funkcja") or (wsk.get("przeznaczenie") or {}).get("wartosc")),
            ("7.2. Sposób wyznaczenia terenu", "Teren inwestycji obejmuje całą działkę ewidencyjną (do potwierdzenia)"),
            ("7.4. Obecny sposób zagospodarowania", zam.get("obecne")),
            ("7.5. Projektowany sposób zagospodarowania", zam.get("projektowane") or zam.get("funkcja")),
            ("7.6.1. Powierzchnia zabudowy – projektowana [m²]", zam.get("pow_zabudowy")),
            ("        maks. wynikająca z analizy w aplikacji", liczba_txt(wynik.get("max_zabudowa"))),
            ("7.6.2. Powierzchnia biologicznie czynna – projektowana [m²]", zam.get("pbc")),
            ("        min. wynikająca z analizy w aplikacji", liczba_txt(wynik.get("min_pbc"))),
            ("7.6.3. Powierzchnia podlegająca przekształceniu [m²]", zam.get("przeksztalcenie"))])

    doc.add_heading("8. Obsługa komunikacyjna", level=2)
    doc.add_paragraph(uzup(zam.get("droga")))

    doc.add_heading("A. Załącznik – dane dotyczące infrastruktury technicznej", level=2)
    tabela([("A.1.1. Dostęp do wody", zam.get("woda")), ("A.1.2. Odprowadzanie ścieków", zam.get("scieki")),
            ("A.1.4. Odprowadzanie wód opadowych i roztopowych", zam.get("wody_opadowe")),
            ("A.1.5. Dostęp do energii elektrycznej", zam.get("energia")), ("A.1.6. Dostęp do gazu", zam.get("gaz")),
            ("A.1.7. Źródło ciepła", zam.get("ogrzewanie")), ("A.1.8. Gospodarka odpadami", zam.get("odpady")),
            ("A.1.9. Zaopatrzenie w środki łączności", zam.get("lacznosc"))])

    doc.add_heading("B. Załącznik – dane dotyczące budynku", level=2)
    tabela([("B.2. Funkcja budynku (PKOB)", zam.get("funkcja")),
            ("B.2.1. Liczba lokali mieszkalnych", zam.get("lokale")),
            ("B.3. Rodzaj prac", zam.get("rodzaj_prac") or "budowa"),
            ("B.4.1. Szerokość elewacji frontowej [m]", zam.get("szer_elewacji")),
            ("B.4.2. Suma powierzchni kondygnacji nadziemnych [m²]", zam.get("pow_nadziemna")),
            ("        maks. wynikająca z analizy w aplikacji", liczba_txt(wynik.get("max_calkowita"))),
            ("B.4.3. Liczba kondygnacji nadziemnych", zam.get("kondygnacje")),
            ("B.4.6. Wysokość [m]", zam.get("wysokosc")),
            ("Wysokość górnej krawędzi elewacji frontowej [m]", zam.get("wys_elewacji")),
            ("B.4.7. / B.5. Dach: rodzaj, kąt nachylenia, układ kalenicy", zam.get("dach")),
            ("B.6. Odległość ściany z oknami lub drzwiami od granicy [m]", zam.get("odl_okna")),
            ("B.7. Odległość ściany bez okien i drzwi od granicy [m]", zam.get("odl_bez_okien"))])

    doc.add_heading("10. Załączniki (lista kontrolna)", level=2)
    for z in ZALACZNIKI:
        doc.add_paragraph("☐ " + z)
    doc.add_heading("9. i 11. Oświadczenie o korespondencji elektronicznej, podpis i data", level=2)
    doc.add_paragraph("Wypełnij w formularzu urzędowym.")

    doc.add_heading("Wynik kwalifikacji w aplikacji (informacyjnie)", level=2)
    doc.add_paragraph(f"{kwal.get('tytul', '')}. {kwal.get('opis', '')}")
    if kwal.get("podstawa"):
        doc.add_paragraph("Podstawa: " + "; ".join(kwal["podstawa"]))
    p = doc.add_paragraph(ZASTRZEZENIE_PRAWNE + f" Wygenerowano {time.strftime('%d.%m.%Y')}.")
    p.runs[0].font.size = Pt(8.5)
    p.runs[0].font.color.rgb = SZARY

    bufor = io.BytesIO()
    doc.save(bufor)
    return bufor.getvalue()
