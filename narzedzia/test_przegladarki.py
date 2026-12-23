"""Test interfejsu w przeglądarce: wszystkie 7 kroków, zrzuty ekranu (laptop i telefon), eksporty,
odświeżenie strony, otwarcie projektu, wyszukiwanie w ULDK na żywo i przebieg bez internetu.

Wymaga Playwright (NIE jest w requirements.txt – to narzędzie dla zespołu, nie część programu):
    pip install playwright
    playwright install chromium
Uruchomienie (w drugim oknie najpierw: python serwer.py --bez-przegladarki):
    python narzedzia/test_przegladarki.py http://localhost:8765
Wyniki: folder wyniki_testu/ (zrzuty, pobrane pliki, raport_e2e.json) – ignorowany przez git.
Część kroków (ULDK, MPZP, NMT) potrzebuje internetu.
"""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ADRES = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8765"
WYNIKI = Path(__file__).resolve().parent.parent / "wyniki_testu"
OUT = WYNIKI / "zrzuty"
OUT.mkdir(parents=True, exist_ok=True)
POBRANE = WYNIKI / "pobrane"
POBRANE.mkdir(parents=True, exist_ok=True)
bledy, raport = [], []


def log(t):
    raport.append(t)
    print(t, flush=True)


def podlacz(page, etykieta):
    page.on("console", lambda m: bledy.append(f"[{etykieta}] console.{m.type}: {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: bledy.append(f"[{etykieta}] pageerror: {e}"))


def krok(page, nazwa):
    page.click(f'.kroki button[data-krok="{nazwa}"]')
    page.wait_for_timeout(400)


def toasty(page):
    return [t.inner_text() for t in page.query_selector_all("#toast > div")]


def przebieg_pelny(p):
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1400, "height": 900}, accept_downloads=True, locale="pl-PL")
    page = ctx.new_page()
    podlacz(page, "laptop")
    page.on("dialog", lambda dl: dl.accept())
    page.goto(ADRES)
    page.wait_for_selector("#krok-dzialka.aktywny")
    page.screenshot(path=OUT / "01_start_pusty.png", full_page=True)
    krok(page, "analiza")
    log("pusty stan analizy: " + page.inner_text("#kafle")[:120].replace("\n", " "))
    krok(page, "dzialka")

    # PRZYKŁAD
    page.click("#btn-demo")
    page.wait_for_selector("#karta-dzialka:not([hidden])")
    page.wait_for_timeout(800)
    page.screenshot(path=OUT / "02_dzialka_przyklad.png", full_page=True)
    log("działka: " + page.inner_text("#parametry-dzialki").replace("\n", " | ")[:300])
    # wybór frontu kliknięciem krawędzi
    linie = page.query_selector_all("#rys-dzialki line.kr")
    log(f"krawędzi do kliknięcia: {len(linie)}")
    linie[2].dispatch_event("click")
    page.wait_for_timeout(700)
    log("front po kliknięciu krawędzi 3: " + page.eval_on_selector("#wybor-frontu", "e => e.value"))
    page.select_option("#wybor-frontu", "0")
    page.wait_for_timeout(700)

    # DXF przykłady
    for f in ("dzialka_z_linii_1992.dxf", "dzialka_2000_osie_xy.dxf"):
        page.click(f'[data-testdxf="{f}"]')
        page.wait_for_selector("#dxf-kandydaci .lista-wynikow button, #dxf-kandydaci .alert", timeout=15000)
        log(f"DXF {f}: " + page.inner_text("#dxf-wybor").replace("\n", " ")[:220])
    page.screenshot(path=OUT / "03_dxf.png", full_page=True)
    page.click("#btn-demo")  # z powrotem projekt przykładowy (okno potwierdzenia akceptuje obsługa dialogów)
    page.wait_for_timeout(1500)

    # WSKAŹNIKI
    krok(page, "dokumenty")
    page.click('[data-testpdf="skan_bez_tekstu.pdf"]')
    page.wait_for_selector("#pdf-wynik .alert")
    log("skan: " + page.inner_text("#pdf-wynik .alert")[:140])
    page.click('[data-testpdf="decyzja_wz_realistyczna.pdf"]')
    page.wait_for_selector("#pdf-wynik .propozycja")
    log(f"propozycji (realistyczna): {len(page.query_selector_all('.propozycja'))}")
    page.click('[data-testpdf="decyzja_wz_przyklad.pdf"]')
    page.wait_for_selector("#pdf-wynik .propozycja")
    pierwsza = page.query_selector(".propozycja [data-odrzuc]")
    pierwsza.click()
    page.click("#btn-przyjmij-wsz")
    page.wait_for_timeout(800)
    log("licznik wskaźników: " + page.inner_text("#licznik-wsk"))
    page.screenshot(path=OUT / "04_wskazniki.png", full_page=True)
    # ręczne wpisanie i „plan nie określa”
    page.fill('tr[data-k="min_pow_dzialki"] input[data-pole="wartosc"]', "800")
    page.fill('tr[data-k="min_pow_dzialki"] input[data-pole="zrodlo"]', "test ręczny")
    page.check('tr[data-k="intensywnosc_min"] input[data-pole="brak"]')
    page.wait_for_timeout(600)

    # ANALIZA
    krok(page, "analiza")
    page.wait_for_timeout(600)
    log("kafle: " + page.inner_text("#kafle").replace("\n", " ")[:300])
    log("ograniczający: " + page.inner_text("#ograniczajacy"))
    page.fill('#odsuniecia input[data-krawedz="1"]', "3")
    page.wait_for_timeout(900)
    page.click(".krok.aktywny h1")
    page.wait_for_timeout(600)
    log("po zmianie odsunięcia krawędzi 2: " + page.inner_text("#kafle").replace("\n", " ")[:120])
    page.screenshot(path=OUT / "05_analiza.png", full_page=True)

    # OTOCZENIE (internet)
    krok(page, "otoczenie")
    page.click("#btn-mpzp")
    page.wait_for_selector("#wynik-mpzp .alert", timeout=60000)
    log("MPZP: " + page.inner_text("#wynik-mpzp")[:200].replace("\n", " "))
    page.click("#btn-nmt")
    page.wait_for_selector("#wynik-nmt table, #toast .blad", timeout=60000)
    log("NMT: " + page.inner_text("#wynik-nmt")[:200].replace("\n", " "))
    page.wait_for_timeout(2500)
    page.screenshot(path=OUT / "06_otoczenie.png", full_page=True)

    # CHECKLISTA
    krok(page, "checklista")
    page.wait_for_timeout(400)
    sel = page.query_selector('.punkt[data-id="kw"] select')
    sel.select_option("OK")
    page.fill('.punkt[data-id="kw"] input[data-uwagi]', "KW sprawdzona – test")
    page.click(".krok.aktywny h1")
    page.wait_for_timeout(700)
    log("checklista: " + page.inner_text("#ocena-checklisty")[:200])
    log(f"punktów checklisty: {len(page.query_selector_all('.punkt'))}")
    page.screenshot(path=OUT / "07_checklista.png", full_page=True)

    # WNIOSEK WZ
    krok(page, "wz")
    log("WZ: " + page.inner_text("#wynik-wz")[:250].replace("\n", " "))
    page.click('.pytanie[data-k="ouz"] button[data-v="nie"]')
    page.wait_for_timeout(700)
    log("WZ po OUZ=nie: " + page.inner_text("#wynik-wz")[:200].replace("\n", " "))
    page.click('.pytanie[data-k="wyjatek"] button[data-v="tak"]')
    page.wait_for_timeout(700)
    log("WZ po wyjątku: " + page.inner_text("#wynik-wz")[:200].replace("\n", " "))
    page.screenshot(path=OUT / "08_wz.png", full_page=True)

    # EKSPORT
    krok(page, "eksport")
    for typ in ("pdf", "xlsx", "dxf", "docx", "json"):
        with page.expect_download() as d:
            page.click(f'.kafel-eksport[data-eksport="{typ}"]')
        plik = POBRANE / d.value.suggested_filename
        d.value.save_as(plik)
        log(f"pobrano {plik.name}: {plik.stat().st_size} B")
    page.screenshot(path=OUT / "09_eksport.png", full_page=True)

    # ODŚWIEŻENIE – stan zostaje
    page.reload()
    page.wait_for_timeout(1500)
    log("po odświeżeniu nagłówek: " + page.inner_text("#nazwa-projektu") + " | uwaga KW: " +
        str(page.evaluate("JSON.parse(localStorage.getItem('chlonnosc-dzialki/projekt')).checklista.kw")))

    # OTWARCIE JSON
    krok(page, "dzialka")
    json_plik = next(POBRANE.glob("*.json"))
    page.click("#btn-nowy")
    page.wait_for_timeout(500)
    page.set_input_files("#plik-projekt", str(json_plik))
    page.wait_for_timeout(1500)
    log("po otwarciu JSON: " + page.inner_text("#nazwa-projektu"))
    zly = POBRANE / "zly.json"
    zly.write_text("{to nie json", encoding="utf-8")
    page.set_input_files("#plik-projekt", str(zly))
    page.wait_for_timeout(600)
    log("zły JSON: " + " / ".join(toasty(page))[-160:])

    # ULDK NA ŻYWO
    page.evaluate("document.querySelector('#toast').innerHTML = ''")
    page.fill("#pole-szukaj", "Tomiczki 610")
    page.click("#form-szukaj button")
    page.wait_for_selector("#toast .blad", timeout=60000)
    log("Tomiczki 610: " + page.inner_text("#toast .blad"))
    page.fill("#pole-szukaj", "Tomiczki 53/2")
    page.click("#form-szukaj button")
    page.wait_for_function("document.querySelector('#tytul-dzialki').textContent.includes('53/2')", timeout=60000)
    page.wait_for_timeout(3000)
    log("Tomiczki 53/2: " + page.inner_text("#parametry-dzialki").replace("\n", " | ")[:300])
    page.screenshot(path=OUT / "10_uldk_tomiczki.png", full_page=True)
    # kliknięcie na mapie w działkę 52/7 (punkt w PUWG 1992 → WGS84 liczony w przeglądarce przez Leaflet)
    page.evaluate("mapa1.fire('click', {latlng: L.latLng(52.3251796, 16.5902177)})")
    page.wait_for_timeout(6000)
    log("klik na mapie: " + page.inner_text("#tytul-dzialki") + " | " + page.inner_text("#info-mapa1"))

    # TELEFON
    m = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="pl-PL")
    mp = m.new_page()
    podlacz(mp, "telefon")
    mp.goto(ADRES)
    mp.click("#btn-demo")
    mp.wait_for_timeout(2000)
    for i, k in enumerate(("dzialka", "dokumenty", "analiza", "checklista", "wz", "eksport")):
        mp.click(f'.kroki button[data-krok="{k}"]')
        mp.wait_for_timeout(500)
        szer = mp.evaluate("document.documentElement.scrollWidth")
        log(f"telefon {k}: szerokość strony {szer}px" + ("  <-- POZIOME PRZEWIJANIE" if szer > 392 else ""))
        mp.screenshot(path=OUT / f"20_telefon_{i}_{k}.png", full_page=True)
    b.close()


def przebieg_offline(p):
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True)
    zablokowane = []

    def filtr(route):
        u = route.request.url
        if u.startswith(ADRES):
            return route.continue_()
        zablokowane.append(u.split("/")[2])
        return route.abort()

    ctx.route("**/*", filtr)
    page = ctx.new_page()
    podlacz(page, "offline")
    page.goto(ADRES)
    page.wait_for_selector("#krok-dzialka.aktywny")
    log("offline – Leaflet załadowany: " + str(page.evaluate("typeof L !== 'undefined'")))
    page.evaluate("localStorage.clear()")
    page.click("#btn-demo")
    page.wait_for_timeout(1500)
    krok(page, "dokumenty")
    page.click('[data-testpdf="mpzp_przyklad.pdf"]')
    page.wait_for_selector(".propozycja")
    krok(page, "analiza")
    log("offline kafle: " + page.inner_text("#kafle").replace("\n", " ")[:160])
    krok(page, "eksport")
    with page.expect_download() as d:
        page.click('.kafel-eksport[data-eksport="pdf"]')
    log(f"offline PDF: {d.value.suggested_filename}")
    page.screenshot(path=OUT / "30_offline_eksport.png", full_page=True)
    log("offline – zablokowane hosty: " + ", ".join(sorted(set(zablokowane))))
    b.close()


with sync_playwright() as p:
    przebieg_pelny(p)
    przebieg_offline(p)

# błędy kafelków mapy offline są dopuszczalne
istotne = [e for e in bledy if not ("offline" in e and "Failed to load resource" in e)]
log(f"\nBŁĘDY JS/KONSOLI ({len(istotne)}):")
for e in istotne:
    log("  " + e[:300])
(WYNIKI / "raport_e2e.json").write_text(json.dumps({"raport": raport, "bledy": istotne}, ensure_ascii=False, indent=1), encoding="utf-8")
