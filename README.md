# Chłonność działki

**Wstępna analiza działki budowlanej w Polsce – dla architekta, bez programowania.**

Program odpowiada na trzy pytania, które padają na początku każdego projektu:

1. **Ile można tu zbudować?** – maksymalna powierzchnia zabudowy i całkowita, PUM, liczba mieszkań, miejsca postojowe.
2. **Co to ogranicza?** – wskaźnik z planu, intensywność, powierzchnia biologicznie czynna (PBC) czy po prostu kształt działki i odsunięcia od granic.
3. **Co jeszcze trzeba sprawdzić?** – checklista: droga, media, grunty rolne, ochrona konserwatorska, księga wieczysta…

Na końcu dostajesz **kartę działki w PDF** (rysunek z obszarem zabudowy, wyniki, wskaźniki ze źródłami, checklista) oraz **szkic wniosku o warunki zabudowy** w Wordzie.

> Projekt zespołowy na przedmiot **„AI non domain-based tools”**, Politechnika Poznańska.
> Kod powstał metodą vibe-codingu (z pomocą modelu językowego), ale **gotowy program nie używa żadnego modelu AI**: wartości z dokumentów rozpoznają reguły (wyrażenia regularne), a **każdą wartość zatwierdzasz sam**.
>
> Wyniki to szacunek do weryfikacji przez projektanta – nie interpretacja prawna planu ani porada prawna.

---

## Instalacja w 3 krokach

1. **Zainstaluj Pythona 3.12** ze strony [python.org/downloads](https://www.python.org/downloads/) (obsługiwane 3.10–3.13; testy sprawdzono na 3.10, 3.12 i 3.13).
   W instalatorze na Windows zaznacz **„Add python.exe to PATH”**.
2. **Pobierz program**: na GitHubie *Code → Download ZIP* i rozpakuj (albo `git clone`).
3. **Uruchom**:
   - **Windows** – kliknij dwa razy `start.bat`,
   - **macOS / Linux** – w terminalu w folderze programu: `./start.sh`.

Za pierwszym razem skrypt przygotuje środowisko i pobierze biblioteki (1–2 minuty, potrzebny internet). Potem przeglądarka sama otworzy adres **http://localhost:8765**. Zatrzymanie programu: zamknij czarne okno (albo Ctrl+C).

**Na start kliknij „Przykład”** (prawy górny róg) – wczyta się fikcyjna działka z kompletem danych. Działa bez internetu.

<details>
<summary>Coś nie działa przy uruchamianiu?</summary>

| Komunikat | Co zrobić |
| --- | --- |
| „Nie znaleziono Pythona w wersji 3.10–3.13” | zainstaluj Pythona 3.12 i zaznacz „Add python.exe to PATH”. Python 3.14+ jest pomijany, bo nie wszystkie biblioteki mają już dla niego gotowe paczki |
| „Instalacja bibliotek nie powiodła się” | sprawdź internet i uruchom `start.bat` jeszcze raz |
| przeglądarka się nie otworzyła | wpisz ręcznie adres pokazany w czarnym oknie (zwykle `http://localhost:8765`) |
| chcesz zacząć instalację od zera | usuń folder `.venv` i uruchom `start.bat` ponownie |

Ręcznie (dla zaawansowanych): `pip install -r requirements.txt`, potem `python serwer.py` (opcje: `--port 9000`, `--bez-przegladarki`).
</details>

---

## Jak się z tego korzysta – 7 kroków

![Krok 3 – analiza chłonności przykładowej działki](docs/zrzuty/05_analiza.png)

Kroki są na liście po lewej (na telefonie – na górze). Kropka przy kroku: zielona = gotowe, pomarańczowa = do sprawdzenia, czerwona = ryzyko.

| Krok | Co robisz | Co dostajesz |
| --- | --- | --- |
| **1. Działka** | wpisz obręb i numer (np. `Tomiczki 53/2`) albo identyfikator, kliknij działkę na mapie, albo wczytaj DXF od geodety. **Inwestor ma kilka działek?** Kliknij „＋ Dołącz sąsiednią działkę” i wskaż kolejną (wyszukaj albo kliknij na mapie) – program połączy je w jeden teren inwestycji; każdą można potem usunąć z listy | granica, powierzchnia, wymiary. **Kliknij krawędź od strony drogi** – to front działki |
| **2. Wskaźniki** | wczytaj PDF decyzji WZ lub uchwały MPZP. Przy każdej propozycji: **Przyjmij / popraw wartość / Odrzuć**, albo „Przyjmij wszystkie pewne”. Możesz też wszystko wpisać ręcznie, ze źródłem, albo zaznaczyć „plan nie określa” | wskaźniki z cytatem i numerem strony |
| **3. Analiza** | sprawdź wyniki, zmień odsunięcie dowolnej krawędzi | kafle z wynikami, **parametr ograniczający**, rysunek z obszarem dopuszczalnej zabudowy, podziałką i strzałką północy, ostrzeżenia (np. za wąski front na wymaganą elewację) |
| **4. Otoczenie** | mapa z warstwami GUGiK: ortofotomapa, działki, plany miejscowe, uzbrojenie; „Sprawdź MPZP”, „Pobierz wysokości” | czy jest plan miejscowy (orientacyjnie), wysokości narożników i spadek terenu |
| **5. Checklista** | 17 punktów: część ocenia program, resztę ustawiasz sam i dopisujesz uwagi | ocena: OK / do sprawdzenia / ryzyko |
| **6. Wniosek WZ** | odpowiedz na pytania kwalifikujące (stan prawny od 1.09.2026), uzupełnij opis zamierzenia | czy WZ jest możliwa i na jakiej podstawie + **szkic wniosku DOCX** |
| **7. Eksport** | jeden klik | **karta działki PDF**, zestawienie **XLSX**, rysunek **DXF** (do ArchiCADa/AutoCADa), projekt **JSON** |

Nic nie ginie: projekt zapisuje się w przeglądarce po każdej zmianie. „Zapisz” pobiera plik projektu, „Otwórz” wczytuje go z powrotem (np. u kolegi z zespołu).

### Co działa bez internetu
Przykład, obliczenia, rysunek działki, odczyt PDF i DXF, checklista, wniosek WZ i wszystkie eksporty. Internet jest potrzebny tylko do: wyszukiwania działki w ULDK, podkładów mapy, sprawdzenia MPZP i wysokości terenu. Pobrane dane program pamięta (folder `cache/`), więc druga prezentacja tej samej działki działa szybciej.

### Odczyt PDF bez interfejsu (konsola)

```
python narzedzia/wczytaj_pdf.py decyzja.pdf
python narzedzia/wczytaj_pdf.py folder_z_decyzjami/ --csv zestawienie.csv
python narzedzia/wczytaj_pdf.py decyzja.pdf --json wynik.json
python narzedzia/wczytaj_pdf.py decyzja.pdf --projekt moj_projekt.json
```

`--projekt` dopisuje wartości do pliku projektu jako **propozycje** – po otwarciu w aplikacji zatwierdzasz każdą przyciskiem „Zatwierdź” (dopiero wtedy wchodzi do obliczeń). Wartości już zatwierdzone nie są nadpisywane.

---

## Skąd są dane

| Dane | Źródło |
| --- | --- |
| granica działki, obręb, gmina | [ULDK GUGiK](https://uldk.gugik.gov.pl) – Usługa Lokalizacji Działek Katastralnych |
| podkład działek i budynków | Krajowa Integracja Ewidencji Gruntów (KIEG), WMS |
| plany miejscowe | Krajowa Integracja Miejscowych Planów Zagospodarowania Przestrzennego (KIMPZP), WMS + GetFeatureInfo |
| sieci uzbrojenia | Krajowa Integracja Uzbrojenia Terenu (KIUT), WMS |
| zdjęcie lotnicze | Ortofotomapa GUGiK, WMS |
| wysokości terenu | NMT GUGiK (`services.gugik.gov.pl/nmt`) |
| podkład mapy | © OpenStreetMap |
| przepisy WZ | u.p.z.p. (t.j. Dz.U. 2026 poz. 538), ustawa z 7.07.2023 (Dz.U. 2023 poz. 1688) zm. Dz.U. 2026 poz. 781, wzór wniosku Dz.U. 2024 poz. 351 – szczegóły w `chlonnosc/wz.py` |

W repozytorium są **wyłącznie dane fikcyjne** (`data/test/`) i publiczne. Dokumenty klientów trzymaj w `data/private/` – ten folder nie trafia do gita.

---

## Dla zespołu i dla ciekawych

```
start.bat / start.sh   uruchomienie (wybiera Pythona 3.10–3.13, tworzy .venv)
serwer.py              lokalny serwer (biblioteka standardowa Pythona) + API
web/                   interfejs: index.html, styl.css, app.js, vendor/leaflet (mapa offline)
chlonnosc/             logika programu
  uklady.py            przeliczenia WGS84 ↔ PUWG 1992 / 2000 (bez pyproj)
  geometria.py         powierzchnia, krawędzie, obszar zabudowy, kontrola granicy
  gugik.py             ULDK, WMS (KIEG, KIMPZP, KIUT, ortofoto), NMT – z pamięcią podręczną
  pdf_dokumenty.py     reguły odczytu decyzji WZ i uchwał MPZP
  dxf_io.py            odczyt (polilinie, linie) i zapis DXF
  obliczenia.py        wskaźniki i wyniki analizy
  checklista.py        checklista końcowa
  wz.py                kwalifikacja WZ i szkic wniosku DOCX (z podstawą prawną)
  eksport.py           karta PDF, XLSX, DXF, JSON
  demo.py              projekt przykładowy (fikcyjny)
narzedzia/             wczytaj_pdf.py (konsola), generuj_dane_testowe.py, test_przegladarki.py (Playwright)
tests/                 testy pytest + zapisane prawdziwe odpowiedzi GUGiK (tests/dane)
data/test/             dane testowe – wyłącznie fikcyjne
docs/                  UML, rozeznanie, biblioteki, decyzje, instrukcja testów, do poprawy
.claude/skills/        skill „interfejs-aplikacji” (zasady wyglądu dla Claude Code)
prompts/               dziennik promptów (metodologia vibe-codingu)
```

Testy: `.venv\Scripts\python -m pytest -q` (Windows) albo `.venv/bin/python -m pytest -q`. Testy z internetem: ustaw zmienną `GUGIK_NA_ZYWO=1`. Test w przeglądarce: `narzedzia/test_przegladarki.py` (opis w [instrukcji testów](docs/INSTRUKCJA_TESTOW.md)). Zrzuty ekranu: `docs/zrzuty/`.

Dokumentacja: [UML](docs/UML.md) · [rozeznanie](docs/rozeznanie.md) · [biblioteki](docs/biblioteki.md) · [decyzje](docs/DECYZJE.md) · [instrukcja testów](docs/INSTRUKCJA_TESTOW.md) · [do poprawy](docs/DO_POPRAWY.md) · [zasady dla Claude Code](CLAUDE.md)

## Zespół

| Osoba  | Rola |
| ------ | ---- |
| Kuba   | vibe-coding i praca z LLM, repozytorium |
| Kacper | logika i obliczenia |
| Oscar  | UI/UX, testy, prezentacja |

Zasady pracy: każde zadanie i błąd jako Issue, praca na gałęziach, scalanie przez Pull Request sprawdzony przez inną osobę; prompty zapisujemy w `prompts/`; **nie wrzucamy map ani dokumentów klientów**.

## Licencje elementów zewnętrznych

Leaflet 1.9.4 – BSD-2 (`web/vendor/leaflet/LICENSE`), czcionka DejaVu Sans – licencja w `fonts/`, podkład © OpenStreetMap, dane © GUGiK.
