# Chłonność działki

Narzędzie dla architekta do wstępnej analizy działki. Pobiera granicę z ewidencji GUGiK (albo z pliku DXF), odczytuje wskaźniki z PDF decyzji WZ lub uchwały MPZP, liczy chłonność terenu, prowadzi przez checklistę końcową i przygotowuje **kartę działki (PDF)** oraz **szkic wniosku o warunki zabudowy (DOCX)**.

Projekt zespołowy na zajęcia **AI non domain-based tools**, Politechnika Poznańska. Kod powstał metodą vibe-codingu, ale **gotowa aplikacja nie używa żadnego modelu językowego** – wartości z dokumentów rozpoznają reguły (wyrażenia regularne), a każdą z nich zatwierdza architekt.

> Wyniki są szacunkiem do weryfikacji przez projektanta, nie interpretacją prawną planu ani poradą prawną.

## Uruchomienie (3 kroki)

1. Zainstaluj **Python 3.10–3.13** z [python.org](https://www.python.org/downloads/) (Windows: zaznacz „Add python.exe to PATH”).
2. Pobierz repozytorium (`git clone …` albo *Code → Download ZIP*) i rozpakuj.
3. Uruchom:
   - **Windows:** dwuklik `start.bat`
   - **macOS / Linux:** `./start.sh`

Za pierwszym razem skrypt tworzy środowisko `.venv` i instaluje biblioteki (ok. 1 min, potrzebny internet). Potem aplikacja otwiera się w przeglądarce pod adresem `http://localhost:8765`. Zatrzymanie: zamknij okno terminala albo Ctrl+C.

Ręcznie: `pip install -r requirements.txt`, potem `python serwer.py` (opcje: `--port 9000`, `--bez-przegladarki`).

Na start kliknij **Przykład** – wczyta się fikcyjna działka z kompletem danych, bez internetu.

## Co potrafi

| Krok | Funkcje |
| --- | --- |
| 1. Działka | wyszukiwanie w ULDK (obręb + numer, identyfikator, kilka działek naraz), kliknięcie na mapie, import DXF (LWPOLYLINE/POLYLINE/LINE, rozpoznanie warstw i układu 1992/2000), wybór frontu działki |
| 2. Wskaźniki | odczyt PDF decyzji WZ / MPZP: propozycje z cytatem, stroną i pewnością → przyjmij / popraw / odrzuć; okno ręcznego wprowadzania z polem „źródło” i „plan nie określa”; założenia projektowe |
| 3. Analiza | maks. powierzchnia zabudowy i całkowita, min. PBC, bilans terenu, PUM, mieszkania, miejsca postojowe, **obszar dopuszczalnej zabudowy po odsunięciach**, parametr ograniczający, ostrzeżenia (np. za wąski front) |
| 4. Otoczenie | mapa z warstwami GUGiK (ortofoto, działki KIEG, plany KIMPZP, uzbrojenie KIUT), orientacyjne sprawdzenie MPZP, wysokości narożników z NMT i spadek terenu |
| 5. Checklista | 17 punktów kontroli, część oceniana automatycznie, reszta z polem uwag |
| 6. Wniosek WZ | kwalifikacja ścieżki po zmianach od 1.09.2026 (plan ogólny, obszar uzupełnienia zabudowy), szkic wniosku DOCX według wzoru z Dz.U. 2024 poz. 351 |
| 7. Eksport | karta działki PDF, zestawienie XLSX, rysunek DXF (granica, obszar zabudowy, front), projekt JSON |

### Skrypt do PDF bez interfejsu

```
python narzedzia/wczytaj_pdf.py decyzja.pdf
python narzedzia/wczytaj_pdf.py folder_z_decyzjami/ --csv zestawienie.csv
python narzedzia/wczytaj_pdf.py decyzja.pdf --projekt moj_projekt.json
```

Wypisuje dane sprawy (znak, organ, działki, media, dostęp do drogi) i wskaźniki z cytatem i stroną. Opcja `--projekt` dopisuje je do pliku projektu, który otwierasz w aplikacji przyciskiem **Otwórz**.

## Struktura

```
serwer.py              lokalny serwer (biblioteka standardowa Pythona) + API
web/                   interfejs: index.html, styl.css, app.js
chlonnosc/             logika programu
  uklady.py            przeliczenia WGS84 ↔ PUWG 1992 / 2000 (bez pyproj)
  geometria.py         powierzchnia, krawędzie, obszar zabudowy, WKT
  gugik.py             ULDK, WMS (KIEG, KIMPZP, KIUT, ortofoto), NMT – z pamięcią podręczną
  pdf_dokumenty.py     reguły odczytu decyzji WZ i uchwał MPZP
  dxf_io.py            odczyt i zapis DXF (bez ezdxf)
  obliczenia.py        wskaźniki i wyniki analizy
  checklista.py        checklista końcowa
  wz.py                kwalifikacja WZ i szkic wniosku DOCX
  eksport.py           karta PDF, XLSX, DXF, JSON
  demo.py              projekt przykładowy (fikcyjny)
narzedzia/             wczytaj_pdf.py, generuj_dane_testowe.py
tests/                 testy pytest (python -m pytest -q)
data/test/             dane testowe – wyłącznie fikcyjne
docs/                  UML, rozeznanie, biblioteki, decyzje, instrukcja testów
.claude/skills/        skill „interfejs-aplikacji” dla Claude Code
prompts/               dziennik promptów (metodologia vibe-codingu)
```

Dokumentacja: [UML](docs/UML.md) · [rozeznanie](docs/rozeznanie.md) · [biblioteki](docs/biblioteki.md) · [decyzje](docs/DECYZJE.md) · [instrukcja testów](docs/INSTRUKCJA_TESTOW.md) · [do poprawy](docs/DO_POPRAWY.md)

## Zespół

| Osoba  | Rola |
| ------ | ---- |
| Kuba   | vibe-coding i praca z LLM, repozytorium |
| Kacper | logika i obliczenia |
| Oscar  | UI/UX, testy, prezentacja |

## Zasady pracy

- każde zadanie i błąd jako Issue, praca na gałęziach, scalanie przez Pull Request sprawdzony przez inną osobę,
- prompty, z których powstał kod, zapisujemy w `prompts/`,
- **nie wrzucamy map ani dokumentów klientów** – tylko dane testowe i publiczne (`data/private/` jest ignorowany przez git).

## Źródła danych

Usługi Głównego Urzędu Geodezji i Kartografii: ULDK (uldk.gugik.gov.pl), Krajowa Integracja Ewidencji Gruntów, Krajowa Integracja MPZP, Krajowa Integracja Uzbrojenia Terenu, ortofotomapa i NMT (geoportal.gov.pl). Podkład OpenStreetMap. Czcionka DejaVu Sans (licencja w `fonts/`).
