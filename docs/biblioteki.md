# Przegląd bibliotek Pythona

Wersje Pythona: 3.10–3.13 (start.bat i start.sh pomijają 3.14+, bo część bibliotek – np. shapely, pdfplumber – może nie mieć jeszcze dla nich gotowych paczek).

Kryteria wyboru: działa na Windowsie bez kompilatora (gotowe paczki z pip), jest aktywnie rozwijana, ma licencję pozwalającą na projekt studencki i późniejsze wdrożenie, nie wymaga modelu językowego.

## Wybrane

| Obszar | Biblioteka | Dlaczego |
| --- | --- | --- |
| Serwer i interfejs | biblioteka standardowa (`http.server`, `json`) + strona HTML | zero dodatkowych zależności, aplikacja startuje jednym plikiem, łatwa do przeniesienia przez GitHub |
| Mapa | Leaflet 1.9.4 (JavaScript, kopia w `web/vendor/`, BSD-2) | lekka mapa z obsługą WMS GUGiK; kopia lokalna = strona ładuje się bez internetu (sumy SHA-256 zgodne z oficjalnym wydaniem) |
| Odczyt PDF | **pdfplumber** (zapasowo **pypdf**) | dokładny tekst z podziałem na strony, dobrze radzi sobie z polskimi znakami |
| Generowanie PDF | **reportlab** | karty działki z rysunkiem i tabelami, czcionka DejaVu dla polskich znaków |
| Excel | **openpyxl** | zestawienia z formatowaniem |
| Word | **python-docx** | szkic wniosku o WZ do uzupełnienia w Wordzie lub LibreOffice |
| Połączenia z GUGiK | **requests** | prosta obsługa HTTP, limity czasu, ponawianie |
| Geometria (opcjonalnie) | **shapely** | dokładny obszar zabudowy także dla działek wklęsłych; bez niej program używa własnego algorytmu dla działek wypukłych |
| DXF | własny moduł `dxf_io.py` | odczyt typowych map od geodety (polilinie, linie) i zapis DXF R12; plik wynikowy sprawdzony audytem **ezdxf** (0 błędów) – ezdxf używamy tylko do kontroli, nie w programie |
| Testy | **pytest**, **Playwright** (tylko do testu interfejsu, poza requirements) | testy obliczeń, parsera PDF, DXF, eksportu, API, złych danych; przejście wszystkich kroków w przeglądarce ze zrzutami ekranu |

Układy współrzędnych (PUWG 1992 – EPSG:2180, PUWG 2000 – EPSG:2176–2179) przelicza własny moduł z wzorami odwzorowania Gaussa–Krügera, sprawdzony testami. Dzięki temu `pyproj` nie jest wymagany.

## Rozważane i odłożone

| Biblioteka | Powód |
| --- | --- |
| Streamlit | szybki interfejs, ale cięższy start, mniej kontroli nad wyglądem i interakcją z mapą; HTML + Leaflet daje lepszy efekt przy prezentacji |
| FastAPI / Flask | dobre na wdrożenie produkcyjne, w wersji studenckiej zbędna zależność; serwer jest zbudowany tak, że łatwo go przenieść |
| geopandas | potężne, ale ciężka instalacja na Windowsie; przyda się przy analizie BDOT10k |
| PyMuPDF | bardzo szybki odczyt PDF, ale licencja AGPL utrudnia późniejsze wdrożenie komercyjne |
| pytesseract (OCR) | wymaga osobnej instalacji programu Tesseract; do rozważenia dla skanów decyzji |
| camelot / tabula | odczyt tabel z PDF; wskaźniki w decyzjach zwykle są w tekście, nie w tabelach |
| pyproj | dokładne transformacje, zbędne przy własnym module dla układów 1992 i 2000 |
