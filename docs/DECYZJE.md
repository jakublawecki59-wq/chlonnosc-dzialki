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
