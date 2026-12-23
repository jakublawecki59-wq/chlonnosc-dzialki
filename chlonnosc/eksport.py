"""Eksport wyników: karta działki (PDF), zestawienie (XLSX), rysunek (DXF), projekt (JSON)."""
from __future__ import annotations

import io
import json
import time

from . import __version__
from . import konfiguracja as K
from .checklista import podsumowanie
from .dxf_io import ZapisDxf
from .obliczenia import WSKAZNIKI, parametr_ograniczajacy
from .uklady import UKLADY, plaski_na_wgs84


def _f(v, nd=2, jedn=""):
    if v is None:
        return "–"
    if isinstance(v, (int, float)):
        s = f"{v:,.{nd}f}".replace(",", " ").replace(".", ",")
        return s + (f" {jedn}" if jedn else "")
    return str(v)


def wiersze_wynikow(w: dict) -> list[tuple[str, str]]:
    return [
        ("Powierzchnia działki", _f(w.get("pow_dzialki"), 2, "m²")),
        ("Obwód działki", _f(w.get("obwod"), 2, "m")),
        ("Długość frontu działki", _f(w.get("dl_frontu"), 2, "m")),
        ("Obszar dopuszczalnej zabudowy (po odsunięciach)", _f(w.get("pow_obszaru_zabudowy"), 2, "m²")),
        ("Maks. powierzchnia zabudowy", _f(w.get("max_zabudowa"), 2, "m²")),
        ("Liczba kondygnacji przyjęta do obliczeń" + (f" ({w['kondygnacje_zrodlo']})" if w.get("kondygnacje_zrodlo") else ""),
         _f(w.get("kondygnacje_przyjete"), 0)),
        ("Maks. powierzchnia całkowita", _f(w.get("max_calkowita"), 2, "m²")),
        ("Min. powierzchnia całkowita", _f(w.get("min_calkowita"), 2, "m²")),
        ("Min. powierzchnia biologicznie czynna", _f(w.get("min_pbc"), 2, "m²")),
        ("Pozostaje na dojazdy i utwardzenia", _f(w.get("bilans_utwardzenia"), 2, "m²")),
        (f"Szacunkowa PUM (wsp. {_f(w.get('wsp_pum'), 2)})", _f(w.get("pum"), 2, "m²")),
        (f"Szacunkowa liczba mieszkań (śr. {_f(w.get('sr_mieszkanie'), 0)} m²)", _f(w.get("mieszkania"), 0)),
        ("Wymagane miejsca postojowe", _f(w.get("miejsca_postojowe"), 0)),
    ]


# --- PDF ----------------------------------------------------------------------
def _czcionki():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("DejaVu", str(K.KATALOG_FONTOW / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-B", str(K.KATALOG_FONTOW / "DejaVuSans-Bold.ttf")))


def _rysunek(w: dict, szer: float, wys: float):
    """Rysunek działki, obszaru zabudowy i numerów krawędzi (reportlab.graphics)."""
    from reportlab.graphics.shapes import Drawing, Polygon, String, Line
    from reportlab.lib import colors

    d = Drawing(szer, wys)
    pts = w.get("punkty") or []
    if len(pts) < 3:
        return d
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    m = 14
    sk = min((szer - 2 * m) / max(x1 - x0, 1e-6), (wys - 2 * m) / max(y1 - y0, 1e-6))
    ox = (szer - (x1 - x0) * sk) / 2
    oy = (wys - (y1 - y0) * sk) / 2
    T = lambda p: (ox + (p[0] - x0) * sk, oy + (p[1] - y0) * sk)  # noqa: E731
    flat = [c for p in pts for c in T(p)]
    d.add(Polygon(flat, fillColor=colors.Color(0.12, 0.23, 0.30, 0.06), strokeColor=colors.HexColor("#1d2327"), strokeWidth=1.4))
    for poly in w.get("obszar_zabudowy") or []:
        if len(poly) >= 3:
            d.add(Polygon([c for p in poly for c in T(p)], fillColor=colors.Color(0.78, 0.39, 0.16, 0.25),
                          strokeColor=colors.HexColor("#c8642a"), strokeWidth=1, strokeDashArray=[3, 2]))
    fr = w.get("krawedz_frontu", 0)
    n = len(pts)
    for i in range(n):
        a, b = T(pts[i]), T(pts[(i + 1) % n])
        if i == fr:
            d.add(Line(a[0], a[1], b[0], b[1], strokeColor=colors.HexColor("#2f6fb0"), strokeWidth=3))
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        d.add(String(mx, my + 3, str(i + 1), fontName="DejaVu", fontSize=7, fillColor=colors.HexColor("#6a737b"), textAnchor="middle"))
    # podziałka (dobrana tak, by miała 15–35% szerokości rysunku)
    dl_m = next((v for v in (1, 2, 5, 10, 20, 50, 100, 200, 500) if v * sk >= szer * 0.15), 500)
    d.add(Line(m, 6, m + dl_m * sk, 6, strokeColor=colors.black, strokeWidth=1.2))
    for xk in (m, m + dl_m * sk):
        d.add(Line(xk, 4, xk, 8, strokeColor=colors.black, strokeWidth=1))
    d.add(String(m + dl_m * sk + 4, 3.5, f"{dl_m} m", fontName="DejaVu", fontSize=7))
    # strzałka północy (osie układu: N do góry)
    from reportlab.graphics.shapes import Polygon as Wielokat
    xn, yn = szer - 10, wys - 22
    d.add(Wielokat([xn, yn + 14, xn + 4.5, yn, xn, yn + 4, xn - 4.5, yn], fillColor=colors.HexColor("#1d2327"), strokeWidth=0))
    d.add(String(xn, yn - 9, "N", fontName="DejaVu-B", fontSize=8, textAnchor="middle"))
    return d


def karta_pdf(projekt: dict, w: dict, punkty: list[dict], kwal: dict | None) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    _czcionki()
    st = ParagraphStyle("t", fontName="DejaVu", fontSize=9, leading=12)
    mal = ParagraphStyle("m", fontName="DejaVu", fontSize=7.5, leading=9.5, textColor=colors.HexColor("#6a737b"))
    h1 = ParagraphStyle("h1", fontName="DejaVu-B", fontSize=16, leading=20, textColor=colors.HexColor("#1f3a4d"))
    h2 = ParagraphStyle("h2", fontName="DejaVu-B", fontSize=11, leading=14, spaceBefore=8, spaceAfter=4, textColor=colors.HexColor("#1f3a4d"))
    akc = colors.HexColor("#1f3a4d")

    def tabela(dane, szer, naglowek=True):
        t = Table([[Paragraph(str(c), st) for c in r] for r in dane], colWidths=szer, repeatRows=1 if naglowek else 0)
        styl = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9ddd8")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
        if naglowek:
            styl += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef1ee"))]
        t.setStyle(TableStyle(styl))
        return t

    dz = projekt.get("dzialka") or {}
    bufor = io.BytesIO()
    doc = SimpleDocTemplate(bufor, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Karta działki {dz.get('numer') or ''}", author="Chłonność działki")
    E = []
    opis = ", ".join(x for x in [f"dz. nr {dz.get('numer')}" if dz.get("numer") else "", f"obręb {dz.get('obreb')}" if dz.get("obreb") else "",
                                 f"gm. {dz.get('gmina')}" if dz.get("gmina") else ""] if x) or (projekt.get("nazwa") or "działka")
    E.append(Paragraph("Karta działki – analiza chłonności", h1))
    E.append(Paragraph(f"{opis}<br/>Identyfikator: {dz.get('teryt') or '–'} · źródło granicy: {dz.get('zrodlo') or '–'} · "
                       f"data analizy: {time.strftime('%d.%m.%Y')}", st))
    E.append(Spacer(1, 6))

    rys = _rysunek(w, 82 * mm, 82 * mm)
    lewa = [[Paragraph("<b>Wyniki</b>", st), ""]] + [[Paragraph(a, st), Paragraph(f"<b>{b}</b>", st)] for a, b in wiersze_wynikow(w)]
    tw = Table(lewa, colWidths=[58 * mm, 36 * mm])
    tw.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#d9ddd8")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    uklad = Table([[rys, tw]], colWidths=[86 * mm, 96 * mm])
    uklad.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    E.append(uklad)
    E.append(Paragraph("Obrys działki (czarny), obszar dopuszczalnej zabudowy (pomarańczowy), front działki (niebieski), "
                       "numery krawędzi szare. Odsunięcia: " + ", ".join(f"{i + 1}: {_f(o, 1)} m" for i, o in enumerate(w.get("odsuniecia") or [])), mal))
    E.append(Paragraph(f"<b>{parametr_ograniczajacy(w)}</b>", st))
    for o in w.get("ostrzezenia") or []:
        E.append(Paragraph("⚠ " + o, st))
    for u in w.get("uwagi") or []:
        E.append(Paragraph("ℹ " + u, st))

    E.append(Paragraph("Wskaźniki z dokumentu planistycznego", h2))
    wiersze = [["Parametr", "Wartość", "Źródło"]]
    for k, (etyk, jedn, czy_liczba) in WSKAZNIKI.items():
        v = (projekt.get("wskazniki") or {}).get(k) or {}
        jedn = jedn if czy_liczba else ""
        if v.get("brak"):
            wiersze.append([etyk, "plan nie określa", v.get("zrodlo") or ""])
        elif v.get("wartosc") not in (None, ""):
            war = str(v["wartosc"]).replace(".", ",") if czy_liczba else str(v["wartosc"])  # polski zapis liczb
            if v.get("status") == "zaproponowany":
                war += " (niezatwierdzona – nie liczona)"
            wiersze.append([etyk, f"{war} {jedn}".strip(), v.get("zrodlo") or "– brak źródła –"])
    if len(wiersze) == 1:
        wiersze.append(["–", "nie wpisano wskaźników", ""])
    E.append(tabela(wiersze, [70 * mm, 38 * mm, 74 * mm]))

    E.append(Paragraph("Checklista końcowa", h2))
    pods = podsumowanie(punkty)
    E.append(Paragraph(pods["ocena"], st))
    kol = {"OK": "#2e7d4f", "ryzyko": "#b3261e", "do sprawdzenia": "#b7791f", "nie dotyczy": "#6a737b"}
    wiersze = [["Punkt kontroli", "Status", "Uwagi / gdzie sprawdzić"]]
    for p in punkty:
        wiersze.append([p["nazwa"], f"<font color='{kol.get(p['status'], '#000')}'><b>{p['status']}</b></font>" + (" (auto)" if p["automatyczny"] else ""),
                        " ".join(x for x in [p.get("opis"), p.get("uwagi")] if x) or p["gdzie"]])
    E.append(tabela(wiersze, [72 * mm, 32 * mm, 78 * mm]))

    if kwal:
        E.append(KeepTogether([Paragraph("Ścieżka planistyczna", h2), Paragraph(f"<b>{kwal.get('tytul', '')}</b>. {kwal.get('opis', '')}", st)]))
    otoc = projekt.get("otoczenie") or {}
    if otoc.get("teren"):
        t = otoc["teren"]
        E.append(Paragraph(f"Teren (NMT): wysokości {_f(t.get('h_min'), 1)}–{_f(t.get('h_max'), 1)} m n.p.m., "
                           f"największy spadek ok. {_f(t.get('spadek_max_proc'), 1)}%.", st))
    E.append(Spacer(1, 8))
    E.append(Paragraph(K.ZASTRZEZENIE + f" Wygenerowano programem Chłonność działki {__version__}. Dane: ULDK/KIEG/KIMPZP/NMT GUGiK "
                       "oraz dokumenty wskazane w kolumnie „Źródło”.", mal))
    doc.build(E)
    return bufor.getvalue()


# --- XLSX ---------------------------------------------------------------------
def zestawienie_xlsx(projekt: dict, w: dict, punkty: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Wyniki"
    nag = Font(bold=True, color="FFFFFF")
    tlo = PatternFill("solid", fgColor="1F3A4D")

    def naglowek(arkusz, kolumny, szer):
        arkusz.append(kolumny)
        for i, c in enumerate(arkusz[1], start=1):
            c.font, c.fill = nag, tlo
            arkusz.column_dimensions[c.column_letter].width = szer[i - 1]

    naglowek(ws, ["Wynik", "Wartość", "Jednostka"], [52, 16, 10])
    for nazwa, klucz, jedn in [("Powierzchnia działki", "pow_dzialki", "m²"), ("Obwód", "obwod", "m"), ("Długość frontu", "dl_frontu", "m"),
                               ("Obszar dopuszczalnej zabudowy", "pow_obszaru_zabudowy", "m²"), ("Maks. powierzchnia zabudowy", "max_zabudowa", "m²"),
                               ("Maks. powierzchnia całkowita", "max_calkowita", "m²"), ("Min. powierzchnia całkowita", "min_calkowita", "m²"),
                               ("Min. PBC", "min_pbc", "m²"), ("Na dojazdy i utwardzenia", "bilans_utwardzenia", "m²"),
                               ("Szacunkowa PUM", "pum", "m²"), ("Liczba mieszkań", "mieszkania", "szt."), ("Miejsca postojowe", "miejsca_postojowe", "szt.")]:
        v = w.get(klucz)
        ws.append([nazwa, round(v, 2) if isinstance(v, float) else v, jedn])
    ws.append([])
    ws.append(["Parametr ograniczający", parametr_ograniczajacy(w)])
    for o in w.get("ostrzezenia") or []:
        ws.append(["Ostrzeżenie", o])

    w2 = wb.create_sheet("Wskaźniki")
    naglowek(w2, ["Parametr", "Wartość", "Jednostka", "Źródło", "Status"], [44, 14, 10, 50, 14])
    for k, (etyk, jedn, _) in WSKAZNIKI.items():
        v = (projekt.get("wskazniki") or {}).get(k) or {}
        w2.append([etyk, "plan nie określa" if v.get("brak") else v.get("wartosc", ""), jedn, v.get("zrodlo", ""), v.get("status", "")])

    w3 = wb.create_sheet("Checklista")
    naglowek(w3, ["Obszar", "Punkt kontroli", "Status", "Automatycznie", "Opis", "Uwagi", "Gdzie sprawdzić"], [14, 52, 15, 13, 36, 30, 34])
    for p in punkty:
        w3.append([p["obszar"], p["nazwa"], p["status"], "tak" if p["automatyczny"] else "nie", p.get("opis", ""), p.get("uwagi", ""), p["gdzie"]])

    w4 = wb.create_sheet("Geometria")
    dz = projekt.get("dzialka") or {}
    epsg = dz.get("epsg")
    naglowek(w4, ["Nr", f"E [m] (EPSG:{epsg or 'lokalny'})", "N [m]", "Szer. geogr. [°] WGS84", "Dł. geogr. [°] WGS84",
                  "Krawędź od punktu: długość [m]", "Odsunięcie [m]"], [6, 18, 18, 18, 18, 22, 16])
    for i, p in enumerate(w.get("punkty") or []):
        kr = (w.get("krawedzie") or [{}] * (i + 1))[i]
        ods = (w.get("odsuniecia") or [None] * (i + 1))[i]
        lat = lon = None
        if epsg in UKLADY:
            lat, lon = plaski_na_wgs84(p[0], p[1], epsg)
        w4.append([i + 1, round(p[0], 3), round(p[1], 3), round(lat, 7) if lat is not None else "–",
                   round(lon, 7) if lon is not None else "–", round(kr.get("dlugosc", 0), 2), ods])
    for arkusz in wb.worksheets:
        for wiersz in arkusz.iter_rows():
            for c in wiersz:
                c.alignment = Alignment(wrap_text=True, vertical="top")
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# --- DXF ----------------------------------------------------------------------
def rysunek_dxf(projekt: dict, w: dict) -> bytes:
    z = ZapisDxf()
    z.warstwa("DZIALKA", 7)
    z.warstwa("OBSZAR_ZABUDOWY", 30)
    z.warstwa("FRONT", 5)
    z.warstwa("OPISY", 3)
    pts = w.get("punkty") or []
    if pts:
        z.polilinia("DZIALKA", pts)
        n = len(pts)
        fr = w.get("krawedz_frontu", 0) % n
        z.polilinia("FRONT", [pts[fr], pts[(fr + 1) % n]], zamknieta=False)
        for poly in w.get("obszar_zabudowy") or []:
            z.polilinia("OBSZAR_ZABUDOWY", poly)
        c = w.get("srodek") or pts[0]
        dz = projekt.get("dzialka") or {}
        z.tekst("OPISY", [c[0], c[1] + 1.5], 1.0, f"dz. {dz.get('numer') or ''} {dz.get('obreb') or ''}".strip())
        z.tekst("OPISY", [c[0], c[1]], 0.8, f"P = {_f(w.get('pow_dzialki'), 2)} m2")
        z.tekst("OPISY", [c[0], c[1] - 1.3], 0.8, f"obszar zabudowy {_f(w.get('pow_obszaru_zabudowy'), 2)} m2")
    return z.jako_tekst().encode("utf-8")


def projekt_json(projekt: dict) -> bytes:
    p = dict(projekt)
    p["_program"] = {"nazwa": "chlonnosc-dzialki", "wersja": __version__, "zapisano": time.strftime("%Y-%m-%d %H:%M")}
    return json.dumps(p, ensure_ascii=False, indent=2).encode("utf-8")
