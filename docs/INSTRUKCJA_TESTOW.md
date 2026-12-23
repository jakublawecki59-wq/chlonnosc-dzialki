# Instrukcja testów

## Testy automatyczne

```
python -m pytest -q
```

27 testów: przeliczenia układów, geometria (także działka wklęsła), obliczenia i błędne dane, checklista, kwalifikacja WZ, odczyt obu PDF testowych, DXF (odczyt i zapis), wszystkie eksporty, API serwera (także złe pliki i próba wyjścia poza katalog `web/`).

Nowe PDF testowe (fikcyjne): `python narzedzia/generuj_dane_testowe.py`.

## Testy ręczne (ok. 15 min, przed prezentacją)

| # | Kroki | Oczekiwany wynik |
| --- | --- | --- |
| 1 | `start.bat` / `./start.sh` | otwiera się przeglądarka, w terminalu adres `http://localhost:8765` |
| 2 | **Przykład** | działka 610 (fikcyjna), ok. 1192,5 m², kropki przy krokach |
| 3 | Krok 1: wpisz `Tomiczki 610` → Szukaj | działka z ULDK na mapie; jeśli jest kilka – lista do wyboru |
| 4 | Krok 1: kliknij inną działkę na mapie | działka pobrana z ULDK w tym miejscu |
| 5 | Krok 1: wczytaj `data/test/przyklad_dzialka.dxf` → Obrys 1 | 916,00 m², układ lokalny (bez mapy) |
| 6 | Krok 1: kliknij inną krawędź na rysunku | zmienia się front i obszar zabudowy w kroku 3 |
| 7 | Krok 2: „przykładowa decyzja WZ” → „Przyjmij wszystkie pewne” | tabela wypełniona, status „z dokumentu”, źródło z numerem strony |
| 8 | Krok 2: popraw wartość ręcznie, zaznacz „nie określa” | status „wpisany” / „plan nie określa”, analiza przelicza się |
| 9 | Krok 3: wpisz odsunięcie 3 przy jednej krawędzi | obszar zabudowy zmienia się na rysunku |
| 10 | Krok 4: Sprawdź MPZP, Pobierz wysokości | wynik z KIMPZP i NMT (wymaga internetu) |
| 11 | Krok 4: włącz warstwy ortofoto, KIUT | warstwy GUGiK na mapie |
| 12 | Krok 5: zmień status punktu, dopisz uwagę | ocena ogólna się zmienia |
| 13 | Krok 6: odpowiedz na pytania, uzupełnij pola, pobierz DOCX | wniosek otwiera się w Wordzie / LibreOffice |
| 14 | Krok 7: pobierz PDF, XLSX, DXF, JSON | pliki otwierają się; DXF w ArchiCAD/AutoCAD w metrach |
| 15 | Odśwież stronę (F5) | projekt zostaje |
| 16 | Zapisz → Nowy → Otwórz zapisany JSON | projekt wraca w całości |
| 17 | `python narzedzia/wczytaj_pdf.py data/test/` | lista wskaźników z obu plików |

## Czego nie dało się sprawdzić w środowisku, w którym powstał kod

Środowisko nie miało dostępu do usług GUGiK ani do CDN z biblioteką Leaflet. Dlatego **testy 3, 4, 10, 11 trzeba wykonać ręcznie** przy pierwszym uruchomieniu:

- format odpowiedzi ULDK nie jest w pełni opisany w dokumentacji – parser jest tolerancyjny i sam poprawia kolejność osi, ale sprawdź powierzchnię działki z ULDK z wypisem / Geoportalem,
- usługa NMT `GetHbyXY`: jeśli wysokości wychodzą puste, zmień `NMT_KOLEJNOSC_XY_GEODEZYJNA` w `chlonnosc/konfiguracja.py`,
- nazwy warstw WMS: gdy warstwa się nie wyświetla, adres `/api/wms_warstwy?klucz=kieg` pokazuje warstwy z GetCapabilities – popraw `warstwy` w `konfiguracja.py`.

Kod mapy sprawdzono z zastępczą wersją Leaflet (wywołania, brak błędów JS); interfejs, obliczenia, PDF, DXF i eksporty – w pełni (Playwright + Chrome).
