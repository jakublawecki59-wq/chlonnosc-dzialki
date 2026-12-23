---
name: interfejs-aplikacji
description: Zasady i procedura dopracowania interfejsu aplikacji Chłonność działki (web/index.html, web/styl.css, web/app.js). Użyj przy każdej zmianie wyglądu, nowym kroku, formularzu, tabeli lub komunikacie w interfejsie.
---

# Interfejs aplikacji „Chłonność działki”

Aplikacja to lokalna strona (`web/`) obsługiwana przez `serwer.py`. Bez frameworków: czysty HTML, CSS i JavaScript, Leaflet 1.9.4 z lokalnej kopii `web/vendor/leaflet/` tylko do mapy (nie dodawaj zasobów z CDN – strona musi ładować się offline). Każda zmiana interfejsu ma zachować poniższe zasady.

## Dla kogo projektujemy

Architekt lub student architektury, który zna MPZP i WZ, ale nie jest programistą. Pracuje na laptopie, często z PDF decyzji obok. Ma szybko zobaczyć: **ile można zbudować, co to ogranicza i co trzeba jeszcze sprawdzić**.

## Zasady

1. **Język polski, słownictwo z planowania.** „Powierzchnia biologicznie czynna”, „linia zabudowy”, „intensywność zabudowy” – tak jak w ustawie i planach. Bez anglicyzmów („upload”, „submit”). Przyciski to czasowniki: „Wczytaj”, „Przyjmij”, „Pobierz”.
2. **Kolejność kroków = kolejność pracy architekta:** działka → wskaźniki → analiza → otoczenie → checklista → wniosek WZ → eksport. Nowe funkcje wstawiaj do istniejącego kroku, zanim dodasz nowy.
3. **Każda liczba z dokumentu ma źródło.** Wartość bez źródła dostaje znacznik „brak źródła” (pomarańczowy). Nigdy nie wpisuj wartości do tabeli wskaźników bez akcji użytkownika – propozycje z PDF są tylko propozycjami.
4. **Jeden kolor = jedno znaczenie:**
   - `--akcent` (granat) – nawigacja i przyciski,
   - `--akcent-2` (pomarańcz) – obszar zabudowy i najważniejsze wyniki,
   - `--info` (niebieski) – front działki i informacje,
   - `--ok` / `--uwaga` / `--ryzyko` – wyłącznie statusy (checklista, kropki kroków).
   Nie dodawaj nowych kolorów – używaj zmiennych z `:root` w `styl.css`.
5. **Liczby:** format polski (`toLocaleString("pl-PL")`, przecinek dziesiętny, spacja tysięcy), jednostka zawsze obok, wyrównanie do prawej w tabelach (`td.liczba`), `font-variant-numeric: tabular-nums`. Pola liczbowe przyjmują przecinek i kropkę.
6. **Błędy po ludzku.** Komunikat mówi, co zrobić: „PDF nie zawiera warstwy tekstowej (to skan). Przepisz wartości ręcznie…”, a nie „Error 400”. Błędy z serwera trafiają do `toast(…, "blad")`. Pusty stan każdej sekcji ma podpowiedź, co zrobić dalej.
7. **Nic nie ginie.** Stan projektu zapisuje się w `localStorage` po każdej zmianie (`zmiana()`), a „Zapisz” daje plik JSON. Przerysowanie sekcji nie może nadpisać pola, w którym użytkownik właśnie pisze (sprawdzaj `document.activeElement`).
8. **Działa bez internetu.** Brak GUGiK nie może psuć reszty – mapa pokazuje szare tło, a obliczenia, PDF, DXF i eksport działają dalej. Nowe biblioteki JS/CSS kopiuj do `web/vendor/` razem z licencją.
9. **Dostępność:** etykiety przy polach (`label.pole`), widoczny fokus, kontrast min. 4.5:1, elementy klikalne ≥ 32 px wysokości, `aria-live` dla komunikatów.
10. **Prosto.** Karta (`.karta`) = jedna myśl. Maks. dwie kolumny (`.siatka-2`), na wąskim ekranie jedna. Bez animacji dłuższych niż 0,2 s.
11. **Ukrywanie elementów** atrybutem `hidden` (globalna reguła `[hidden] { display: none !important; }` w `styl.css` – bez niej klasy typu `.przycisk` go nadpisują).
12. **Rysunek działki** zawsze z podziałką (długość 1/2/5/10/20/50… m dobierana do skali) i strzałką północy; oś N do góry.

## Procedura zmiany interfejsu

1. Przeczytaj `web/index.html` (struktura kroków), `web/styl.css` (zmienne i komponenty) i fragment `web/app.js` z funkcją `rysuj…` danego kroku.
2. Wprowadź zmianę, korzystając z istniejących klas: `.karta`, `.naglowek-karty`, `.siatka-2`, `.siatka-4`, `.tabela`, `.znacznik`, `.alert`, `.przycisk` (`.cichy`, `.glowny`, `.maly`), `.kafel`, `label.pole`.
3. Teksty z danych zawsze przez `esc()` przed wstawieniem do `innerHTML`.
4. Uruchom `python serwer.py --bez-przegladarki` i przejdź wszystkie kroki z przyciskiem **Przykład** oraz z plikami z `data/test/`.
5. Zrób zrzuty ekranu w szerokości 1400 px i 390 px (np. Playwright) i obejrzyj je: brak nachodzących elementów, czytelne liczby, brak poziomego przewijania strony (`document.documentElement.scrollWidth` ≤ szerokość okna). Tabele szersze niż ekran telefonu zamieniaj na układ kart w `@media (max-width: 640px)` (wzór: `#tabela-wsk`).
5a. Powtórz przejście z zablokowanym internetem (Playwright: `context.route("**/*", …)` przepuszcza tylko `localhost`) – strona, przykład, PDF i eksport muszą działać.
6. Sprawdź konsolę przeglądarki – zero błędów JavaScript (dopuszczalne: błędy pobierania kafelków mapy offline oraz kod 502 przy celowo nieznalezionej działce).
7. Uruchom `python -m pytest -q` – testy API muszą przejść.
8. Dopisz zmianę do `docs/DO_POPRAWY.md` (jeśli coś zostało) i wpis w `prompts/`.

## Pomysły na dalsze dopracowanie (kolejność wg wartości dla użytkownika)

- tryb ciemny przez `prefers-color-scheme` (tylko zmienne w `:root`),
- przeciąganie wierzchołków działki na rysunku SVG (korekta granicy z DXF),
- podgląd strony PDF z podświetlonym cytatem obok propozycji,
- skróty klawiszowe: Alt+1…7 – kroki, Ctrl+S – zapis projektu,
- porównanie dwóch wariantów założeń (np. dom jednorodzinny vs bliźniak) obok siebie.
