# Do poprawy i rozwoju

## Do sprawdzenia przy pierwszym uruchomieniu z internetem
- [ ] ULDK: wyszukiwanie po „obręb numer” i po identyfikatorze, kliknięcie na mapie (kolejność osi)
- [ ] NMT: kolejność współrzędnych w `GetHbyXY`
- [ ] nazwy warstw WMS (KIEG, KIMPZP, KIUT) i ich wyświetlanie w EPSG:3857
- [ ] porównać powierzchnię z ULDK z powierzchnią ewidencyjną (różnice do kilku m² są normalne)

## Znane ograniczenia
- działka wieloczęściowa: liczona największa część,
- bez shapely działka wklęsła liczona na siatce (obszar zabudowy rysowany jako pasy),
- szerokość obszaru zabudowy wzdłuż frontu przy siatce jest przybliżona,
- reguły PDF rozpoznają typowe sformułowania; nietypowe zapisy trzeba wpisać ręcznie,
- uchwała MPZP z wieloma terenami: propozycje mogą pochodzić z innego terenu – sprawdzaj symbol w cytacie,
- skany bez warstwy tekstowej wymagają OCR poza programem (np. ocrmypdf).

## Pomysły na kolejne wersje
- sąsiedztwo z BDOT10k i analiza urbanistyczna (obszar analizowany 3× front) dla WZ,
- bryła 3D maksymalnej zabudowy (eksport OBJ / IFC),
- warianty założeń obok siebie,
- odczyt obszaru uzupełnienia zabudowy z planu ogólnego (gdy będzie usługa krajowa),
- przeciąganie wierzchołków działki na rysunku,
- OCR (pytesseract) jako opcja dla skanów.
