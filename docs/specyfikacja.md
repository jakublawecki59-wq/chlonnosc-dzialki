# Specyfikacja – skrót

Pełna specyfikacja (analiza rynku, parametry, moduł WZ, checklista, diagramy) jest w dokumencie zespołu „Chłonność działki – specyfikacja projektu”. Tu skrót decyzji, które wpływają na kod.

## Decyzje

- Wersja 1.0: lokalny serwer Pythona (`serwer.py`) + interfejs w przeglądarce, bez modelu językowego (szczegóły: `docs/DECYZJE.md`).
- Wskaźniki z MPZP/WZ: propozycje z PDF (reguły, cytat, strona) zatwierdzane przez użytkownika albo wpisywane ręcznie, zawsze ze źródłem.
- Granica działki z ULDK (numer, identyfikator, kliknięcie na mapie) lub z pliku DXF.
- Wersja demo: jedna działka, zabudowa jednorodzinna.
- Przypadek testowy: obręb Tomiczki (gm. Stęszew). Działki nr 610 ULDK w tym obrębie nie zna (23.12.2026) – do testów na żywo używamy działki 53/2 (i 53/2 + 52/7 jako działki scalonej).

## Do rozstrzygnięcia (ankieta zespołu)

- jedna działka czy kilka łączonych,
- stałe czy edytowalne współczynniki szacunkowe (w 0.1 edytowalne, z wartościami domyślnymi),
- GitHub Pages czy lokalny serwer.

## Wzory (wersja 1.0)

| Wynik | Wzór |
| --- | --- |
| maks. powierzchnia zabudowy | min(A × %zabudowy, obszar dopuszczalnej zabudowy po odsunięciach, A × (1 − %PBC)) |
| maks. powierzchnia całkowita | min(A × intensywność maks., pow. zabudowy × liczba kondygnacji) – kondygnacje z planu, z założeń albo ⌊wysokość / 3 m⌋ |
| min. PBC | A × %PBC |
| bilans terenu | A − pow. zabudowy − PBC |
| PUM | pow. całkowita × współczynnik PUM |
| liczba mieszkań | ⌊PUM / średnia wielkość mieszkania⌋ |
| miejsca postojowe | ⌈liczba mieszkań × wskaźnik⌉ |

A – powierzchnia działki (ULDK lub DXF). Obszar dopuszczalnej zabudowy: działka pomniejszona o linię zabudowy od frontu i odsunięcia od pozostałych granic.

## Moduł WZ

Od 1 września 2026 r. decyzję o WZ na nowy wniosek wydaje się tylko w gminie z planem ogólnym (art. 59 ust. 3 ustawy z 7.07.2023 r., Dz.U. 2023 poz. 1688, w brzmieniu Dz.U. 2026 poz. 781), a dla nowej zabudowy działka musi leżeć w obszarze uzupełnienia zabudowy (art. 61 ust. 1 pkt 1a u.p.z.p., t.j. Dz.U. 2026 poz. 538). Sprawdzone w ISAP 23.12.2026. Moduł najpierw sprawdza te warunki, potem tworzy szkic wniosku na wzorze z Dz.U. 2024 poz. 351.
