# Zasady dla przyszłych sesji Claude Code – „Chłonność działki”

Projekt studencki (Politechnika Poznańska, „AI non domain-based tools”). Użytkownik jest studentem architektury, nie programistą: odpowiadaj po polsku, prostym językiem, bez żargonu.

## Twarde zasady (nie łamać)

1. **Program działa bez modelu językowego.** Odczyt dokumentów tylko regułami (`chlonnosc/pdf_dokumenty.py`), a każdą wartość zatwierdza użytkownik. Status „zaproponowany” nie wchodzi do obliczeń (`obliczenia.wartosc`).
2. **Python 3.10–3.13**, uruchamianie przez `start.bat` / `start.sh`. Nie dodawaj zależności bez gotowych paczek dla Windows. Na komputerze autora domyślny jest Python 3.15 – do testów używaj `.venv\Scripts\python` (3.12).
3. **Wszystko po polsku:** interfejs, komunikaty, komentarze, dokumentacja, commity. Słownictwo planistyczne: MPZP, WZ, PBC, intensywność, linia zabudowy.
4. **Tylko dane fikcyjne i publiczne w repo.** Żadnych dokumentów klientów ani danych osobowych. `data/private/`, `cache/`, `.venv/`, `*.pln`, `*.dwg` są w `.gitignore`.
5. **Program się nie wywraca:** złe dane → `BladUzytkownika` / `ZlaGeometria` / `BladUslugi` z polskim komunikatem „co zrobić”. Każdy nowy endpoint w `serwer.py` przechodzi przez `_bezpiecznie`.
6. **Offline:** obliczenia, PDF, DXF, eksport, przykład i ładowanie strony (Leaflet w `web/vendor/`) działają bez internetu.

## Jak pracować

- Przed zmianą interfejsu przeczytaj skill `.claude/skills/interfejs-aplikacji/SKILL.md` i stosuj go.
- Po każdej zmianie: `.venv\Scripts\python -m pytest -q` – wszystko musi przejść. Testy z internetem: `GUGIK_NA_ZYWO=1`.
- Zmiany w zapytaniach do GUGiK: najpierw sprawdź na żywo, jak wygląda odpowiedź, zapisz ją do `tests/dane/` i dopisz test. Formaty odpowiedzi opisuje nagłówek `chlonnosc/gugik.py`.
- Adresy usług i wartości domyślne są w `chlonnosc/konfiguracja.py`.
- Przepisy WZ: źródło pierwotne (ISAP / api.sejm.gov.pl), nie poradniki. Podstawę prawną wpisz w `chlonnosc/wz.py` (`PODSTAWA`) i w `docs/UML.md` (sekcja 3).
- Nowy wskaźnik: `obliczenia.WSKAZNIKI` + reguła w `pdf_dokumenty.py` + test na tekście w `tests/`.
- Dane testowe tworzy `narzedzia/generuj_dane_testowe.py` – nie wrzucaj prawdziwych decyzji.
- Commity po polsku, na gałęzi, potem Pull Request do `main`. Nie wysyłaj nic na GitHub bez zgody użytkownika.
- Zapis sesji: `prompts/RRRR-MM-DD_temat.md` (cel, narzędzie, prompt, wynik, audyt).

## Mapa kodu

`serwer.py` (API + pliki statyczne) → `chlonnosc/`: `gugik` (ULDK/WMS/NMT, cache), `geometria` (granica, obszar zabudowy), `uklady` (PUWG 1992/2000 ↔ WGS84), `obliczenia`, `checklista`, `wz` (kwalifikacja + DOCX), `pdf_dokumenty`, `dxf_io`, `eksport` (PDF/XLSX/DXF/JSON), `demo`. Interfejs: `web/index.html`, `web/app.js`, `web/styl.css`.

## Przypadek testowy

Obręb Tomiczki (gm. Stęszew, TERYT 302114_5.0017). **Działki nr 610 ULDK tam nie zna** (23.12.2026) – testy na żywo używają 53/2 oraz 53/2 + 52/7.
