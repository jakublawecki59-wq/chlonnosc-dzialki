# Decyzje projektowe

| Nr | Decyzja | Dlaczego | Alternatywa odrzucona |
| --- | --- | --- | --- |
| D1 | Brak LLM w działającej aplikacji | wymóg zespołu; wynik musi być powtarzalny i sprawdzalny | odczyt PDF przez model językowy |
| D2 | Odczyt PDF regułami + zatwierdzenie przez użytkownika | każda wartość ma cytat i stronę; nic nie trafia do obliczeń bez akcji architekta | automatyczne wpisywanie wartości |
| D3 | Serwer z biblioteki standardowej (`http.server`) + strona HTML/JS | zero dodatkowych zależności dla interfejsu, łatwe testy, działa offline | Streamlit (przeładowuje stronę przy każdej zmianie, trudniej o mapę z klikaniem i własny układ), Flask/FastAPI (kolejne zależności) |
| D4 | Własne przeliczenia układów (Gauss–Krüger, GRS80) | pyproj bywa trudny w instalacji na Windows; sprawdzone na PKiN (błąd < 2 m) i w obie strony (1e-7°) | pyproj |
| D5 | Własny odczyt/zapis DXF | potrzebne tylko polilinie, linie i teksty; DXF R12 otwiera każdy CAD | ezdxf (można dodać później) |
| D6 | shapely opcjonalnie | dokładny obszar zabudowy dla działek wklęsłych; bez niej: przycinanie półpłaszczyznami (wypukłe – dokładnie) lub siatka (wklęsłe – ±krok siatki) | wymaganie shapely |
| D7 | Pamięć podręczna odpowiedzi GUGiK (`cache/`, 30 dni) | usługi bywają wolne; prezentacja działa po jednym pobraniu | brak pamięci |
| D8 | Wniosek WZ jako szkic DOCX z banerem „SZKIC POMOCNICZY” | prawo zmieniło się 1.09.2026; użytkownik musi sprawdzić aktualny wzór; dane osobowe wpisuje sam | wypełnianie oficjalnego formularza PDF |
| D9 | Stan projektu w przeglądarce (localStorage) + plik JSON | nic nie ginie po odświeżeniu; projekt można przekazać w zespole | baza danych |
| D10 | Dane testowe wyłącznie fikcyjne, generowane skryptem | ochrona danych klientów i praw autorskich | kopie prawdziwych decyzji |
| D11 | Leaflet w repozytorium (`web/vendor/`) zamiast z CDN | twarda zasada: wszystko poza danymi GUGiK działa offline; bez CDN nie ma ryzyka, że mapa zniknie na prezentacji | wczytywanie z unpkg |
| D12 | Błędne odpowiedzi usług nie trafiają do pamięci podręcznej | serwer powiatu bywa chwilowo niedostępny; zapamiętany błąd blokowałby działkę na 30 dni | zapis każdej odpowiedzi |
| D13 | Propozycja „zaproponowana” nie wchodzi do obliczeń | zasada: każdą wartość zatwierdza użytkownik – także wartości dopisane narzędziem konsolowym | liczenie od razu po odczycie |
| D14 | Kwalifikacja WZ oparta na tekście ustawy z ISAP (art. 61 u.p.z.p., art. 59 ustawy z 7.07.2023, Dz.U. 2026 poz. 781) | poradniki internetowe podawały sprzeczne informacje; przepis jest źródłem pierwotnym | opieranie się na artykułach z sieci |
| D15 | Test przypadku „działka 610, Tomiczki” zamieniony na 53/2 w tym samym obrębie | ULDK nie zna działki 610 w obrębie Tomiczki (302114_5.0017), stan 23.12.2026; 53/2 istnieje i daje pełny test usług | test na nieistniejącej działce |
| D16 | start.bat wybiera Pythona 3.13→3.10 (także po pełnych ścieżkach), a nie „py -3” | na komputerze zespołu domyślnym Pythonem był 3.15 – poza obsługiwanym zakresem | „py -3” / „python” |
| D18 | Łączenie działek przez ULDK GetAggregateArea, tylko dla działek z ewidencji; scalenie działek niesąsiadujących jest odrzucane | inwestor często ma kilka działek, ale wynik musi być jednym spójnym terenem – inaczej obszar zabudowy i wskaźniki nie mają sensu | łączenie dowolnych obrysów (także DXF) po stronie programu |
| D17 | Liczba kondygnacji: plan → założenie użytkownika → szacunek z wysokości (3 m/kondygnację), zawsze z opisem źródła | decyzje WZ często podają tylko wysokość; bez kondygnacji nie da się policzyć pow. całkowitej | brak wyniku |
