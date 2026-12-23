"""Odczyt decyzji o warunkach zabudowy (WZ) i uchwał MPZP z plików PDF – bez AI.

Działanie:
  1. tekst z każdej strony (pdfplumber, zapasowo pypdf),
  2. rozpoznanie rodzaju dokumentu,
  3. reguły (wyrażenia regularne) dla wskaźników i ustaleń,
  4. wynik: lista PROPOZYCJI z cytatem, numerem strony i oceną pewności.

Użytkownik zawsze zatwierdza propozycje w aplikacji – program nie zgaduje
bez pokazania, skąd wziął wartość. Skany bez warstwy tekstowej nie zostaną
odczytane (potrzebny OCR – patrz docs/DO_POPRAWY.md).
"""
from __future__ import annotations

import io
import re
from dataclasses import asdict, dataclass

LICZBA = r"(\d+(?:[.,]\d+)?)"


@dataclass
class Propozycja:
    klucz: str
    etykieta: str
    wartosc: str
    jednostka: str
    strona: int
    cytat: str
    pewnosc: float  # 0–1

    def slownik(self) -> dict:
        return asdict(self)


# --- tekst z PDF ---------------------------------------------------------------
def tekst_stron(dane: bytes) -> list[str]:
    strony: list[str] = []
    try:
        import pdfplumber
        with pdfplumber.open(io.BytesIO(dane)) as pdf:
            for s in pdf.pages:
                strony.append(s.extract_text() or "")
    except Exception:
        strony = []
    if not any(t.strip() for t in strony):
        try:
            from pypdf import PdfReader
            czytnik = PdfReader(io.BytesIO(dane))
            strony = [(s.extract_text() or "") for s in czytnik.pages]
        except Exception as e:
            raise ValueError(f"Nie udało się odczytać pliku PDF: {e.__class__.__name__}")
    return strony


def _normalizuj(t: str) -> str:
    t = t.replace("\u00a0", " ").replace("­", "")
    t = re.sub(r"-\n(?=[a-ząćęłńóśźż])", "", t)  # dzielenie wyrazów na końcu wiersza
    t = re.sub(r"[ \t]*\n[ \t]*", " ", t)
    t = t.replace("m²", "m2").replace("m 2", "m2")
    # kropki po skrótach („maks.”, „min.”, „ok.”) przerywałyby okna reguł [^.;]
    t = re.sub(r"\bm\.\s?in\.", "między innymi", t)
    t = re.sub(r"\b(maks|max|min|ok|tj|np|pkt|ust|art|nr|ozn|tzw|zw|poz|wys|szer|pow|dz|obr|im|ul)\.(?=\s|\d)", r"\1", t, flags=re.I)
    return re.sub(r"\s{2,}", " ", t)


def _liczba(s: str) -> float:
    return float(s.replace(" ", "").replace(",", "."))


def _cytat(tekst: str, start: int, koniec: int, margines: int = 70) -> str:
    a = max(0, start - margines)
    b = min(len(tekst), koniec + margines)
    return ("…" if a > 0 else "") + tekst[a:b].strip() + ("…" if b < len(tekst) else "")


# --- rodzaj dokumentu --------------------------------------------------------------
def rodzaj_dokumentu(tekst: str) -> str:
    t = tekst.lower()
    wz = len(re.findall(r"warunk\w* zabudowy|decyzj\w*", t))
    mpzp = len(re.findall(r"miejscow\w+ plan\w*|uchwa[lł]\w*", t))
    if wz == 0 and mpzp == 0:
        return "nieznany"
    return "WZ" if wz >= mpzp else "MPZP"


# --- reguły ------------------------------------------------------------------------
SLOWA_LICZBY = {"jedn": 1, "dw": 2, "trz": 3, "czter": 4, "pię": 5, "pie": 5}

REGULY_LICZB = [
    # (klucz, etykieta, jednostka, wzorzec, nr grupy z wartością, pewność)
    ("zabudowa_proc", "Maks. powierzchnia zabudowy", "% działki",
     r"(?:wskaźnik\w*\s+)?(?:wielko\w+\s+)?(?:maksymaln\w+\s+)?powierzchni\w*\s+(?:nowej\s+)?zabudowy[^%.;]{0,140}?" + LICZBA + r"\s*%", 1, 0.85),
    ("pbc_proc", "Min. powierzchnia biologicznie czynna", "% działki",
     r"powierzchni\w*\s+biologicznie\s+czynn\w*[^%.;]{0,120}?" + LICZBA + r"\s*%", 1, 0.85),
    ("wysokosc_elewacji", "Wysokość górnej krawędzi elewacji frontowej", "m",
     r"wysoko\w+\s+(?:górnej\s+)?krawędzi\s+elewacji\s+frontowej[^.;]{0,100}?" + LICZBA + r"\s*m\b", 1, 0.8),
    ("wysokosc_max", "Maks. wysokość zabudowy", "m",
     r"(?:maksymaln\w+\s+)?wysoko\w+\s+(?:zabudowy|budynk\w*|kalenicy|obiekt\w*)[^.;]{0,100}?" + LICZBA + r"\s*m\b", 1, 0.75),
    ("linia_zabudowy_m", "Linia zabudowy – odległość od drogi", "m",
     r"(?:(?:nieprzekraczaln\w+|obowiązując\w+)\s+)?lini\w+\s+(?:nowej\s+)?zabudowy[^.;]{0,160}?" + LICZBA + r"\s*m\b", 1, 0.8),
    ("min_pow_dzialki", "Min. powierzchnia nowo wydzielanej działki", "m²",
     r"powierzchni\w*\s+(?:nowo\s+)?wydziel\w+\s+działk\w*[^.;]{0,60}?(\d[\d ]*)\s*m2", 1, 0.7),
    ("parking_na_mieszk", "Miejsca postojowe na 1 mieszkanie", "szt.",
     LICZBA + r"\s*miejsc\w*\s+postojow\w*\s*(?:na|/|dla)\s*(?:1|jeden|jedno|jedn\w+|każd\w+)?\s*(?:mieszkani|lokal|budyn)", 1, 0.7),
]


def _szukaj_wszystkie(strony: list[str]):
    for nr, surowy in enumerate(strony, start=1):
        yield nr, _normalizuj(surowy)


def _dodaj(lista, **kw):
    # bez duplikatów tej samej wartości dla tego samego klucza
    for p in lista:
        if p.klucz == kw["klucz"] and p.wartosc == kw["wartosc"]:
            return
    lista.append(Propozycja(**kw))


def odczytaj(strony: list[str]) -> dict:
    """Główna funkcja: lista tekstów stron → rodzaj dokumentu, propozycje, metadane."""
    caly = " ".join(_normalizuj(s) for s in strony)
    rodzaj = rodzaj_dokumentu(caly)
    prop: list[Propozycja] = []

    for nr, t in _szukaj_wszystkie(strony):
        # intensywność: przedział lub wartości min/maks
        for m in re.finditer(r"intensywno\w+\s+zabudowy[^.;]{0,80}?(?:od\s+|min\w*\.?\s*)" + LICZBA +
                             r"\s*(?:do|-|–|÷|,|;)\s*(?:maks\w*\.?\s*|max\w*\.?\s*)?" + LICZBA, t, re.I):
            _dodaj(prop, klucz="intensywnosc_min", etykieta="Min. intensywność zabudowy", wartosc=m.group(1).replace(",", "."),
                   jednostka="–", strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.85)
            _dodaj(prop, klucz="intensywnosc_max", etykieta="Maks. intensywność zabudowy", wartosc=m.group(2).replace(",", "."),
                   jednostka="–", strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.85)
        for m in re.finditer(r"(maksymaln\w+|minimaln\w+)\s+intensywno\w+\s+zabudowy[^.;\d]{0,40}?" + LICZBA, t, re.I):
            mx = m.group(1).lower().startswith("maks")
            _dodaj(prop, klucz="intensywnosc_max" if mx else "intensywnosc_min",
                   etykieta="Maks. intensywność zabudowy" if mx else "Min. intensywność zabudowy",
                   wartosc=m.group(2).replace(",", "."), jednostka="–", strona=nr,
                   cytat=_cytat(t, m.start(), m.end()), pewnosc=0.85)

        for klucz, etyk, jedn, wz, grupa, pew in REGULY_LICZB:
            for m in re.finditer(wz, t, re.I):
                war = m.group(grupa).replace(" ", "").replace(",", ".")
                cyt = _cytat(t, m.start(), m.end())
                if klucz == "wysokosc_max" and re.search(r"elewacji\s+frontowej", m.group(0), re.I):
                    continue  # to inna wielkość
                extra = {}
                if klucz == "linia_zabudowy_m":
                    extra_rodzaj = "obowiązująca" if "obowiązując" in m.group(0).lower() else "nieprzekraczalna"
                    etyk_l = f"Linia zabudowy ({extra_rodzaj}) – odległość od drogi"
                    _dodaj(prop, klucz=klucz, etykieta=etyk_l, wartosc=war, jednostka=jedn, strona=nr, cytat=cyt, pewnosc=pew)
                    continue
                _dodaj(prop, klucz=klucz, etykieta=etyk, wartosc=war, jednostka=jedn, strona=nr, cytat=cyt, pewnosc=pew, **extra)

        # liczba kondygnacji (cyfrą lub słownie)
        kondygnacje = list(re.finditer(r"(?:do|nie więcej niż|maksymalnie|max\.?)?\s*\b(\d{1,2}|jedn\w*|dw\w*|trzy|trzech|czter\w*)\s+kondygnacj\w*\b(?!\s+podziemn)(?:\s+nadziemn\w*)?", t, re.I))
        kondygnacje += list(re.finditer(r"liczb\w+\s+kondygnacji(?:\s+nadziemn\w*)?[^.;\d]{0,40}?(\d{1,2})\b", t, re.I))
        for m in kondygnacje:
            s = m.group(1).lower()
            if s.isdigit():
                k = int(s)
            else:
                k = next((v for pref, v in SLOWA_LICZBY.items() if s.startswith(pref)), None)
            if k:
                _dodaj(prop, klucz="kondygnacje_max", etykieta="Maks. liczba kondygnacji nadziemnych", wartosc=str(k),
                       jednostka="szt.", strona=nr, cytat=_cytat(t, m.start(), m.end()),
                       pewnosc=0.8 if m.re.pattern.startswith("liczb") else 0.7)

        # dach: kąt nachylenia (przedział) i rodzaj
        for m in re.finditer(r"(?:kąt\w*|nachyleni\w*)[^.;]{0,80}?(\d{1,2})\s*°?\s*(?:do|-|–|÷)\s*(\d{1,2})\s*°", t, re.I):
            _dodaj(prop, klucz="dach_kat_min", etykieta="Min. kąt nachylenia dachu", wartosc=m.group(1), jednostka="°",
                   strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.8)
            _dodaj(prop, klucz="dach_kat_max", etykieta="Maks. kąt nachylenia dachu", wartosc=m.group(2), jednostka="°",
                   strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.8)
        for m in re.finditer(r"dach\w*\s+(dwuspadow\w+|wielospadow\w+|czterospadow\w+|jednospadow\w+|płask\w+|kopertow\w+|mansardow\w+)", t, re.I):
            _dodaj(prop, klucz="dach_typ", etykieta="Rodzaj dachu", wartosc=m.group(1).lower(), jednostka="",
                   strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.75)
        for m in re.finditer(r"(?:układ\w*|kierun\w*)\s+(?:głównej\s+)?kalenicy[^.;]{0,80}?(równoległ\w+|prostopadł\w+)", t, re.I):
            _dodaj(prop, klucz="kalenica", etykieta="Układ kalenicy względem drogi", wartosc=m.group(1).lower(), jednostka="",
                   strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.7)

        # szerokość elewacji frontowej: przedział albo jedna wartość
        for m in re.finditer(r"szeroko\w+\s+elewacji\s+frontowej[^.;]{0,80}?" + LICZBA + r"\s*(?:m\s*)?(?:do|-|–|÷)\s*" + LICZBA + r"\s*m", t, re.I):
            _dodaj(prop, klucz="szer_elewacji_min", etykieta="Min. szerokość elewacji frontowej", wartosc=m.group(1).replace(",", "."),
                   jednostka="m", strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.8)
            _dodaj(prop, klucz="szer_elewacji_max", etykieta="Maks. szerokość elewacji frontowej", wartosc=m.group(2).replace(",", "."),
                   jednostka="m", strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.8)
        if not any(p.klucz.startswith("szer_elewacji") for p in prop):
            for m in re.finditer(r"szeroko\w+\s+elewacji\s+frontowej[^.;\d]{0,60}?" + LICZBA + r"\s*m", t, re.I):
                _dodaj(prop, klucz="szer_elewacji_max", etykieta="Maks. szerokość elewacji frontowej", wartosc=m.group(1).replace(",", "."),
                       jednostka="m", strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.65)

        # przeznaczenie / symbol terenu (MPZP) albo rodzaj zabudowy (WZ)
        for m in re.finditer(r"teren\w*\s+(?:oznaczon\w+\s+)?(?:na\s+rysunku\s+planu\s+)?symbol\w*\s+([0-9]{0,3}\s?[A-Z]{1,4}(?:/[A-Z]{1,4})?)\b", t):
            _dodaj(prop, klucz="przeznaczenie", etykieta="Przeznaczenie terenu (symbol)", wartosc=m.group(1).replace(" ", ""),
                   jednostka="symbol", strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.75)
        for m in re.finditer(r"(zabudow\w+\s+mieszkaniow\w+\s+(?:jednorodzinn\w+|wielorodzinn\w+)|budyn\w+\s+mieszkaln\w+\s+jednorodzinn\w+)", t, re.I):
            _dodaj(prop, klucz="przeznaczenie", etykieta="Rodzaj zabudowy", wartosc=m.group(1).lower(), jednostka="",
                   strona=nr, cytat=_cytat(t, m.start(), m.end()), pewnosc=0.6)
            break

    meta = _metadane(caly)
    # najbardziej pewna propozycja dla każdego klucza jako pierwsza
    prop.sort(key=lambda p: (p.klucz, -p.pewnosc, p.strona))
    return {"rodzaj": rodzaj, "propozycje": [p.slownik() for p in prop], "metadane": meta,
            "liczba_stron": len(strony), "znakow": len(caly),
            "skan_bez_tekstu": len(caly.strip()) < 50}


def _pierwszy(wzorzec: str, tekst: str, grupa: int = 1, flagi=re.I) -> str:
    m = re.search(wzorzec, tekst, flagi)
    return re.sub(r"\s+", " ", m.group(grupa)).strip(" ,.;") if m else ""


def _zdanie(wzorzec: str, tekst: str, maks: int = 260) -> str:
    m = re.search(wzorzec + r"[^.]{0," + str(maks) + r"}\.?", tekst, re.I)
    return m.group(0).strip() if m else ""


def _metadane(t: str) -> dict:
    """Informacje opisowe (bez danych osobowych inwestora)."""
    return {
        "znak_sprawy": _pierwszy(r"\b(?:znak|sygn\w*|nr)\s*(?:sprawy)?\s*:?\s*([A-ZŁŚŻ]{2,}[A-Za-z0-9.\-/ ]{2,30}?\d{4})", t),
        "data": _pierwszy(r"\bdnia\s+(\d{1,2}[.\s/-]+(?:\d{1,2}|[a-ząćęłńóśźż]+)[.\s/-]+\d{4})", t),
        "organ": _pierwszy(r"\b((?:Wójt|Burmistrz|Prezydent)\s+(?:Gminy|Miasta)?\s*[A-ZŁŚŻŹĆ][\wąćęłńóśźż\-]+(?:\s+[A-ZŁŚŻŹĆ][\wąćęłńóśźż\-]+)?)", t, flagi=0),
        "dzialki": _pierwszy(r"dział[kc]\w*\s+(?:o\s+numer\w*\s+|nr\s+|ewidencyjn\w+\s+(?:nr\s+)?)?((?:\d+(?:/\d+)?(?:\s*,\s*|\s+i\s+)?)+)", t),
        "obreb": _pierwszy(r"obręb\w*\s+(?:ewidencyjn\w+\s+)?(?:nr\s+\d+\s+)?([A-ZŁŚŻŹĆ][\wąćęłńóśźż\-]+)", t, flagi=0),
        "rodzaj_inwestycji": _zdanie(r"(?:dla\s+inwestycji\s+polegającej\s+na|rodzaj\s+inwestycji\s*:?)", t, 200),
        "dostep_do_drogi": _zdanie(r"(?:dostęp\w*\s+do\s+drogi|obsług\w+\s+komunikacyjn\w+|dojazd\w*|zjazd\w*)", t),
        "woda": _zdanie(r"zaopatrzeni\w*\s+w\s+wodę", t),
        "scieki": _zdanie(r"odprowadzani\w*\s+ścieków", t),
        "wody_opadowe": _zdanie(r"(?:wód|wody)\s+opadow\w+", t),
        "energia": _zdanie(r"(?:zaopatrzeni\w*\s+w\s+)?energi\w+\s+elektryczn\w+", t),
        "ogrzewanie": _zdanie(r"(?:ogrzewani\w+|zaopatrzeni\w*\s+w\s+ciepło)", t),
        "odpady": _zdanie(r"(?:gospodark\w+\s+)?odpad\w+", t),
        "termin_waznosci": _zdanie(r"(?:decyzja\s+traci\s+ważność|termin\w*\s+ważności)", t, 160),
    }


def odczytaj_pdf(dane: bytes) -> dict:
    strony = tekst_stron(dane)
    wynik = odczytaj(strony)
    wynik["podglad"] = [s[:600] for s in strony[:3]]
    return wynik


def najlepsze(propozycje: list[dict]) -> dict:
    """Jedna (najpewniejsza) propozycja na klucz – do szybkiego „przyjmij wszystkie”."""
    out: dict[str, dict] = {}
    for p in propozycje:
        if p["klucz"] not in out or p["pewnosc"] > out[p["klucz"]]["pewnosc"]:
            out[p["klucz"]] = p
    return out
