"""Odczyt decyzji WZ / uchwały MPZP z PDF – bez interfejsu i bez LLM.

Przykłady:
    python narzedzia/wczytaj_pdf.py decyzja.pdf
    python narzedzia/wczytaj_pdf.py decyzja.pdf --json wskazniki.json
    python narzedzia/wczytaj_pdf.py decyzja.pdf --projekt projekt.json   # dopisze wskaźniki do projektu aplikacji
    python narzedzia/wczytaj_pdf.py folder_z_pdf/ --csv zestawienie.csv  # wiele plików naraz

Każda wartość ma numer strony i cytat – sprawdź ją w dokumencie przed użyciem.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # polskie znaki w konsoli Windows

from chlonnosc.pdf_dokumenty import najlepsze, odczytaj_pdf  # noqa: E402


def odczytaj_plik(sciezka: Path) -> dict:
    wynik = odczytaj_pdf(sciezka.read_bytes())
    wynik.pop("podglad", None)
    wynik["plik"] = sciezka.name
    return wynik


def wypisz(w: dict) -> None:
    print("=" * 78)
    print(f"{w['plik']}  ·  rodzaj: {w['rodzaj']}  ·  stron: {w['liczba_stron']}")
    if w["skan_bez_tekstu"]:
        print("  ! PDF bez warstwy tekstowej (skan) – wykonaj OCR, np. ocrmypdf, i spróbuj ponownie.")
        return
    if w["metadane"]:
        print("-- dane sprawy --")
        for k, v in w["metadane"].items():
            if v:
                print(f"  {k:<18} {v}")
    print("-- wskaźniki (najpewniejsza propozycja dla każdego parametru) --")
    if not w["propozycje"]:
        print("  nie rozpoznano wartości – wpisz je ręcznie w aplikacji")
    for p in najlepsze(w["propozycje"]).values():
        print(f"  {p['etykieta']:<48} {p['wartosc']:>10} {p['jednostka']:<6} s.{p['strona']}  ({int(p['pewnosc'] * 100)}%)")
        print(f"      „{p['cytat'][:110]}”")


def main() -> int:
    ap = argparse.ArgumentParser(description="Odczyt wskaźników z PDF decyzji WZ / MPZP")
    ap.add_argument("sciezka", help="plik PDF albo folder z plikami PDF")
    ap.add_argument("--json", help="zapisz pełny wynik do pliku JSON")
    ap.add_argument("--csv", help="zapisz najpewniejsze wartości do CSV (Excel)")
    ap.add_argument("--projekt", help="dopisz wartości do pliku projektu aplikacji (.json); tworzy plik, jeśli go nie ma")
    a = ap.parse_args()

    src = Path(a.sciezka)
    pliki = sorted(src.glob("*.pdf")) if src.is_dir() else [src]
    if not pliki or not all(p.exists() for p in pliki):
        print(f"Nie znaleziono pliku PDF: {src}", file=sys.stderr)
        return 1
    wyniki = []
    for p in pliki:
        try:
            w = odczytaj_plik(p)
        except Exception as e:  # uszkodzony / zaszyfrowany PDF nie przerywa całej serii
            print(f"{p.name}: nie udało się odczytać ({e})", file=sys.stderr)
            continue
        wyniki.append(w)
        wypisz(w)

    if a.json:
        Path(a.json).write_text(json.dumps(wyniki if len(wyniki) > 1 else (wyniki or [{}])[0], ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nZapisano {a.json}")
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as f:
            z = csv.writer(f, delimiter=";")
            z.writerow(["plik", "parametr", "klucz", "wartość", "jednostka", "strona", "pewność", "cytat"])
            for w in wyniki:
                for p in najlepsze(w["propozycje"]).values():
                    z.writerow([w["plik"], p["etykieta"], p["klucz"], p["wartosc"], p["jednostka"], p["strona"], p["pewnosc"], p["cytat"]])
        print(f"Zapisano {a.csv}")
    if a.projekt and wyniki:
        sciezka = Path(a.projekt)
        try:
            projekt = json.loads(sciezka.read_text(encoding="utf-8")) if sciezka.exists() else {"nazwa": "projekt z PDF", "wskazniki": {}}
        except (json.JSONDecodeError, UnicodeDecodeError):
            print(f"{a.projekt} nie jest plikiem projektu (zły JSON) – nic nie zapisano.", file=sys.stderr)
            return 1
        if not isinstance(projekt.get("wskazniki", {}), dict):
            projekt["wskazniki"] = {}
        projekt.setdefault("wskazniki", {})
        w = wyniki[0]
        if len(wyniki) > 1:
            print(f"Uwaga: do projektu trafiają tylko wartości z pierwszego pliku ({w['plik']}).")
        dopisane, pominiete = 0, []
        for p in najlepsze(w["propozycje"]).values():
            stary = projekt["wskazniki"].get(p["klucz"]) or {}
            if stary.get("status") in ("zatwierdzony", "wpisany", "brak"):
                pominiete.append(p["etykieta"])  # nie nadpisujemy decyzji użytkownika
                continue
            # status „zaproponowany” – wartość NIE wchodzi do obliczeń, dopóki nie zatwierdzisz jej w aplikacji
            projekt["wskazniki"][p["klucz"]] = {"wartosc": p["wartosc"], "zrodlo": f"{w['plik']}, s. {p['strona']}",
                                                "status": "zaproponowany", "brak": False}
            dopisane += 1
        sciezka.write_text(json.dumps(projekt, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Dopisano {dopisane} propozycji do {a.projekt}. Otwórz plik w aplikacji (przycisk „Otwórz”) "
              "i zatwierdź każdą wartość w kroku 2.")
        if pominiete:
            print("Pominięto (już zatwierdzone przez Ciebie): " + ", ".join(pominiete))
    return 0 if wyniki else 1


if __name__ == "__main__":
    raise SystemExit(main())
