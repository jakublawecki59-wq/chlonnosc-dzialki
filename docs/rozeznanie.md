# Rozeznanie: co powinien robić program do analizy chłonności działki

## Jak pracuje architekt przy analizie działki

1. Identyfikuje działkę (numer, obręb, gmina) i pobiera jej granice.
2. Sprawdza podstawę planistyczną: MPZP, a bez planu ścieżkę decyzji WZ. Od 1.09.2026 r. WZ na nowy wniosek wydaje się tylko w gminie z planem ogólnym (art. 59 ust. 3 ustawy z 7.07.2023 r. w brzmieniu Dz.U. 2026 poz. 781), a nowa zabudowa wymaga położenia w obszarze uzupełnienia zabudowy (art. 61 ust. 1 pkt 1a u.p.z.p.) – sprawdzone w tekstach z ISAP.
3. Wypisuje wskaźniki z dokumentu: przeznaczenie, intensywność, % zabudowy, powierzchnię biologicznie czynną, wysokość, kondygnacje, dach, linie zabudowy, parkingi.
4. Liczy, ile można zbudować, i rysuje obszar, w którym budynek może stanąć (linie zabudowy i odległości od granic).
5. Sprawdza otoczenie i ograniczenia: dostęp do drogi, media i sieci, ukształtowanie terenu, klasoużytki, ochronę.
6. Przygotowuje materiał dla klienta: kartę działki z rysunkiem i liczbami, często z zastrzeżeniami.

Profesjonalne analizy chłonności (np. usługi zlecane na zewnątrz) biorą pod uwagę także kształt działki, infrastrukturę podziemną, geologię i nasłonecznienie. Nasza wersja obejmuje to, co da się policzyć z danych publicznych i dokumentu planistycznego, a resztę wyprowadza do checklisty.

## Podobne narzędzia – co robią

Przegląd na poziomie funkcji (bez oceny jakości), żeby wiedzieć, co jest standardem, a co wyróżnikiem.

| Narzędzie / grupa | Co oferuje | Co z tego bierzemy |
| --- | --- | --- |
| Geoportal krajowy (geoportal.gov.pl) | przeglądanie działek, ortofoto, planów (KIMPZP), sieci (KIUT), NMT | te same usługi WMS i ULDK w kroku 1 i 4 |
| Rejestr Urbanistyczny / portal planów | plany ogólne, obszary uzupełnienia zabudowy, akty planistyczne | pytania w kroku 6, link w checkliście (automatyczny odczyt – w przyszłości) |
| Raporty o terenie (np. OnGeo) | płatny raport PDF: plan, media, hałas, zagrożenia, ceny | idea „karty działki” jako jednego dokumentu dla klienta |
| Portale gmin (e-mapa, SIP) | lokalne plany z ustaleniami, wypisy | źródło do wpisania wskaźników ręcznie ze „źródłem” |
| Narzędzia typu „site feasibility” (np. Autodesk Forma, TestFit, Archistar, Giraffe) | automatyczne warianty zabudowy, bryły 3D, analizy nasłonecznienia, często z AI | z nich: obszar zabudowy, parametr ograniczający, bilans; bryła 3D – na później |
| Arkusze kalkulacyjne pracowni | ręczny bilans: % zabudowy, PBC, intensywność, PUM | te same wzory, ale z geometrią działki i źródłem każdej liczby |

Wyróżnik naszego programu: działa lokalnie, bez konta i bez AI, każda liczba ma źródło (cytat i stronę z dokumentu), a obszar zabudowy wynika z prawdziwej geometrii działki z ULDK/DXF.

## Funkcje: zakres programu

| Funkcja | W wersji 1.1 | Uwagi |
| --- | --- | --- |
| Działka z ULDK po numerze lub identyfikatorze, też kilka działek naraz | tak | GetParcelByIdOrNr, GetParcelById, GetAggregateArea |
| Działka po kliknięciu na mapie | tak | GetParcelByXY |
| Działka z DXF od geodety, wybór warstw | tak | LWPOLYLINE, POLYLINE, LINE (linie składane w obrys), układ 1992/2000 rozpoznawany po zakresie współrzędnych |
| Odczyt PDF decyzji WZ i uchwały MPZP (bez AI) | tak | reguły i wyrażenia regularne, propozycje do zatwierdzenia |
| Okno ręcznego wpisu wskaźników ze źródłem | tak | „plan nie określa”, przedziały |
| Obliczenia chłonności i parametr ograniczający | tak | |
| Obszar dopuszczalnej zabudowy (front + boki) | tak | odsunięcia edytowalne, do weryfikacji z WT |
| Mapa z podkładami GUGiK (ortofoto, działki, MPZP, sieci) | tak | WMS, wymaga internetu |
| Sprawdzenie, czy w punkcie jest MPZP | orientacyjnie | GetFeatureInfo KIMPZP |
| Wysokości terenu i spadek | tak | usługa NMT GUGiK, GetHByPointList (sprawdzone na żywo) |
| Checklista końcowa (auto + ręczna) | tak | |
| Kwalifikacja WZ i szkic wniosku DOCX | tak | układ wzoru Dz.U. 2024 poz. 351 |
| Karta działki PDF, XLSX, DXF, projekt JSON | tak | |
| Analiza urbanistyczna „dobrego sąsiedztwa” z BDOT10k | rozwój | dane per powiat, duże pliki |
| Bryła 3D maksymalnej zabudowy | rozwój | |
| OCR skanów PDF | rozwój | wymaga Tesseracta |

## Źródła danych publicznych

| Źródło | Co daje | Sposób |
| --- | --- | --- |
| ULDK GUGiK | granica działki, identyfikator TERYT, gmina, obręb, numer | `https://uldk.gugik.gov.pl/?request=...` |
| KIEG (Krajowa Integracja Ewidencji Gruntów) | podkład działek i budynków | WMS |
| KIMPZP (Krajowa Integracja MPZP) | rysunki planów, informacja o planie w punkcie | WMS, GetFeatureInfo |
| KIUT (Krajowa Integracja Uzbrojenia Terenu) | sieci uzbrojenia | WMS |
| Ortofotomapa | zdjęcie lotnicze | WMS |
| NMT | wysokość terenu w punktach | usługa GetHByPointList / GetHbyXY |
| Geoportal Krajowy, Rejestr Urbanistyczny | plan ogólny, obszary uzupełnienia zabudowy | przegląd ręczny, w przyszłości GML |
| BDOT10k | budynki sąsiednie, drogi | pobieranie per powiat (rozwój) |

Adresy i parametry usług są w `chlonnosc/konfiguracja.py`, żeby łatwo je poprawić, jeśli GUGiK coś zmieni.

## Zasady

- Liczby pochodzą z danych i obliczeń, a nie z modelu językowego. Odczyt PDF tylko proponuje wartości, zawsze z cytatem i numerem strony.
- Każdy wynik ma zastrzeżenie, że jest szacunkiem do weryfikacji przez projektanta, a nie interpretacją prawną.
- Bez internetu działa tryb demo, DXF, PDF, obliczenia i eksport; mapy i ULDK wymagają sieci.

## Co później (poza wersją 1.1)

- analiza „dobrego sąsiedztwa” z BDOT10k w obszarze analizowanym (3 × front, 50–200 m),
- odczyt planu ogólnego i obszarów uzupełnienia zabudowy z Rejestru Urbanistycznego (GML),
- bryła 3D maksymalnej zabudowy (OBJ/IFC) i nasłonecznienie,
- OCR skanów (Tesseract), warianty założeń obok siebie, edycja wierzchołków działki na rysunku.
