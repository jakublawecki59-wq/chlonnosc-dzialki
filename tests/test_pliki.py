"""Testy plików: PDF (odczyt), DXF (odczyt/zapis), eksporty, serwer HTTP."""
import io
import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from chlonnosc import dxf_io, eksport, pdf_dokumenty, wz
from chlonnosc.demo import projekt_demo
from conftest import KATALOG

TEST = KATALOG / "data" / "test"


def test_pdf_decyzja_wz():
    w = pdf_dokumenty.odczytaj_pdf((TEST / "decyzja_wz_przyklad.pdf").read_bytes())
    naj = {k: p["wartosc"] for k, p in pdf_dokumenty.najlepsze(w["propozycje"]).items()}
    assert w["rodzaj"] == "WZ"
    assert naj["zabudowa_proc"] == "30" and naj["pbc_proc"] == "50" and naj["linia_zabudowy_m"] == "6.0"
    assert naj["dach_kat_min"] == "30" and naj["dach_kat_max"] == "45" and naj["kondygnacje_max"] == "2"
    assert w["metadane"]["dzialki"] == "610" and w["metadane"]["znak_sprawy"] == "RGP.6730.15.2026"


def test_pdf_mpzp():
    w = pdf_dokumenty.odczytaj_pdf((TEST / "mpzp_przyklad.pdf").read_bytes())
    naj = {k: p["wartosc"] for k, p in pdf_dokumenty.najlepsze(w["propozycje"]).items()}
    assert w["rodzaj"] == "MPZP"
    assert naj["intensywnosc_min"] == "0.1" and naj["intensywnosc_max"] == "0.6"
    assert naj["zabudowa_proc"] == "35" and naj["min_pow_dzialki"] == "800"


def test_pdf_tekst_bez_pliku():
    w = pdf_dokumenty.odczytaj(["Maksymalna powierzchnia zabudowy: 25% powierzchni działki."])
    assert any(p["klucz"] == "zabudowa_proc" and p["wartosc"] == "25" for p in w["propozycje"])


def test_dxf_testowy():
    r = dxf_io.wczytaj_dxf((TEST / "przyklad_dzialka.dxf").read_bytes())
    kand = dxf_io.wybierz_dzialki(r["encje"], ["DZIALKA_GRANICA"])
    assert kand[0]["powierzchnia"] == pytest.approx(916)
    assert dxf_io.zgadnij_znaczenie("LINIA_ZABUDOWY") == "linia zabudowy"


def test_dxf_zapis_i_odczyt():
    z = dxf_io.ZapisDxf()
    z.warstwa("DZIALKA", 7)
    z.polilinia("DZIALKA", [[0, 0], [10, 0], [10, 10]])
    z.tekst("DZIALKA", [1, 1], 1, "Łódź działka")
    r = dxf_io.wczytaj_dxf(z.jako_tekst())
    assert dxf_io.wybierz_dzialki(r["encje"], ["DZIALKA"])[0]["powierzchnia"] == pytest.approx(50)


@pytest.fixture(scope="module")
def analiza_demo():
    import serwer
    p = projekt_demo()
    serwer.normalizuj_dzialke(p["dzialka"])
    return p, serwer.analiza(p)


def test_eksporty(analiza_demo):
    p, a = analiza_demo
    pdf = eksport.karta_pdf(p, a["wynik"], a["checklista"], a["kwalifikacja"])
    assert pdf.startswith(b"%PDF") and len(pdf) > 5000
    import pdfplumber
    with pdfplumber.open(io.BytesIO(pdf)) as d:
        tekst = "".join(s.extract_text() or "" for s in d.pages)
    assert "Karta działki" in tekst and "Checklista" in tekst
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(eksport.zestawienie_xlsx(p, a["wynik"], a["checklista"])))
    assert wb.sheetnames == ["Wyniki", "Wskaźniki", "Checklista", "Geometria"]
    dxf = eksport.rysunek_dxf(p, a["wynik"]).decode()
    assert "OBSZAR_ZABUDOWY" in dxf and "EOF" in dxf
    from docx import Document
    doc = Document(io.BytesIO(wz.wniosek_docx(p, a["wynik"], a["kwalifikacja"])))
    assert any("SZKIC" in par.text for par in doc.paragraphs)
    assert json.loads(eksport.projekt_json(p))["dzialka"]["numer"] == "610"


@pytest.fixture(scope="module")
def adres():
    import serwer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), serwer.Obsluga)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def _post(url, dane, typ="application/json"):
    req = urllib.request.Request(url, data=dane, headers={"Content-Type": typ}, method="POST")
    try:
        with urllib.request.urlopen(req) as o:
            return o.status, o.read(), o.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def test_serwer_api(adres):
    with urllib.request.urlopen(adres + "/") as o:
        assert "Chłonność działki" in o.read().decode()
    with urllib.request.urlopen(adres + "/api/demo") as o:
        demo = json.loads(o.read())
    kod, tresc, _ = _post(adres + "/api/analiza", json.dumps(demo).encode())
    assert kod == 200 and json.loads(tresc)["wynik"]["max_zabudowa"] > 0
    kod, tresc, _ = _post(adres + "/api/pdf", (TEST / "decyzja_wz_przyklad.pdf").read_bytes(), "application/pdf")
    assert kod == 200 and json.loads(tresc)["rodzaj"] == "WZ"
    kod, tresc, _ = _post(adres + "/api/pdf", b"to nie pdf", "application/pdf")
    assert kod == 400 and "PDF" in json.loads(tresc)["blad"]
    kod, tresc, _ = _post(adres + "/api/analiza", b"{zepsuty json")
    assert kod == 400
    for typ in ["pdf", "xlsx", "dxf", "docx", "json"]:
        kod, tresc, nagl = _post(adres + "/api/eksport/" + typ, json.dumps(demo).encode())
        assert kod == 200 and len(tresc) > 100 and "attachment" in nagl["Content-Disposition"]
    kod, _, _ = _post(adres + "/api/normalizuj", json.dumps({"punkty": [[0, 0], [1, 1]]}).encode())
    assert kod == 400
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(adres + "/../serwer.py")
