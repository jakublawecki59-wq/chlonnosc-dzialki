# Instrukcja testów

## 1. Testy automatyczne (1 minuta)

Windows:
```
.venv\Scripts\python -m pytest -q
```
macOS / Linux: `.venv/bin/python -m pytest -q`

Wynik 23.12.2026: **118 testów przechodzi, 2 pominięte** (testy z internetem). Testy działają bez internetu: usługi GUGiK są sprawdzane na prawdziwych odpowiedziach zapisanych w `tests/dane/`.

| Plik | Co sprawdza |
| --- | --- |
| `tests/test_rdzen.py` | układy współrzędnych (PKiN, tam i z powrotem dla 2176–2180), geometria, obliczenia, checklista, kwalifikacja WZ (11 scenariuszy) |
| `tests/test_pliki.py` | odczyt PDF testowych, DXF (odczyt/zapis), wszystkie eksporty, API serwera |
| `tests/test_gugik.py` | parser ULDK (wszystkie formaty odpowiedzi i błędów), brak zapisu błędów w cache, brak internetu, KIMPZP (plan / brak / nie wiadomo), NMT |
| `tests/test_zle_dane.py` | złe granice (ósemka, tekst zamiast liczb, 2 punkty), działka wklęsła bez shapely, puste/uszkodzone PDF i DXF, DWG zamiast DXF, skan bez tekstu, zły JSON projektu, złe parametry API, mapa DXF ze wspólnymi krawędziami działek i 3000 odcinków, scalanie niesąsiadujących działek |

Testy z internetem (ULDK, KIMPZP, NMT na obrębie Tomiczki):
```
set GUGIK_NA_ZYWO=1
.venv\Scripts\python -m pytest -q tests/test_gugik.py
```

Nowe pliki testowe (fikcyjne): `python narzedzia/generuj_dane_testowe.py`.

## 2. Testy ręczne przed prezentacją (ok. 15 minut)

Zaznaczaj ☐ → ☑. Jeśli coś nie działa – zrób zrzut ekranu i załóż Issue.

| # | Kroki | Oczekiwany wynik |
| --- | --- | --- |
| 1 | Dwuklik `start.bat` (macOS/Linux: `./start.sh`) | czarne okno, potem przeglądarka z adresem `http://localhost:8765` |
| 2 | **Przykład** (prawy górny róg) | działka 610 (fikcyjna), 1192,52 m², zielone kropki przy krokach 1–3 |
| 3 | Krok 1: wpisz `Tomiczki 53/2` → Szukaj | działka z ULDK, 30 059,40 m², gm. Stęszew, obrys na mapie |
| 4 | Krok 1: wpisz `Tomiczki 610` → Szukaj | czerwony komunikat: w obrębie Tomiczki ULDK nie znalazła działki nr 610 |
| 5 | Krok 1: po wczytaniu 53/2 kliknij „＋ Dołącz sąsiednią działkę”, wpisz `Tomiczki 52/7` (albo kliknij ją na mapie) | „Działka nr 53/2 + 52/7”, 76 626,62 m², lista 2 działek z przyciskami „usuń”. Dołączenie 64/4 (nie graniczy) → komunikat, tryb łączenia zostaje. „usuń” przy 52/7 → wraca sama 53/2. Przy „Przykładzie” przycisk jest wyłączony |
| 6 | Krok 1: kliknij inną działkę na mapie (przybliż – widać numery działek) | pobiera działkę w tym miejscu |
| 7 | Krok 1: przyciski „układ lokalny”, „linie, PUWG 1992”, „PUWG 2000, osie X/Y” → kliknij „Obrys 1” | 916,00 m² (dla PUWG 2000: 916,76 m² – inna skala odwzorowania); dwa ostatnie pokazują się na mapie |
| 8 | Krok 1: kliknij inną krawędź na rysunku | zmienia się front (niebieska linia) i obszar zabudowy w kroku 3 |
| 9 | Krok 2: „skan bez tekstu” | komunikat o skanie i OCR |
| 10 | Krok 2: „przykładowa decyzja WZ” → jedną propozycję **Odrzuć**, potem „Przyjmij wszystkie pewne” | tabela wypełniona, status „zatwierdzony”, źródło z numerem strony |
| 11 | Krok 2: popraw wartość ręcznie, zaznacz „Nie określa” przy innym wskaźniku | status „wpisany ręcznie” / „plan nie określa”; analiza przelicza się |
| 12 | Krok 3: wpisz odsunięcie 3 przy jednej krawędzi | obszar zabudowy na rysunku się zmienia |
| 13 | Krok 4: Sprawdź MPZP, Pobierz wysokości; włącz ortofoto i KIUT | wynik KIMPZP (dla przykładu: brak planu), wysokości ok. 79–80 m n.p.m.; warstwy na mapie |
| 14 | Krok 5: zmień status punktu „Księga wieczysta”, dopisz uwagę | liczniki OK / do sprawdzenia zmieniają się |
| 15 | Krok 6: „Czy działka leży w OUZ?” → Nie; potem „odbudowa/rozbudowa…?” → Tak | najpierw „WZ dla nowej zabudowy niemożliwa”, potem „Można przygotować wniosek”, z podstawą prawną |
| 16 | Krok 6: Pobierz szkic wniosku (DOCX) | Word: czerwony napis „SZKIC POMOCNICZY”, sekcje 1–11, A, B, bez danych osobowych |
| 17 | Krok 7: pobierz PDF, XLSX, DXF, JSON | PDF: rysunek z podziałką i strzałką N; DXF otwiera się w ArchiCAD/AutoCAD (warstwy DZIALKA, OBSZAR_ZABUDOWY, FRONT, OPISY, jednostki: metry) |
| 18 | Odśwież stronę (F5) | projekt zostaje |
| 19 | Zapisz → Nowy → Otwórz zapisany JSON | projekt wraca w całości |
| 20 | Wyłącz Wi-Fi, odśwież, Przykład, krok 2 → przykładowy MPZP, krok 7 → PDF | wszystko działa; mapa bez podkładu (szare tło) |
| 21 | Telefon albo wąskie okno (F12 → widok urządzenia) | kroki na górze, brak przewijania w poziomie |
| 22 | `python narzedzia/wczytaj_pdf.py data/test/ --csv test.csv` | lista wskaźników z 4 plików, plik CSV otwiera się w Excelu |

## 3. Co sprawdzono automatycznie przy powstaniu wersji 1.1 (23.12.2026)

- **pytest:** 118 testów zielonych na Pythonie 3.10, 3.12 i 3.13 (także na świeżym `git clone` po instalacji przez `start.bat`).
- **start.bat na czystym folderze:** wybrał Pythona 3.12 (pominął domyślnego 3.15), utworzył `.venv`, zainstalował biblioteki, serwer odpowiadał po ok. 66 s.
- **Usługi GUGiK na żywo** (obręb Tomiczki, gm. Stęszew): ULDK (wszystkie 4 zapytania), KIMPZP GetFeatureInfo (Tomiczki – brak planu, Poznań – plan „Park Golęcin”), NMT (79–101 m n.p.m.), GetCapabilities KIEG/KIMPZP/KIUT/ortofoto (nazwy warstw zgodne z konfiguracją), GetMap w EPSG:3857.
- **Przeglądarka (Playwright, Chromium, skrypt `narzedzia/test_przegladarki.py`, wybrane zrzuty w `docs/zrzuty/`):** wszystkie 7 kroków ze zrzutami ekranu 1400 px i 390 px, eksporty, odświeżenie, otwarcie JSON, zły JSON, tryb offline (zablokowany internet).
- **Pliki wynikowe:** DXF – audyt ezdxf 0 błędów; XLSX – 4 arkusze; DOCX – nagłówek „SZKIC POMOCNICZY” i sekcje formularza; PDF – podgląd strony.
- **Diagramy Mermaid** w `docs/UML.md` – wszystkie 9 renderuje się bez błędów (mermaid 11).

Nie sprawdzono: otwarcie DXF w samym ArchiCADzie (brak programu w środowisku testowym), uruchomienie `start.sh` na macOS/Linux (sprawdzone tylko: `bash -n start.sh` i prawo wykonywania w git), Python 3.11 (sprawdzone 3.10, 3.12, 3.13), Safari i Firefox.

## 4. Test przeglądarki automatycznie (dla zespołu)

```
pip install playwright
playwright install chromium
python serwer.py --bez-przegladarki          (w osobnym oknie)
python narzedzia/test_przegladarki.py http://localhost:8765
```
Zrzuty i raport trafiają do `wyniki_testu/` (folder ignorowany przez git).
