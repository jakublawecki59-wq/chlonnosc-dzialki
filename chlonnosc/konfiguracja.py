"""Adresy usług i wartości domyślne w jednym miejscu.

Jeżeli GUGiK zmieni adres usługi, wystarczy poprawić go tutaj.
"""
from pathlib import Path

KATALOG_GLOWNY = Path(__file__).resolve().parent.parent
KATALOG_CACHE = KATALOG_GLOWNY / "cache"
KATALOG_FONTOW = KATALOG_GLOWNY / "fonts"

# --- Usługi GUGiK ---------------------------------------------------------
ULDK_URL = "https://uldk.gugik.gov.pl/"
ULDK_POLA = "geom_wkt,teryt,voivodeship,county,commune,region,parcel"

# Usługi WMS (podkłady w przeglądarce + zapytania GetFeatureInfo na serwerze)
WMS = {
    "ortofoto": {
        "nazwa": "Ortofotomapa",
        "url": "https://mapy.geoportal.gov.pl/wss/service/PZGIK/ORTO/WMS/StandardResolution",
        "warstwy": "Raster",
        "podklad": True,
    },
    "kieg": {
        "nazwa": "Działki i budynki (KIEG)",
        "url": "https://integracja.gugik.gov.pl/cgi-bin/KrajowaIntegracjaEwidencjiGruntow",
        "warstwy": "dzialki,numery_dzialek,budynki",
        "podklad": False,
    },
    "mpzp": {
        "nazwa": "Plany miejscowe (KIMPZP)",
        "url": "https://mapy.geoportal.gov.pl/wss/ext/KrajowaIntegracjaMiejscowychPlanowZagospodarowaniaPrzestrzennego",
        "warstwy": "plany,raster,wektor-str,wektor-lzb,wektor-pow,wektor-lin,wektor-pkt,granice",
        "podklad": False,
    },
    "kiut": {
        "nazwa": "Uzbrojenie terenu (KIUT)",
        "url": "https://integracja.gugik.gov.pl/cgi-bin/KrajowaIntegracjaUzbrojeniaTerenu",
        "warstwy": "przewod_wodociagowy,przewod_kanalizacyjny,przewod_gazowy,przewod_elektroenergetyczny,przewod_cieplowniczy,przewod_telekomunikacyjny,przewod_niezidentyfikowany",
        "podklad": False,
    },
}

# Usługa wysokości terenu (NMT). Parametry x/y w układzie 1992.
# Uwaga: GUGiK w tej usłudze stosuje geodezyjną kolejność osi (x = północ).
NMT_URL = "https://services.gugik.gov.pl/nmt/"
NMT_KOLEJNOSC_XY_GEODEZYJNA = True

TIMEOUT_S = 20
CACHE_DNI = 30

# --- Wartości domyślne analizy ---------------------------------------------
DOMYSLNE_ZALOZENIA = {
    "wsp_pum": 0.75,          # PUM / powierzchnia całkowita
    "sr_mieszkanie": 60.0,    # m² PUM na mieszkanie
    "odsuniecie_boki": 4.0,   # m, ściana z oknami (WT § 12 – do weryfikacji)
    "odsuniecie_front": 6.0,  # m, gdy dokument nie podaje linii zabudowy
    "kondygnacje_domyslne": None,
}

ZASTRZEZENIE = (
    "Wyniki są szacunkiem do weryfikacji przez projektanta z uprawnieniami. "
    "Nie stanowią interpretacji prawnej planu ani decyzji. Odległości od granic "
    "przyjęto według założeń użytkownika; sprawdź je z aktualnymi warunkami technicznymi."
)
