"""Tworzy fikcyjne dane testowe w data/test/:

  decyzja_wz_przyklad.pdf      – decyzja WZ (2 strony), wartości zgodne z projektem „Przykład”
  decyzja_wz_realistyczna.pdf  – decyzja WZ ze sformułowaniami jak w prawdziwych decyzjach
  mpzp_przyklad.pdf            – fragment uchwały MPZP
  skan_bez_tekstu.pdf          – „skan” (sam obraz, bez warstwy tekstowej) – test komunikatu o OCR
  przyklad_dzialka.dxf         – działka w układzie lokalnym (polilinie) – 916,00 m²
  dzialka_z_linii_1992.dxf     – ta sama działka narysowana osobnymi liniami (LINE) w PUWG 1992
  dzialka_2000_osie_xy.dxf     – działka w PUWG 2000 strefa 6 zapisana geodezyjnie (X = północ)

Wszystkie dokumenty są oznaczone jako PRZYKŁAD i nie dotyczą żadnej rzeczywistej działki.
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
from chlonnosc.dxf_io import ZapisDxf  # noqa: E402
from chlonnosc.uklady import przelicz, wgs84_na_plaski  # noqa: E402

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


WZ_REALISTYCZNA = [
    ("n", "PRZYKŁAD – DOKUMENT FIKCYJNY DO TESTÓW APLIKACJI"),
    ("t", "Burmistrz Miasta i Gminy Przykładowo, dnia 3 lutego 2026 r. Znak: GN.6730.123.2026"),
    ("n", "DECYZJA Nr 123/2026 o warunkach zabudowy"),
    ("t", "ustalam warunki zabudowy dla inwestycji polegającej na budowie budynku mieszkalnego jednorodzinnego "
          "wolnostojącego wraz z infrastrukturą techniczną na działce nr 53/2 obręb Testowo."),
    ("t", "1) linia nowej zabudowy – nieprzekraczalna, w odległości 8,0 m od frontowej granicy działki;"),
    ("t", "2) wskaźnik wielkości powierzchni nowej zabudowy w stosunku do powierzchni działki – maks. 25%;"),
    ("t", "3) szerokość elewacji frontowej – od 12,0 m do 18,0 m;"),
    ("t", "4) wysokość górnej krawędzi elewacji frontowej, jej gzymsu lub attyki – do 4,0 m;"),
    ("t", "5) wysokość budynku – do 9,5 m; maksymalna liczba kondygnacji nadziemnych: 2; dopuszcza się 1 kondygnację podziemną;"),
    ("t", "6) geometria dachu – dach dwuspadowy o kącie nachylenia połaci 35–45°, układ głównej kalenicy równoległy do frontu;"),
    ("t", "7) intensywność zabudowy – min. 0,05, maks. 0,6; powierzchnia biologicznie czynna – min. 40% powierzchni działki;"),
    ("t", "8) minimum 2 miejsca postojowe dla każdego lokalu mieszkalnego."),
    ("t", "Obsługa komunikacyjna z drogi gminnej istniejącym zjazdem. Zaopatrzenie w wodę z sieci wodociągowej."),
]

# kształt działki testowej DXF [m] (jak w przyklad_dzialka.dxf)
KSZTALT = [(0, 0), (32, 0), (32, 28), (4, 30), (0, 22)]


def zapisz_dxf_z_linii() -> Path:
    """Działka narysowana osobnymi odcinkami LINE w PUWG 1992 (okolice Stęszewa, położenie fikcyjne)."""
    e0, n0 = wgs84_na_plaski(52.2860, 16.7030, 2180)
    pts = [(e0 + x, n0 + y) for x, y in KSZTALT]
    linie = []
    for i in range(len(pts)):
        (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % len(pts)]
        linie.append(f"0\nLINE\n8\nGRANICA_DZIALKI\n10\n{xa:.3f}\n20\n{ya:.3f}\n30\n0\n11\n{xb:.3f}\n21\n{yb:.3f}\n31\n0")
    linie.append(f"0\nLINE\n8\nDROGA_KRAWEDZ\n10\n{pts[0][0]:.3f}\n20\n{pts[0][1] - 3:.3f}\n30\n0\n11\n{pts[1][0]:.3f}\n21\n{pts[1][1] - 3:.3f}\n31\n0")
    tekst = "0\nSECTION\n2\nENTITIES\n" + "\n".join(linie) + "\n0\nENDSEC\n0\nEOF\n"
    plik = KATALOG_GLOWNY / "data" / "test" / "dzialka_z_linii_1992.dxf"
    plik.write_text(tekst, encoding="utf-8")
    return plik


def zapisz_dxf_2000_osie_xy() -> Path:
    """Działka w PUWG 2000 strefa 6 zapisana jak u geodety: X = północ, Y = wschód (osie zamienione)."""
    e0, n0 = wgs84_na_plaski(52.2860, 16.7030, 2180)
    pts_2000 = przelicz([[e0 + x, n0 + y] for x, y in KSZTALT], 2180, 2177)
    z = ZapisDxf()
    z.warstwa("EWID_DZIALKI", 7)
    z.polilinia("EWID_DZIALKI", [[n, e] for e, n in pts_2000])  # zamiana osi
    plik = KATALOG_GLOWNY / "data" / "test" / "dzialka_2000_osie_xy.dxf"
    plik.write_text(z.jako_tekst(), encoding="utf-8")
    return plik


def zapisz_skan() -> Path:
    """PDF z samym obrazem strony (jak skan bez OCR)."""
    from PIL import Image, ImageDraw
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas
    obraz = Image.new("RGB", (1240, 1754), "white")
    rys = ImageDraw.Draw(obraz)
    for i, linia in enumerate(["PRZYKLAD - SKAN BEZ WARSTWY TEKSTOWEJ", "DECYZJA o warunkach zabudowy",
                               "maksymalna powierzchnia zabudowy 30 %"]):
        rys.text((120, 160 + i * 60), linia, fill="black")
    plik = KATALOG_GLOWNY / "data" / "test" / "skan_bez_tekstu.pdf"
    c = canvas.Canvas(str(plik), pagesize=A4)
    c.drawImage(ImageReader(obraz), 0, 0, width=A4[0], height=A4[1])
    c.save()
    return plik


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
    print(zapisz("decyzja_wz_realistyczna.pdf", WZ_REALISTYCZNA))
    print(zapisz("mpzp_przyklad.pdf", MPZP))
    print(zapisz_skan())
    print(zapisz_dxf_z_linii())
    print(zapisz_dxf_2000_osie_xy())
    print("Plik przyklad_dzialka.dxf jest stały (zapisany ręcznie) – nie jest nadpisywany.")
