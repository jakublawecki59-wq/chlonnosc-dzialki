# Dane testowe (wyłącznie fikcyjne)

Wszystkie pliki (poza `przyklad_dzialka.dxf`, zapisanym ręcznie) tworzy skrypt `python narzedzia/generuj_dane_testowe.py`. Dokumenty są oznaczone „PRZYKŁAD – DOKUMENT FIKCYJNY” i nie dotyczą żadnej rzeczywistej sprawy.

| Plik | Co sprawdza |
| --- | --- |
| `decyzja_wz_przyklad.pdf` | decyzja WZ (2 strony) – te same wartości co w projekcie „Przykład” |
| `decyzja_wz_realistyczna.pdf` | sformułowania jak w prawdziwych decyzjach („powierzchni nowej zabudowy”, „min. 0,05, maks. 0,6”, „liczba kondygnacji: 2”, kondygnacja podziemna) |
| `mpzp_przyklad.pdf` | fragment uchwały MPZP (teren 3MN) |
| `skan_bez_tekstu.pdf` | sam obraz strony – komunikat o OCR |
| `przyklad_dzialka.dxf` | układ lokalny, polilinie, 5 wierzchołków, **916,00 m²**; warstwy `DZIALKA_GRANICA`, `BUDYNKI_ISTN`, `LINIA_ZABUDOWY`, `SIEC_WOD` |
| `dzialka_z_linii_1992.dxf` | ta sama działka z osobnych linii (LINE) w PUWG 1992, położenie fikcyjne koło Stęszewa |
| `dzialka_2000_osie_xy.dxf` | ta sama działka w PUWG 2000 strefa 6, zapis geodezyjny (X = północ) – program zamienia osie; 916,76 m² (inna skala odwzorowania) |

Kontrola ręczna powierzchni (wzór Gaussa) dla wierzchołków (0,0), (32,0), (32,28), (4,30), (0,22): **916,00 m²**.

Prawdziwe odpowiedzi usług GUGiK użyte w testach (dane publiczne) są w `tests/dane/`. Dokumenty klientów trzymaj w `data/private/` – folder jest ignorowany przez git.
