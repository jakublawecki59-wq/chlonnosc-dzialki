"""Tworzy fikcyjne dokumenty testowe: decyzję WZ i fragment uchwały MPZP (PDF).

Dokumenty są oznaczone jako PRZYKŁAD i nie dotyczą żadnej rzeczywistej działki.
Uruchom:  python narzedzia/generuj_dane_testowe.py
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, PageBreak  # noqa: E402

from chlonnosc.konfiguracja import KATALOG_FONTOW, KATALOG_GLOWNY  # noqa: E402

pdfmetrics.registerFont(TTFont("DejaVu", str(KATALOG_FONTOW / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-B", str(KATALOG_FONTOW / "DejaVuSans-Bold.ttf")))
ST = ParagraphStyle("t", fontName="DejaVu", fontSize=10.5, leading=14)
NAG = ParagraphStyle("n", fontName="DejaVu-B", fontSize=12, leading=16, spaceAfter=6)

WZ = [
    ("n", "PRZYKŁAD – DOKUMENT FIKCYJNY DO TESTÓW APLIKACJI"),
    ("t", "Wójt Gminy Przykładowo, dnia 12 marca 2026 r. Znak sprawy: RGP.6730.15.2026"),
    ("n", "DECYZJA nr 15/2026 o warunkach zabudowy"),
    ("t", "Na podstawie art. 59 ust. 1 ustawy z dnia 27 marca 2003 r. o planowaniu i zagospodarowaniu przestrzennym "
          "ustalam warunki zabudowy dla inwestycji polegającej na budowie budynku mieszkalnego jednorodzinnego wolnostojącego "
          "wraz z niezbędną infrastrukturą techniczną, na działce nr 610 w obrębie Testowo, gmina Przykładowo."),
    ("n", "1. Warunki i wymagania dotyczące nowej zabudowy"),
    ("t", "a) linia zabudowy: nieprzekraczalna linia zabudowy w odległości 6,0 m od granicy działki z drogą gminną "
          "(działka nr 611), zgodnie z załącznikiem graficznym;"),
    ("t", "b) wskaźnik wielkości powierzchni zabudowy w stosunku do powierzchni działki: maksymalnie 30 %;"),
    ("t", "c) szerokość elewacji frontowej: od 10,0 m do 16,0 m;"),
    ("t", "d) wysokość górnej krawędzi elewacji frontowej: do 4,5 m; wysokość budynku nie więcej niż 9,0 m "
          "liczona od poziomu terenu do kalenicy; do 2 kondygnacji nadziemnych, w tym poddasze użytkowe;"),
    ("t", "e) geometria dachu: dach dwuspadowy lub wielospadowy, kąt nachylenia połaci od 30° do 45°, "
          "układ głównej kalenicy równoległy do frontu działki;"),
    ("t", "f) powierzchnia biologicznie czynna: nie mniej niż 50 % powierzchni działki;"),
    ("t", "g) miejsca postojowe: 2 miejsca postojowe na 1 mieszkanie, w granicach działki."),
    ("n", "2. Warunki obsługi w zakresie infrastruktury technicznej i komunikacji"),
    ("t", "Obsługa komunikacyjna z drogi gminnej (działka nr 611) istniejącym zjazdem. "
          "Zaopatrzenie w wodę z gminnej sieci wodociągowej. Odprowadzanie ścieków bytowych do szczelnego zbiornika "
          "bezodpływowego do czasu budowy sieci kanalizacyjnej. Wody opadowe zagospodarować w granicach działki. "
          "Zaopatrzenie w energię elektryczną z sieci elektroenergetycznej na warunkach operatora. "
          "Ogrzewanie z indywidualnego źródła ciepła. Gospodarka odpadami zgodnie z regulaminem gminy."),
    ("n", "3. Pozostałe"),
    ("t", "Decyzja traci ważność, jeżeli inny wnioskodawca uzyska pozwolenie na budowę albo dla tego terenu "
          "uchwalony zostanie miejscowy plan zagospodarowania przestrzennego."),
]

MPZP = [
    ("n", "PRZYKŁAD – FRAGMENT FIKCYJNEJ UCHWAŁY DO TESTÓW APLIKACJI"),
    ("n", "UCHWAŁA NR XII/101/2025 RADY GMINY PRZYKŁADOWO w sprawie miejscowego planu zagospodarowania przestrzennego"),
    ("t", "§ 7. Dla terenów oznaczonych na rysunku planu symbolem 3MN ustala się przeznaczenie: zabudowa mieszkaniowa "
          "jednorodzinna. Ustala się następujące zasady kształtowania zabudowy i wskaźniki zagospodarowania terenu:"),
    ("t", "1) intensywność zabudowy od 0,1 do 0,6;"),
    ("t", "2) maksymalna powierzchnia zabudowy: 35% powierzchni działki budowlanej;"),
    ("t", "3) minimalny udział powierzchni biologicznie czynnej: 45% powierzchni działki budowlanej;"),
    ("t", "4) maksymalna wysokość zabudowy: 10 m, nie więcej niż 2 kondygnacje nadziemne;"),
    ("t", "5) dachy dwuspadowe o kącie nachylenia połaci od 25° do 45°;"),
    ("t", "6) nieprzekraczalna linia zabudowy w odległości 8 m od linii rozgraniczającej drogi 1KDD;"),
    ("t", "7) minimalna powierzchnia nowo wydzielanej działki budowlanej: 800 m2;"),
    ("t", "8) 2 miejsca postojowe na 1 mieszkanie."),
]


def zapisz(nazwa: str, tresc: list) -> Path:
    plik = KATALOG_GLOWNY / "data" / "test" / nazwa
    doc = SimpleDocTemplate(str(plik), pagesize=A4, title=nazwa)
    elementy = []
    for i, (styl, t) in enumerate(tresc):
        elementy.append(Paragraph(t, NAG if styl == "n" else ST))
        elementy.append(Spacer(1, 4))
        if nazwa.startswith("decyzja") and i == 8:
            elementy.append(PageBreak())  # dokument dwustronicowy – test numerów stron
    doc.build(elementy)
    return plik


if __name__ == "__main__":
    print(zapisz("decyzja_wz_przyklad.pdf", WZ))
    print(zapisz("mpzp_przyklad.pdf", MPZP))
