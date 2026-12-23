# Opis Pull Requesta: `rozwoj/wersja-1-1` → `main`

Gotowy tekst do wklejenia przy tworzeniu PR na github.com (tytuł i opis).

---

**Tytuł:** Wersja 1.1 – sprawdzenie na żywo z GUGiK, poprawki, testy i dokumentacja

## Co się zmienia

- **Usługi GUGiK sprawdzone na żywo** (obręb Tomiczki, gm. Stęszew) i dopasowane parsery: ULDK (po nazwie obrębu, identyfikatorze, kliknięciu, działki scalone), KIMPZP (poprawne polskie znaki, lista planów), NMT (jedno zapytanie, właściwa kolejność osi). Błędne odpowiedzi nie trafiają do pamięci podręcznej.
- **Działka 610 w Tomiczkach nie istnieje w ULDK** – testy na żywo używają 53/2 (i 53/2 + 52/7).
- **Moduł WZ oparty na tekście ustawy** (ISAP): art. 61 u.p.z.p., art. 59 ustawy z 7.07.2023 w brzmieniu Dz.U. 2026 poz. 781; szkic DOCX w układzie formularza z Dz.U. 2024 poz. 351.
- **Nowe funkcje:** granica z osobnych linii DXF (także mapy ze wspólnymi krawędziami działek), wykrywanie granicy-ósemki, kondygnacje z wysokości, PBC jako parametr ograniczający, zatwierdzanie propozycji, przykładowe pliki DXF jednym kliknięciem.
- **Interfejs:** Leaflet lokalnie (strona działa offline), poprawki widoku na telefonie, polski zapis liczb, podziałka i strzałka północy.
- **start.bat** wybiera Pythona 3.10–3.13 (pomija 3.14+), naprawia złe `.venv`; `start.sh` wykonywalny.
- **Testy:** 27 → 118 (+2 z internetem): usługi GUGiK na zapisanych odpowiedziach, złe dane, API; test przeglądarki `narzedzia/test_przegladarki.py`.
- **Dokumentacja:** README dla laika, UML (nowa decyzja WZ), rozeznanie z przeglądem podobnych narzędzi, decyzje D11–D17, instrukcja testów, CLAUDE.md, zapis sesji.

## Jak sprawdzono

- `pytest`: 118 zielonych na Pythonie 3.10, 3.12 i 3.13, również na świeżym `git clone` po instalacji przez `start.bat`,
- Playwright (Chromium): wszystkie 7 kroków na 1400 px i 390 px, eksporty, odświeżenie, otwarcie projektu, tryb bez internetu,
- DXF – audyt ezdxf: 0 błędów; diagramy Mermaid 9/9.

## Do sprawdzenia przez recenzenta

- [ ] Kacper: `chlonnosc/obliczenia.py`, `chlonnosc/geometria.py` – wzory i odsunięcia
- [ ] Oscar: przejście testów ręcznych z `docs/INSTRUKCJA_TESTOW.md`, wygląd na telefonie
- [ ] ktoś z ArchiCADem: otwarcie eksportowanego DXF
- [ ] potwierdzić numer działki z założeń projektu (610 w Tomiczkach nie istnieje w ULDK)

🤖 Generated with [Claude Code](https://claude.com/claude-code)
