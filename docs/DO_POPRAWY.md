# Do poprawy i rozwoju

## Znane ograniczenia (wersja 1.1)

- **Działka 610 w obrębie Tomiczki** (przypadek z założeń projektu) – ULDK jej nie zna (23.12.2026, obręb 302114_5.0017). W próbce ok. 30 punktów na obszarze obrębu najwyższy znaleziony numer to 107/2. Trzeba potwierdzić numer i obręb (może inny obręb gminy Stęszew albo numer z „/”). Do testów używamy 53/2.
- **Serwer ewidencji powiatu poznańskiego** odpowiada przez ULDK niestabilnie – czasem „usługa nie zwróciła odpowiedzi”. Program pokazuje komunikat i nie zapamiętuje błędu; pomaga ponowna próba albo kliknięcie na mapie.
- **Działka wieloczęściowa** z ULDK: liczona jest największa część (komunikat w kroku 1). Scalanie działek niesąsiadujących program odrzuca z komunikatem.
- **DXF bez shapely:** obrysy złożone z linii, w których w jednym punkcie spotykają się 3 lub więcej linii (wspólne krawędzie sąsiednich działek), składa tylko wersja z shapely (instalowana domyślnie).
- **Bez shapely** działka wklęsła liczona na siatce (obszar zabudowy rysowany jako pasy, dokładność ok. ±kilka cm na krawędziach).
- **Reguły PDF** rozpoznają typowe sformułowania decyzji WZ i uchwał MPZP. Nietypowe zapisy (np. wskaźnik zabudowy jako ułamek „0,3” zamiast „30%”, wskaźniki w tabelach) trzeba wpisać ręcznie.
- **Uchwała MPZP z wieloma terenami:** propozycje mogą pochodzić z innego terenu – sprawdzaj symbol w cytacie.
- **Skany bez warstwy tekstowej** wymagają OCR poza programem (np. ocrmypdf, Adobe Acrobat).
- **KIMPZP** zna tylko plany przekazane przez gminy do integracji – brak wyniku nie znaczy, że planu nie ma.
- **Plan ogólny i obszar uzupełnienia zabudowy** – program nie odczytuje ich automatycznie (pytania w kroku 6 wypełnia użytkownik).
- **Odsunięcia od granic** są założeniem (domyślnie 4 m, front 6 m) – trzeba je sprawdzić z warunkami technicznymi (§ 12 WT) i z dokumentem.
- **Działka przykładowa** jest fikcyjna, ale leży w realnym miejscu koło Stęszewa – na mapie KIEG nakłada się na prawdziwe działki. Na prezentacji warto to powiedzieć.
- W konsoli przeglądarki przy nieznalezionej działce pojawia się „502 Bad Gateway” – to celowy kod odpowiedzi serwera dla błędu usługi zewnętrznej (komunikat dla użytkownika jest po polsku).

## Nie sprawdzono (brak w środowisku testowym)

- otwarcie eksportowanego DXF w ArchiCADzie (audyt ezdxf: 0 błędów),
- uruchomienie `start.sh` na macOS / Linux (sprawdzono tylko składnię `bash -n`),
- Python 3.11 (testy przechodzą na 3.10, 3.12 i 3.13),
- przeglądarki Safari i Firefox (sprawdzono Chromium).

## Pomysły na kolejne wersje (od największej wartości)

1. Plan ogólny i obszary uzupełnienia zabudowy z Rejestru Urbanistycznego (GML / usługa krajowa) – automatyczna odpowiedź na pytania WZ.
2. Analiza „dobrego sąsiedztwa” z BDOT10k w obszarze analizowanym (3 × front, 50–200 m): średnia linia zabudowy, wskaźnik zabudowy i szerokość elewacji sąsiadów.
3. Podgląd strony PDF z podświetlonym cytatem obok propozycji.
4. Bryła 3D maksymalnej zabudowy (eksport OBJ / IFC) i proste nasłonecznienie.
5. Warianty założeń obok siebie (np. dom jednorodzinny / bliźniak).
6. Przeciąganie wierzchołków działki na rysunku (korekta granicy z DXF).
7. OCR (pytesseract) jako opcja dla skanów.
8. Tryb ciemny i skróty klawiszowe (Alt+1…7, Ctrl+S).
