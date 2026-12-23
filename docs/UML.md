# Model UML programu „Chłonność działki”

Diagramy są zapisane w Mermaid, więc GitHub wyświetla je bezpośrednio na tej stronie (edycja: mermaid.live).

Spis:

1. Przypadki użycia
2. Główny przepływ pracy (diagram aktywności)
3. Kwalifikacja WZ (diagram aktywności)
4. Architektura (diagram komponentów)
5. Model danych (diagram klas)
6. Wyszukanie działki w ULDK (diagram sekwencji)
7. Import PDF z decyzją WZ lub MPZP (diagram sekwencji)
8. Cykl życia wskaźnika (diagram stanów)
9. Eksport karty działki (diagram sekwencji)

---

## 1. Przypadki użycia

Aktorzy: **architekt** (główny użytkownik), **klient / inwestor** (odbiorca karty działki), **usługi GUGiK** (system zewnętrzny).

```mermaid
flowchart LR
    A([Architekt])
    K([Klient / inwestor])
    G[[Usługi GUGiK<br/>ULDK, KIEG, KIMPZP, KIUT, NMT, ortofoto]]

    subgraph S["Aplikacja: Chłonność działki"]
        UC1(Znajdź działkę po numerze lub identyfikatorze)
        UC1b(Połącz kilka sąsiednich działek w teren inwestycji)
        UC2(Wskaż działkę na mapie)
        UC3(Wczytaj mapę DXF od geodety)
        UC4(Wczytaj PDF decyzji WZ lub uchwały MPZP)
        UC5(Zatwierdź lub popraw wskaźniki)
        UC6(Oblicz chłonność i obszar zabudowy)
        UC7(Sprawdź otoczenie: MPZP, sieci, teren)
        UC8(Wypełnij checklistę końcową)
        UC9(Sprawdź możliwość uzyskania WZ)
        UC10(Przygotuj szkic wniosku o WZ)
        UC11(Eksportuj kartę działki PDF, XLSX, DXF)
        UC12(Zapisz i otwórz projekt)
    end

    A --> UC1b
    UC1b -. "extend" .-> UC1
    UC1b --> G
    A --> UC1 & UC2 & UC3 & UC4 & UC5 & UC6 & UC7 & UC8 & UC9 & UC11 & UC12
    UC4 -. "include" .-> UC5
    UC9 -. "extend" .-> UC10
    UC11 --> K
    UC1 --> G
    UC2 --> G
    UC7 --> G
```

## 2. Główny przepływ pracy

```mermaid
flowchart TD
    start((Start)) --> zrodlo{Skąd granica działki?}
    zrodlo -- numer / identyfikator --> uldk[Zapytanie do ULDK]
    zrodlo -- kliknięcie na mapie --> uldk
    zrodlo -- plik DXF --> dxf[Odczyt warstw DXF<br/>przypisanie znaczeń]
    zrodlo -- tryb demo --> demo[Działka przykładowa]
    uldk --> ok{Znaleziono?}
    ok -- nie --> blad[Komunikat + wpis ręczny / DXF] --> zrodlo
    ok -- tak --> geom
    dxf --> geom
    demo --> geom
    geom[Geometria działki<br/>powierzchnia, obwód, front] --> plan{Jest dokument planistyczny?}
    plan -- PDF --> pdf[Odczyt PDF<br/>propozycje wskaźników z cytatem i stroną]
    pdf --> zatw[Użytkownik zatwierdza / poprawia]
    plan -- ręcznie --> zatw
    zatw --> oblicz[Obliczenia chłonności<br/>obszar dopuszczalnej zabudowy]
    oblicz --> otocz[Otoczenie: MPZP, sieci, ortofoto, wysokości terenu]
    otocz --> check[Checklista końcowa<br/>auto + ręczne punkty]
    check --> mpzp{Działka ma MPZP?}
    mpzp -- nie --> wz[Kwalifikacja WZ i szkic wniosku]
    mpzp -- tak --> eksport
    wz --> eksport[Eksport: karta PDF, XLSX, DXF, DOCX, JSON]
    eksport --> stop((Koniec))
```

## 3. Kwalifikacja WZ

Stan prawny sprawdzony 23.12.2026 w tekstach z ISAP (szczegóły i cytowane przepisy w `chlonnosc/wz.py`):

- art. 59 ust. 3 ustawy z 7.07.2023 r. (Dz.U. 2023 poz. 1688) w brzmieniu nadanym przez Dz.U. 2026 poz. 781: decyzja WZ na wniosek złożony **od 1 września 2026 r.** jest możliwa, jeżeli w gminie wszedł w życie **plan ogólny**,
- art. 61 ust. 1 u.p.z.p. (t.j. Dz.U. 2026 poz. 538): warunki łączne – dobre sąsiedztwo (pkt 1), **obszar uzupełnienia zabudowy** (pkt 1a), dostęp do drogi (pkt 2), uzbrojenie (pkt 3), grunty rolne/leśne (pkt 4), przepisy odrębne (pkt 5),
- art. 61 ust. 1a: warunku pkt 1a nie stosuje się do odbudowy, rozbudowy, nadbudowy i zmiany zagospodarowania bez budowy obiektu.

```mermaid
flowchart TD
    q1{Obowiązuje MPZP?} -- tak --> r0[WZ niepotrzebne<br/>analiza wg MPZP]
    q1 -- nie wiem --> r9[Najpierw ustal, czy jest MPZP]
    q1 -- nie --> q0{Wniosek złożony<br/>przed 1.09.2026?}
    q0 -- tak --> q5
    q0 -- nie --> q2{W gminie obowiązuje<br/>plan ogólny?}
    q2 -- nie --> r1[Ryzyko: WZ nie zostanie wydana<br/>art. 59 ust. 3]
    q2 -- tak --> q4{Odbudowa, rozbudowa, nadbudowa<br/>lub zmiana bez budowy?}
    q4 -- tak --> q5
    q4 -- nie --> q3{Działka w obszarze<br/>uzupełnienia zabudowy?}
    q3 -- nie --> r2[Ryzyko: nowa zabudowa niemożliwa<br/>art. 61 ust. 1 pkt 1a]
    q3 -- tak --> q5{Dobre sąsiedztwo, droga publiczna,<br/>uzbrojenie, grunty bez zgody?}
    q5 -- któryś warunek NIE --> r5[Ryzyko: brak warunku koniecznego]
    q5 -- część nie wiadomo --> r3[Do wyjaśnienia przed wnioskiem]
    q5 -- wszystkie TAK --> r4[Szkic wniosku o WZ<br/>wzór Dz.U. 2024 poz. 351]
```

## 4. Architektura

Aplikacja działa lokalnie: serwer w Pythonie (biblioteka standardowa) obsługuje obliczenia, odczyt PDF i DXF, połączenia z GUGiK i generowanie plików. Interfejs to strona w przeglądarce. Model językowy **nie** jest częścią działającej aplikacji.

```mermaid
flowchart LR
    subgraph P["Przeglądarka"]
        UI[web/index.html<br/>kroki 1–7, mapa Leaflet z web/vendor]
    end
    subgraph S["Serwer lokalny Python  –  serwer.py"]
        API[API JSON]
        GEO[geometria.py<br/>powierzchnia, odsunięcia, układy współrzędnych]
        DXF[dxf_io.py<br/>odczyt i zapis DXF]
        PDF[pdf_dokumenty.py<br/>reguły dla WZ i MPZP]
        GUG[gugik.py<br/>ULDK, WMS, NMT, cache]
        OBL[obliczenia.py]
        CHK[checklista.py]
        WZM[wz.py<br/>kwalifikacja + wniosek DOCX]
        EXP[eksport.py<br/>PDF, XLSX, DXF, JSON]
    end
    subgraph Z["Usługi zewnętrzne"]
        ULDK[(ULDK)]
        WMS[(WMS: KIEG, KIMPZP,<br/>KIUT, ortofoto)]
        NMT[(NMT – wysokości)]
    end
    UI <-- HTTP JSON --> API
    API --> GEO & DXF & PDF & GUG & OBL & CHK & WZM & EXP
    OBL --> GEO
    GUG --> ULDK & WMS & NMT
    UI -. podkłady mapowe .-> WMS
```

## 5. Model danych

```mermaid
classDiagram
    class Projekt {
        +str nazwa
        +Dzialka dzialka
        +dict~str,Wskaznik~ wskazniki
        +Zalozenia zalozenia
        +dict checklista
        +DaneWZ wz
        +to_json()
        +from_json()
    }
    class Dzialka {
        +str teryt
        +str gmina
        +str obreb
        +str numer
        +list punkty_2180
        +int krawedz_frontu
        +powierzchnia()
        +obwod()
        +szerokosc_frontu()
    }
    class Wskaznik {
        +str klucz
        +float|str wartosc
        +str jednostka
        +str zrodlo
        +bool brak_w_planie
        +str status
    }
    class PropozycjaZPdf {
        +str klucz
        +str wartosc
        +int strona
        +str cytat
        +float pewnosc
    }
    class Zalozenia {
        +float wsp_pum
        +float sr_mieszkanie
        +float odsuniecie_boki
        +float odsuniecie_front
        +int kondygnacje_domyslne
        +dict odsuniecia_reczne
    }
    class WynikAnalizy {
        +float pow_dzialki
        +float max_zabudowa
        +float max_calkowita
        +float min_pbc
        +float bilans
        +float pum
        +int mieszkania
        +int miejsca_postojowe
        +str parametr_ograniczajacy
        +list obszar_zabudowy
        +float pow_obszaru_zabudowy
        +list ostrzezenia
    }
    class PunktChecklisty {
        +str id
        +str nazwa
        +str status
        +bool automatyczny
        +str uwagi
    }
    class DaneWZ {
        +bool mpzp
        +bool wniosek_przed
        +bool plan_ogolny
        +bool ouz
        +bool wyjatek
        +bool sasiedztwo
        +bool droga
        +bool media
        +bool grunty
        +kwalifikuj()
    }
    Projekt "1" *-- "1" Dzialka
    Projekt "1" *-- "many" Wskaznik
    Projekt "1" *-- "1" Zalozenia
    Projekt "1" *-- "1" DaneWZ
    Projekt ..> WynikAnalizy : oblicza
    Projekt "1" *-- "many" PunktChecklisty
    PropozycjaZPdf ..> Wskaznik : po zatwierdzeniu
```

## 6. Wyszukanie działki w ULDK

```mermaid
sequenceDiagram
    actor A as Architekt
    participant UI as Interfejs
    participant S as Serwer
    participant C as Cache
    participant U as ULDK GUGiK
    A->>UI: wpisuje „Tomiczki 53/2”, identyfikator albo kilka działek po przecinku
    UI->>S: GET /api/uldk?q=...
    S->>C: czy jest zapisana odpowiedź?
    alt w cache
        C-->>S: odpowiedź
    else brak
        S->>U: GetParcelByIdOrNr / GetParcelById (geom_wkt, teryt, voivodeship, county, commune, region, parcel)
        U-->>S: tekst: status (liczba wyników / -1) + rekordy rozdzielone „|”
        opt status -1 (nie znaleziono)
            S->>U: GetRegionByNameOrId – czy obręb istnieje?
            U-->>S: obręb znaleziony / nie
        end
        opt kilka działek
            S->>U: GetAggregateArea (identyfikatory, result=geom_wkt)
        end
        S->>C: zapisz tylko poprawną odpowiedź (błędy nie)
    end
    S->>S: parsowanie WKT, przeliczenie 2180 → WGS84
    alt jedna działka
        S-->>UI: geometria + opis
        UI-->>A: obrys na mapie, powierzchnia
    else kilka działek
        S-->>UI: lista do wyboru
    else błąd lub brak sieci
        S-->>UI: komunikat
        UI-->>A: propozycja: DXF lub tryb demo
    end
```

## 7. Import PDF z decyzją WZ lub MPZP

```mermaid
sequenceDiagram
    actor A as Architekt
    participant UI as Interfejs
    participant S as Serwer
    participant P as pdf_dokumenty.py
    A->>UI: przeciąga plik PDF
    UI->>S: POST /api/pdf (plik)
    S->>P: odczytaj_pdf(bajty)
    P->>P: tekst ze stron (pdfplumber, zapasowo pypdf)
    P->>P: rozpoznanie typu: decyzja WZ / uchwała MPZP
    P->>P: reguły: wskaźniki, linie zabudowy, dach, wysokości, media, droga
    P-->>S: propozycje z cytatem, stroną i pewnością
    S-->>UI: lista propozycji
    UI-->>A: tabela „przyjmij / popraw / odrzuć”
    A->>UI: zatwierdza
    UI->>UI: wskaźniki ze statusem „zatwierdzony”, źródło = plik + strona
```

## 8. Cykl życia wskaźnika

```mermaid
stateDiagram-v2
    [*] --> Pusty
    Pusty --> Zaproponowany: odczyt z PDF
    Pusty --> Wpisany: wpis ręczny
    Pusty --> BrakWPlanie: „plan nie określa”
    Zaproponowany --> Zatwierdzony: użytkownik przyjmuje
    Zaproponowany --> Wpisany: użytkownik poprawia
    Zaproponowany --> Pusty: odrzucony
    Wpisany --> Zatwierdzony: podano źródło
    Zatwierdzony --> Wpisany: zmiana wartości
    BrakWPlanie --> Wpisany
    Zatwierdzony --> [*]
```

Do obliczeń trafiają wskaźniki „wpisane” i „zatwierdzone”. „Zaproponowany” (np. z narzędzia `wczytaj_pdf.py --projekt`) **nie jest liczony**, dopóki użytkownik nie kliknie „Zatwierdź”. Checklista zaznacza ryzyko, gdy wskaźnik nie ma źródła.

## 9. Eksport karty działki

```mermaid
sequenceDiagram
    actor A as Architekt
    participant UI as Interfejs
    participant S as Serwer
    participant E as eksport.py
    A->>UI: „Pobierz kartę działki”
    UI->>S: POST /api/eksport/pdf (projekt JSON)
    S->>S: obliczenia + checklista + kwalifikacja WZ
    S->>E: karta_pdf(projekt, wynik)
    E->>E: rysunek działki i obszaru zabudowy, tabele, checklista, zastrzeżenia
    E-->>S: plik PDF
    S-->>UI: plik do pobrania
```
