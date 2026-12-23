/* Chłonność działki – logika interfejsu (bez frameworków, bez LLM). */
"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const KLUCZ_ZAPISU = "chlonnosc-dzialki/projekt";
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (v, nd = 2, j = "") => (v === null || v === undefined || Number.isNaN(v)) ? "–"
  : Number(v).toLocaleString("pl-PL", { minimumFractionDigits: nd, maximumFractionDigits: nd }) + (j ? " " + j : "");

let STATUS = null;        // słowniki z serwera (/api/status)
let P = nowyProjekt();    // bieżący projekt
let A = null;             // ostatni wynik analizy
let PDF = null;           // ostatnio odczytany dokument
let DXF = null;           // ostatnio wczytany DXF
let timerAnalizy = null;
let trybLaczenia = false;  // true: następna znaleziona działka zostanie dołączona do bieżącej

function nowyProjekt() {
  return { nazwa: "nowy projekt", dzialka: null, wskazniki: {}, zalozenia: {}, checklista: {}, wz: {}, zamierzenie: {}, otoczenie: {} };
}

// ---------- komunikacja ----------
async function api(sciezka, { metoda = "GET", dane, surowe, naglowki = {}, plik = false } = {}) {
  const opcje = { method: metoda, headers: { ...naglowki } };
  if (dane !== undefined) { opcje.body = JSON.stringify(dane); opcje.headers["Content-Type"] = "application/json"; }
  if (surowe !== undefined) opcje.body = surowe;
  let odp;
  try { odp = await fetch(sciezka, opcje); }
  catch { throw new Error("Brak połączenia z programem. Czy okno serwera (serwer.py) jest nadal uruchomione?"); }
  const typ = odp.headers.get("Content-Type") || "";
  if (plik && odp.ok) return odp;
  if (!typ.includes("application/json")) {
    if (!odp.ok) throw new Error(`Błąd ${odp.status}`);
    return odp;
  }
  const json = await odp.json();
  if (!odp.ok || json.blad) throw new Error(json.blad || `Błąd ${odp.status}`);
  return json;
}

function toast(tekst, typ = "") {
  const d = document.createElement("div");
  d.className = typ; d.textContent = tekst;
  const box = $("#toast");
  box.appendChild(d);
  while (box.children.length > 3) box.firstChild.remove();
  setTimeout(() => d.remove(), typ === "blad" ? 7000 : 3500);
}

async function zajety(przycisk, fn) {
  if (przycisk) { przycisk.disabled = true; przycisk.classList.add("ladowanie"); }
  try { return await fn(); }
  catch (e) { toast(e.message, "blad"); }
  finally { if (przycisk) { przycisk.disabled = false; przycisk.classList.remove("ladowanie"); } }
}

// ---------- zapis stanu ----------
function zapiszLokalnie() {
  try { localStorage.setItem(KLUCZ_ZAPISU, JSON.stringify(P)); } catch { /* np. tryb prywatny */ }
}
function wczytajLokalnie() {
  try { const t = localStorage.getItem(KLUCZ_ZAPISU); if (t) return JSON.parse(t); } catch { /* uszkodzony zapis */ }
  return null;
}
function zmiana({ przeliczaj = true } = {}) {
  zapiszLokalnie();
  odswiezNaglowek();
  if (przeliczaj) { clearTimeout(timerAnalizy); timerAnalizy = setTimeout(przelicz, 250); }
}

async function przelicz() {
  if (!P.dzialka || !(P.dzialka.punkty || []).length) { A = null; rysujWszystko(); return; }
  try { A = await api("/api/analiza", { metoda: "POST", dane: P }); }
  catch (e) { toast(e.message, "blad"); }
  rysujWszystko();
}

// ---------- nawigacja ----------
function pokazKrok(id) {
  $$(".kroki button[data-krok]").forEach((b) => b.classList.toggle("aktywny", b.dataset.krok === id));
  $$(".krok").forEach((s) => s.classList.toggle("aktywny", s.id === "krok-" + id));
  if (id === "dzialka") setTimeout(() => mapa1 && mapa1.invalidateSize(), 50);
  if (id === "otoczenie") setTimeout(() => { if (mapa2) { mapa2.invalidateSize(); rysujNaMapie2(true); } }, 50);
  history.replaceState(null, "", "#" + id);
  window.scrollTo({ top: 0 });
}

function odswiezNaglowek() {
  const dz = P.dzialka;
  const opis = dz ? [dz.numer && `dz. ${dz.numer}`, dz.obreb && `obręb ${dz.obreb}`, dz.gmina && `gm. ${dz.gmina}`].filter(Boolean).join(", ") : "";
  P.nazwa = P.nazwa && P.nazwa !== "nowy projekt" ? P.nazwa : (opis || "nowy projekt");
  $("#nazwa-projektu").textContent = opis || P.nazwa;
  document.title = (opis ? opis + " – " : "") + "Chłonność działki";
  const kropka = (id, klasa) => { const el = $("#st-" + id); if (el) el.className = klasa || ""; };
  kropka("dzialka", dz ? "ok" : "");
  const n = Object.values(P.wskazniki).filter((w) => w && (w.brak || (w.wartosc !== "" && w.wartosc != null))).length;
  kropka("dokumenty", n ? (n >= 6 ? "ok" : "uwaga") : "");
  kropka("analiza", A ? ((A.wynik.ostrzezenia || []).length ? "uwaga" : "ok") : "");
  kropka("otoczenie", P.otoczenie.mpzp || P.otoczenie.teren ? "ok" : "");
  if (A) {
    const l = A.podsumowanie.liczby;
    kropka("checklista", l.ryzyko ? "ryzyko" : (l["do sprawdzenia"] ? "uwaga" : "ok"));
    kropka("wz", { mozliwe: "ok", niepotrzebne: "ok", ryzyko: "ryzyko" }[A.kwalifikacja.wynik] || "uwaga");
  }
}

// ---------- rysunek SVG działki ----------
function rysujPlan(svg, { wybieranieFrontu = false } = {}) {
  const pts = A ? A.wynik.punkty : (P.dzialka && P.dzialka.punkty) || [];
  svg.innerHTML = "";
  if (!pts || pts.length < 3) {
    svg.innerHTML = '<text x="150" y="150">brak granicy działki</text>';
    return;
  }
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const m = 26, W = 300, H = 300;
  const s = Math.min((W - 2 * m) / Math.max(x1 - x0, 1e-6), (H - 2 * m) / Math.max(y1 - y0, 1e-6));
  const ox = (W - (x1 - x0) * s) / 2, oy = (H - (y1 - y0) * s) / 2;
  const T = (p) => [ox + (p[0] - x0) * s, H - (oy + (p[1] - y0) * s)];   // oś N do góry
  const pol = (arr) => arr.map((p) => T(p).map((v) => v.toFixed(1)).join(",")).join(" ");
  const NS = "http://www.w3.org/2000/svg";
  const el = (tag, atr) => { const e = document.createElementNS(NS, tag); for (const k in atr) e.setAttribute(k, atr[k]); svg.appendChild(e); return e; };
  el("polygon", { points: pol(pts), class: "dz" });
  if (A) for (const w of A.wynik.obszar_zabudowy || []) if (w.length >= 3) el("polygon", { points: pol(w), class: "oz" });
  const fr = P.dzialka.krawedz_frontu || 0;
  const c = T(A ? A.wynik.srodek : pts[0]);
  pts.forEach((p, i) => {
    const a = T(p), b = T(pts[(i + 1) % pts.length]);
    if (i === fr) el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: "fr" });
    if (wybieranieFrontu) {
      const l = el("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], class: "kr" });
      l.addEventListener("click", () => ustawFront(i));
      const t = document.createElementNS(NS, "title"); t.textContent = `Krawędź ${i + 1} – kliknij, aby ustawić jako front`; l.appendChild(t);
    }
    // numer krawędzi odsunięty na zewnątrz
    let mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2;
    const dx = mx - c[0], dy = my - c[1], d = Math.hypot(dx, dy) || 1;
    mx += dx / d * 12; my += dy / d * 12;
    el("text", { x: mx, y: my, class: i === fr ? "front" : "" }).textContent = String(i + 1);
  });
  // podziałka i strzałka północy
  const dl = [1, 2, 5, 10, 20, 50, 100, 200, 500].find((v) => v * s >= 45) || 500;
  el("line", { x1: 10, y1: 290, x2: 10 + dl * s, y2: 290, stroke: "#1d2327", "stroke-width": 1.5 });
  el("line", { x1: 10, y1: 286, x2: 10, y2: 294, stroke: "#1d2327", "stroke-width": 1 });
  el("line", { x1: 10 + dl * s, y1: 286, x2: 10 + dl * s, y2: 294, stroke: "#1d2327", "stroke-width": 1 });
  el("text", { x: 10 + dl * s + 18, y: 290 }).textContent = dl + " m";
  const n = el("g", { "aria-label": "północ" });
  n.innerHTML = '<path d="M283 6 l6 16 l-6 -5 l-6 5 z" fill="#1d2327"></path><text x="283" y="32" style="font-weight:700">N</text>';
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Rysunek działki, ${pts.length} wierzchołków, podziałka ${dl} m, północ u góry`);
}

function ustawFront(i) {
  if (!P.dzialka) return;
  P.dzialka.krawedz_frontu = i;
  $("#wybor-frontu").value = String(i);
  zmiana();
  rysujPlan($("#rys-dzialki"), { wybieranieFrontu: true });
}

// ---------- KROK 1: działka ----------
async function ustawDzialke(d, skad) {
  P = { ...nowyProjekt(), ...P, dzialka: d, otoczenie: {} };
  P.zalozenia = { ...P.zalozenia }; delete P.zalozenia.odsuniecia_reczne;  // numeracja krawędzi jest inna
  P.nazwa = "nowy projekt";
  if (d.samoprzeciecia) toast("Uwaga: granica przecina samą siebie – sprawdź kolejność punktów w pliku.", "blad");
  A = null;
  zmiana();
  await przelicz();
  toast(`Wczytano działkę ${d.numer || ""} (${skad}).`, "ok");
  if (mapa1 && d.wgs && d.wgs.length) mapa1.fitBounds(L.polygon(d.wgs).getBounds(), { maxZoom: 19, padding: [30, 30] });
}

function rysujDzialke() {
  const dz = P.dzialka, karta = $("#karta-dzialka");
  karta.hidden = !dz;
  if (!dz) return;
  $("#tytul-dzialki").textContent = dz.numer ? `Działka nr ${dz.numer}` : "Wybrana działka";
  $("#zrodlo-dzialki").textContent = dz.zrodlo || "";
  const w = A ? A.wynik : {};
  const wiersze = [
    ["Identyfikator", String(dz.teryt || "").split(",").join(", ")], ["Obręb", dz.obreb], ["Gmina", dz.gmina], ["Powiat / województwo", [dz.powiat, dz.wojewodztwo].filter(Boolean).join(" / ")],
    ["Powierzchnia", fmt(w.pow_dzialki, 2, "m²")], ["Obwód", fmt(w.obwod, 2, "m")],
    ["Wymiary (front × głębokość)", w.szerokosc ? `${fmt(w.szerokosc, 1)} × ${fmt(w.glebokosc, 1)} m` : "–"],
    ["Układ współrzędnych", dz.epsg ? "EPSG:" + dz.epsg : "lokalny (bez mapy)"],
  ];
  if (dz.wiele_czesci) wiersze.push(["Uwaga", "działka wieloczęściowa – liczona największa część"]);
  const skl = dz.skladowe || [];
  $("#skladowe").innerHTML = skl.length > 1 ? `<h3>Teren inwestycji – ${skl.length} połączone działki</h3>
    <ul class="lista-skladowych">${skl.map((x) => `<li><span>dz. ${esc(x.numer)} <span class="male">(${fmt(x.pow, 0, "m²")})</span></span>
      <button class="przycisk cichy maly" data-usun-skladowa="${esc(x.teryt)}" title="Usuń tę działkę z terenu inwestycji">usuń</button></li>`).join("")}</ul>` : "";
  const btn = $("#btn-dolacz");
  btn.disabled = !moznaLaczyc(dz);
  btn.title = btn.disabled ? "Łączyć można działki z ewidencji (ULDK) – nie działkę z DXF ani przykład" : "Inwestor ma kilka sąsiednich działek? Połącz je w jeden teren inwestycji";
  $("#parametry-dzialki").innerHTML = wiersze.filter((r) => r[1]).map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join("");
  const sel = $("#wybor-frontu");
  const kr = (A && A.wynik.krawedzie) || [];
  sel.innerHTML = kr.map((k, i) => `<option value="${i}">krawędź ${i + 1} – ${fmt(k.dlugosc, 2)} m</option>`).join("");
  sel.value = String(dz.krawedz_frontu || 0);
  rysujPlan($("#rys-dzialki"), { wybieranieFrontu: true });
}

// ---------- łączenie działek (jeden teren inwestycji z kilku działek) ----------
const RE_ID_DZIALKI = /^\d{6}_\d\.\d{4}\.\S+$/;
function identyfikatory(dz) {
  return String((dz && dz.teryt) || "").split(",").map((t) => t.trim()).filter(Boolean);
}
function moznaLaczyc(dz) {
  // tylko działki z ewidencji (ULDK) – przykład i DXF nie mają prawdziwych identyfikatorów
  const ids = identyfikatory(dz);
  return String((dz && dz.zrodlo) || "").startsWith("ULDK") && ids.length > 0 && ids.every((i) => RE_ID_DZIALKI.test(i));
}
function ustawTrybLaczenia(wl) {
  trybLaczenia = wl && moznaLaczyc(P.dzialka);
  $("#tryb-laczenia").hidden = !trybLaczenia;
  $("#btn-dolacz").textContent = trybLaczenia ? "Wskaż działkę do dołączenia…" : "＋ Dołącz sąsiednią działkę";
  if (trybLaczenia) {
    $("#laczenie-z").textContent = P.dzialka.numer ? `dz. ${P.dzialka.numer}` : "bieżącą działką";
    $("#pole-szukaj").focus();
    $("#info-mapa1").textContent = "Kliknij na mapie działkę sąsiednią, aby ją dołączyć.";
  } else $("#info-mapa1").textContent = "Kliknij na mapie, aby pobrać działkę w tym miejscu.";
}
async function polaczDzialki(ids, opis) {
  // serwer łączy geometrie przez ULDK GetAggregateArea i sprawdza, czy działki graniczą
  const r = await api("/api/uldk?q=" + encodeURIComponent(ids.join(",")));
  await ustawDzialke(r.dzialki[0], opis);
}
async function wybranoDzialke(d, skad) {
  if (!trybLaczenia) return ustawDzialke(d, skad);
  const obecne = identyfikatory(P.dzialka);
  const nowe = identyfikatory(d);
  if (nowe.every((i) => obecne.includes(i))) { toast(`Działka ${d.numer} jest już w terenie inwestycji.`, "blad"); return; }
  try {
    await polaczDzialki([...obecne, ...nowe.filter((i) => !obecne.includes(i))], "działki połączone");
    ustawTrybLaczenia(false);
  } catch (e) { toast(e.message, "blad"); }  // tryb zostaje – można wskazać inną działkę
}
async function usunSkladowa(teryt) {
  const pozostale = identyfikatory(P.dzialka).filter((i) => i !== teryt);
  if (!pozostale.length) return;
  await zajety(null, () => polaczDzialki(pozostale, pozostale.length > 1 ? "działki połączone" : "ULDK"));
}

function pokazWynikiSzukania(lista) {
  const box = $("#wyniki-szukaj");
  if (lista.length === 1) { box.innerHTML = ""; return wybranoDzialke(lista[0], "ULDK"); }
  box.innerHTML = '<p class="podpowiedz">Znaleziono kilka działek – wybierz:</p><div class="lista-wynikow"></div>';
  lista.forEach((d) => {
    const b = document.createElement("button");
    b.textContent = `${d.numer} – obręb ${d.obreb || "?"}, gm. ${d.gmina || "?"} (${d.teryt})`;
    b.onclick = () => { box.innerHTML = ""; wybranoDzialke(d, "ULDK"); };
    $(".lista-wynikow", box).appendChild(b);
  });
}

async function wczytajDxf(plik) {
  const box = $("#dxf-wybor");
  box.innerHTML = '<p class="ladowanie">Czytam plik DXF</p>';
  try {
    if (typeof plik === "string") { DXF = await api("/api/test_dxf?plik=" + encodeURIComponent(plik)); plik = { name: plik }; }
    else DXF = await api("/api/dxf", { metoda: "POST", surowe: await plik.arrayBuffer(), naglowki: { "X-Nazwa-Pliku": encodeURIComponent(plik.name) } });
    DXF.nazwa = plik.name;
    DXF.liczniki = DXF.warstwy; DXF.warstwy = Object.keys(DXF.warstwy);
    const granice = DXF.warstwy.filter((w) => DXF.znaczenia[w] === "granica działki");
    const opcje = DXF.warstwy.map((w) => `<label class="male"><input type="checkbox" value="${esc(w)}" ${granice.includes(w) ? "checked" : ""}> ${esc(w)} <span class="male">(${DXF.liczniki[w]})</span> <span class="znacznik">${esc(DXF.znaczenia[w])}</span></label>`).join("<br>");
    const brakGranic = granice.length ? "" : '<p class="alert ostrz">Nie rozpoznano warstwy z granicą działki po nazwie – zaznacz ją ręcznie poniżej.</p>';
    box.innerHTML = brakGranic + `<p class="podpowiedz">${esc(plik.name)}: ${DXF.encje.length} obiektów, układ: ${DXF.epsg ? "EPSG:" + DXF.epsg : "lokalny (brak mapy)"}${DXF.zamieniono_osie ? " – zamieniono osie X/Y (zapis geodezyjny)" : ""}. Zaznacz warstwy z granicami działek:</p>
      <div>${opcje}</div><div id="dxf-kandydaci"></div>`;
    $$("input[type=checkbox]", box).forEach((c) => c.addEventListener("change", szukajKandydatowDxf));
    await szukajKandydatowDxf();
  } catch (e) { box.innerHTML = ""; toast(e.message, "blad"); }
}

async function szukajKandydatowDxf() {
  const warstwy = $$("#dxf-wybor input[type=checkbox]:checked").map((c) => c.value);
  const box = $("#dxf-kandydaci");
  const r = await api("/api/dxf_dzialki", { metoda: "POST", dane: { encje: DXF.encje, warstwy } });
  if (!warstwy.length) { box.innerHTML = '<p class="alert ostrz">Zaznacz co najmniej jedną warstwę z granicą działki.</p>'; return; }
  if (!r.kandydaci.length) { box.innerHTML = '<p class="alert ostrz">Na zaznaczonych warstwach nie ma zamkniętego obrysu (ani polilinii zamkniętej, ani linii stykających się końcami). Zaznacz inną warstwę albo zamknij obrys w CAD.</p>'; return; }
  box.innerHTML = '<div class="lista-wynikow"></div>';
  r.kandydaci.forEach((k, i) => {
    const b = document.createElement("button");
    b.textContent = `Obrys ${i + 1}: ${fmt(k.powierzchnia, 2, "m²")}, ${k.punkty.length} wierzchołków (warstwa ${k.warstwa}${k.z_linii ? ", złożony z linii" : ""})`;
    b.onclick = () => zajety(b, async () => {
      const d = await api("/api/normalizuj", { metoda: "POST", dane: { zrodlo: "DXF: " + DXF.nazwa, epsg: DXF.epsg, punkty: k.punkty, numer: "" } });
      await ustawDzialke(d, "DXF");
    });
    $(".lista-wynikow", box).appendChild(b);
  });
}

// ---------- mapy (Leaflet; bez internetu zostaje rysunek SVG) ----------
let mapa1 = null, mapa2 = null, warstwaDz1 = null, warstwaDz2 = null, warstwyWms = {};
function maLeaflet() { return typeof window.L !== "undefined"; }

function podkladOSM() {
  return L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 20, maxNativeZoom: 19, attribution: "© OpenStreetMap" });
}
function wms(klucz, opcje = {}) {
  const w = STATUS.wms[klucz];
  return L.tileLayer.wms(w.url, { layers: w.warstwy, format: "image/png", transparent: !w.podklad, version: "1.3.0", maxZoom: 21, attribution: "GUGiK", ...opcje });
}

function inicjujMapy() {
  if (!maLeaflet()) {
    for (const id of ["mapa1", "mapa2"]) $("#" + id).innerHTML = '<div class="mapa-zastepcza">Mapa wymaga internetu (biblioteka Leaflet). Wyszukiwanie i obliczenia działają dalej – rysunek działki widać obok.</div>';
    return;
  }
  mapa1 = L.map("mapa1", { zoomControl: true }).setView([52.29, 16.7], 13);
  podkladOSM().addTo(mapa1);
  wms("kieg", { minZoom: 15 }).addTo(mapa1);
  mapa1.on("click", (e) => {
    $("#info-mapa1").textContent = "Szukam działki w tym miejscu…";
    zajety(null, async () => {
      try {
        const r = await api(`/api/uldk_xy?lat=${e.latlng.lat}&lon=${e.latlng.lng}`);
        await wybranoDzialke(r.dzialki[0], "ULDK – kliknięcie na mapie");
        if (!trybLaczenia) $("#info-mapa1").textContent = "Kliknij na mapie, aby pobrać działkę w tym miejscu.";
      } catch (err) { $("#info-mapa1").textContent = err.message; throw err; }
    });
  });

  mapa2 = L.map("mapa2").setView([52.29, 16.7], 13);
  const osm = podkladOSM().addTo(mapa2);
  warstwyWms = { osm: { nazwa: "OpenStreetMap (podkład)", w: osm, wl: true } };
  for (const k of Object.keys(STATUS.wms)) warstwyWms[k] = { nazwa: STATUS.wms[k].nazwa, w: wms(k), wl: k === "kieg" };
  warstwyWms.kieg.w.addTo(mapa2);
  $("#warstwy").innerHTML = Object.entries(warstwyWms).map(([k, v]) =>
    `<label class="male" style="display:block"><input type="checkbox" data-warstwa="${k}" ${v.wl ? "checked" : ""}> ${esc(v.nazwa)}</label>`).join("");
  $$("#warstwy input").forEach((c) => c.addEventListener("change", () => {
    const v = warstwyWms[c.dataset.warstwa];
    if (c.checked) v.w.addTo(mapa2); else mapa2.removeLayer(v.w);
  }));
}

function rysujNaMapie(mapa, stara, dopasuj) {
  if (!mapa || !A || !A.mapa.dzialka.length) return stara;
  if (stara) mapa.removeLayer(stara);
  const g = L.layerGroup([L.polygon(A.mapa.dzialka, { color: "#1f3a4d", weight: 3, fillOpacity: 0.05 })]);
  for (const o of A.mapa.obszar) if (o.length) g.addLayer(L.polygon(o, { color: "#c8642a", weight: 2, dashArray: "6 4", fillOpacity: 0.25 }));
  g.addTo(mapa);
  if (dopasuj) mapa.fitBounds(L.polygon(A.mapa.dzialka).getBounds(), { maxZoom: 19, padding: [40, 40] });
  return g;
}
function rysujNaMapie2(dopasuj) { warstwaDz2 = rysujNaMapie(mapa2, warstwaDz2, dopasuj); }

// ---------- KROK 2: wskaźniki i PDF ----------
function rysujTabeleWskaznikow() {
  const tb = $("#tabela-wsk tbody");
  if (!tb.dataset.zbudowana) {
    tb.innerHTML = Object.entries(STATUS.wskazniki).map(([k, d]) => `
      <tr data-k="${k}"><td>${esc(d.etykieta)}</td>
      <td><div class="z-jednostka"><input data-pole="wartosc" ${d.liczba ? 'inputmode="decimal"' : ""}>${d.liczba && d.jednostka ? `<span class="jedn">${esc(d.jednostka)}</span>` : ""}</div></td>
      <td><input data-pole="zrodlo" placeholder="dokument, strona, punkt"></td>
      <td style="text-align:center"><input type="checkbox" data-pole="brak"></td>
      <td><span class="znacznik" data-st></span> <button class="przycisk maly" data-zatwierdz hidden title="Wartość z pliku projektu – po sprawdzeniu w dokumencie zatwierdź, aby weszła do obliczeń">Zatwierdź</button></td></tr>`).join("");
    tb.dataset.zbudowana = "1";
    tb.addEventListener("click", (e) => {
      const b = e.target.closest("[data-zatwierdz]"); if (!b) return;
      const tr = b.closest("tr"), w = P.wskazniki[tr.dataset.k];
      if (!w) return;
      w.status = "zatwierdzony"; odswiezWierszWsk(tr, w); zmiana();
    });
    tb.addEventListener("input", (e) => {
      const tr = e.target.closest("tr"); if (!tr) return;
      const k = tr.dataset.k, w = P.wskazniki[k] || (P.wskazniki[k] = { wartosc: "", zrodlo: "", brak: false, status: "" });
      const pole = e.target.dataset.pole;
      if (pole === "brak") { w.brak = e.target.checked; if (w.brak) w.wartosc = ""; }
      else w[pole] = e.target.value.trim();
      if (pole === "wartosc" && STATUS.wskazniki[k].liczba && w.wartosc && Number.isNaN(Number(w.wartosc.replace(",", ".").replace(/\s/g, "")))) {
        e.target.setCustomValidity("Wpisz liczbę, np. 0,6"); e.target.reportValidity();
      } else e.target.setCustomValidity("");
      w.status = w.brak ? "brak" : (w.wartosc ? (w.status === "zatwierdzony" && pole !== "wartosc" ? "zatwierdzony" : "wpisany") : "");
      odswiezWierszWsk(tr, w);
      zmiana();
    });
  }
  for (const tr of $$("tr", tb)) odswiezWierszWsk(tr, P.wskazniki[tr.dataset.k] || {}, true);
  const n = Object.values(P.wskazniki).filter((w) => w && (w.brak || w.wartosc)).length;
  $("#licznik-wsk").textContent = `uzupełniono ${n} z ${Object.keys(STATUS.wskazniki).length}`;
}

function odswiezWierszWsk(tr, w, takzePola = false) {
  if (takzePola) {
    const a = document.activeElement;
    for (const inp of $$("input", tr)) {
      if (inp === a) continue;
      if (inp.type === "checkbox") inp.checked = !!w.brak; else inp.value = w[inp.dataset.pole] ?? "";
    }
  }
  $("input[data-pole=wartosc]", tr).disabled = !!w.brak;
  tr.classList.toggle("wylaczony", !!w.brak);
  const st = $("[data-st]", tr);
  const opis = { zatwierdzony: ["zatwierdzony", "ok"], zaproponowany: ["czeka na zatwierdzenie", "uwaga"], wpisany: ["wpisany ręcznie", "info"], brak: ["plan nie określa", ""] }[w.status] || ["pusty", ""];
  if (w.wartosc && !w.zrodlo && !w.brak) { opis[0] = "brak źródła"; opis[1] = "uwaga"; }
  st.textContent = opis[0]; st.className = "znacznik " + opis[1];
  $("[data-zatwierdz]", tr).hidden = w.status !== "zaproponowany";
}

function rysujZalozenia() {
  const box = $("#zalozenia");
  if (box.dataset.zbudowane) {
    for (const inp of $$("input", box)) if (inp !== document.activeElement) inp.value = P.zalozenia[inp.dataset.k] ?? "";
    return;
  }
  const pola = [["wsp_pum", "Współczynnik PUM / pow. całkowita", "0,75"], ["sr_mieszkanie", "Średnia wielkość mieszkania [m²]", "60"],
    ["odsuniecie_front", "Odsunięcie od frontu, gdy brak linii zabudowy [m]", "6"], ["odsuniecie_boki", "Odsunięcie od pozostałych granic [m]", "4"],
    ["kondygnacje_domyslne", "Kondygnacje, gdy plan nie określa", "np. 2"]];
  box.innerHTML = pola.map(([k, et, ph]) => `<label class="pole">${esc(et)}<input data-k="${k}" inputmode="decimal" placeholder="${esc(String(STATUS.zalozenia[k] ?? ph).replace(".", ","))}"></label>`).join("");
  box.dataset.zbudowane = "1";
  box.addEventListener("input", (e) => { const k = e.target.dataset.k; if (!k) return; if (e.target.value.trim() === "") delete P.zalozenia[k]; else P.zalozenia[k] = e.target.value.trim(); zmiana(); });
  rysujZalozenia();
}

async function wczytajPdf(zrodlo) {
  const box = $("#pdf-wynik");
  box.innerHTML = '<p class="ladowanie">Odczytuję dokument</p>';
  try {
    if (typeof zrodlo === "string") PDF = await api("/api/test_pdf?plik=" + encodeURIComponent(zrodlo));
    else PDF = await api("/api/pdf", { metoda: "POST", surowe: await zrodlo.arrayBuffer(), naglowki: { "X-Nazwa-Pliku": encodeURIComponent(zrodlo.name) } });
    if (typeof zrodlo !== "string") PDF.plik = zrodlo.name;
    PDF.propozycje.forEach((p) => { p.decyzja = ""; });
    rysujPdf();
  } catch (e) { box.innerHTML = ""; toast(e.message, "blad"); }
}

function podswietl(cytat, wartosc) {
  const c = esc(cytat);
  const w = esc(String(wartosc)).replace(".", "[.,]");
  try { return c.replace(new RegExp("(" + w.replace(/[-/\\^$*+?()|{}]/g, "\\$&") + ")"), "<mark>$1</mark>"); } catch { return c; }
}

function rysujPdf() {
  const box = $("#pdf-wynik");
  if (!PDF) { box.innerHTML = ""; return; }
  const rodzaj = { WZ: "decyzja o warunkach zabudowy", MPZP: "miejscowy plan zagospodarowania przestrzennego" }[PDF.rodzaj] || "dokument nierozpoznany";
  let html = `<div class="naglowek-karty"><h2>${esc(PDF.plik || "dokument")}</h2><span class="znacznik info">${esc(rodzaj)} · ${PDF.liczba_stron} str.</span></div>`;
  if (PDF.skan_bez_tekstu) html += '<p class="alert ostrz">PDF nie zawiera warstwy tekstowej (to skan). Przepisz wartości ręcznie w tabeli poniżej albo przepuść plik przez OCR (np. w Adobe Acrobat / ocrmypdf) i wczytaj ponownie.</p>';
  else if (!PDF.propozycje.length) html += '<p class="alert ostrz">Nie rozpoznano wartości w tym dokumencie. Wpisz je ręcznie w tabeli poniżej.</p>';
  if (PDF.rodzaj === "MPZP") html += '<p class="podpowiedz">Uchwała MPZP zwykle obejmuje wiele terenów – sprawdź, czy propozycja dotyczy terenu z Twoją działką (symbol w cytacie).</p>';
  const md = Object.entries(PDF.metadane || {}).filter(([, v]) => v);
  const nazwyMd = { znak_sprawy: "Znak sprawy", data: "Data", organ: "Organ", dzialki: "Działki", obreb: "Obręb", rodzaj_inwestycji: "Inwestycja", dostep_do_drogi: "Dostęp do drogi", woda: "Woda", scieki: "Ścieki", wody_opadowe: "Wody opadowe", energia: "Energia", ogrzewanie: "Ogrzewanie", odpady: "Odpady", termin_waznosci: "Ważność" };
  if (md.length) html += `<div class="metadane">${md.map(([k, v]) => `<div><b>${esc(nazwyMd[k] || k)}</b>${esc(v)}</div>`).join("")}</div>
    <button class="przycisk cichy maly" id="btn-md-wz">Przenieś media i dostęp do drogi do wniosku WZ</button>`;
  if (PDF.propozycje.length) {
    html += `<div class="naglowek-karty" style="margin-top:14px"><h3>Propozycje wartości (${PDF.propozycje.length})</h3>
      <button class="przycisk maly" id="btn-przyjmij-wsz" title="Przyjmuje najpewniejszą propozycję (pewność ≥ 70%) dla każdego parametru">Przyjmij wszystkie pewne</button></div>`;
    html += PDF.propozycje.map((p, i) => `<div class="propozycja ${p.decyzja}" data-i="${i}">
      <div><b>${esc(p.etykieta)}</b><br><span class="male">str. ${p.strona} · pewność</span><span class="pewnosc" title="${Math.round(p.pewnosc * 100)}%"><span style="width:${Math.round(p.pewnosc * 100)}%"></span></span></div>
      <div class="z-jednostka"><input value="${esc(p.wartosc)}" data-wart>${p.jednostka ? `<span class="jedn">${esc(p.jednostka)}</span>` : ""}</div>
      <div class="cytat">„${podswietl(p.cytat, p.wartosc)}”</div>
      <div class="przyciski">${p.decyzja === "zatwierdzona" ? '<span class="znacznik ok">przyjęto</span>' : p.decyzja === "odrzucona" ? '<button class="przycisk cichy maly" data-cofnij>cofnij</button>'
        : '<button class="przycisk maly" data-przyjmij title="Wpisz do tabeli wskaźników">Przyjmij</button><button class="przycisk cichy maly" data-odrzuc>Odrzuć</button>'}</div></div>`).join("");
  }
  box.innerHTML = html;
  $$(".propozycja", box).forEach((el) => {
    const i = +el.dataset.i, p = PDF.propozycje[i];
    $("[data-wart]", el).addEventListener("input", (e) => { p.wartosc = e.target.value.trim(); });
    const b1 = $("[data-przyjmij]", el), b2 = $("[data-odrzuc]", el), b3 = $("[data-cofnij]", el);
    if (b1) b1.onclick = () => { przyjmij(p); rysujPdf(); };
    if (b2) b2.onclick = () => { p.decyzja = "odrzucona"; rysujPdf(); };
    if (b3) b3.onclick = () => { p.decyzja = ""; rysujPdf(); };
  });
  const bw = $("#btn-przyjmij-wsz");
  if (bw) bw.onclick = () => {
    // przy kilku propozycjach dla jednego parametru bierzemy najpewniejszą
    const najlepsze = {};
    for (const p of PDF.propozycje) if (!p.decyzja && p.pewnosc >= 0.7 && (!najlepsze[p.klucz] || p.pewnosc > najlepsze[p.klucz].pewnosc)) najlepsze[p.klucz] = p;
    Object.values(najlepsze).forEach(przyjmij);
    toast(`Przyjęto ${Object.keys(najlepsze).length} wartości. Sprawdź tabelę wskaźników.`, "ok");
    rysujPdf();
  };
  const bm = $("#btn-md-wz");
  if (bm) bm.onclick = () => {
    const m = PDF.metadane, z = P.zamierzenie;
    const mapa = { woda: "woda", scieki: "scieki", energia: "energia", wody_opadowe: "wody_opadowe", ogrzewanie: "ogrzewanie", odpady: "odpady", dostep_do_drogi: "droga", rodzaj_inwestycji: "funkcja" };
    let n = 0;
    for (const [zk, cel] of Object.entries(mapa)) if (m[zk] && !z[cel]) { z[cel] = m[zk]; n++; }
    zmiana({ przeliczaj: false }); rysujWz();
    toast(n ? `Uzupełniono ${n} pól we wniosku WZ.` : "Pola wniosku były już wypełnione – nic nie nadpisano.", n ? "ok" : "");
  };
}

function przyjmij(p) {
  const wsp = STATUS.wskazniki[p.klucz];
  if (!wsp) return;
  const wartosc = wsp.liczba ? String(p.wartosc).replace(".", ",") : p.wartosc;  // polski zapis liczb
  P.wskazniki[p.klucz] = { wartosc, zrodlo: `${PDF.plik || "dokument"}, s. ${p.strona}`, status: "zatwierdzony", brak: false };
  PDF.propozycje.forEach((q) => { if (q.klucz === p.klucz && q !== p && !q.decyzja) q.decyzja = "odrzucona"; });
  p.decyzja = "zatwierdzona";
  zmiana();
  rysujTabeleWskaznikow();
}

// ---------- KROK 3: analiza ----------
function rysujAnalize() {
  const sek = $("#krok-analiza");
  if (!A) {
    $("#kafle", sek).innerHTML = '<div class="alert ostrz" style="grid-column:1/-1">Najpierw wybierz działkę (krok 1) – albo kliknij „Przykład” u góry.</div>';
    $("#ograniczajacy").textContent = ""; $("#ostrzezenia").innerHTML = ""; $("#tabela-wyniki tbody").innerHTML = ""; $("#odsuniecia").innerHTML = "";
    rysujPlan($("#rys-analiza")); return;
  }
  const w = A.wynik;
  const kafle = [["Powierzchnia działki", w.pow_dzialki, 0, "m²"], ["Maks. powierzchnia zabudowy", w.max_zabudowa, 0, "m²", true],
    ["Maks. powierzchnia całkowita", w.max_calkowita, 0, "m²", true], ["Min. pow. biologicznie czynna", w.min_pbc, 0, "m²"],
    ["Obszar dopuszczalnej zabudowy", w.pow_obszaru_zabudowy, 0, "m²"], ["Szacunkowa PUM", w.pum, 0, "m²"], ["Mieszkania / miejsca post.", null]];
  $("#kafle").innerHTML = kafle.map(([t, v, nd, j, ak]) => v === null && t.startsWith("Mieszkania")
    ? `<div class="kafel"><span>${t}</span><b>${w.mieszkania ?? "–"} / ${w.miejsca_postojowe ?? "–"}</b><small>szacunek</small></div>`
    : `<div class="kafel ${ak ? "akcent" : ""}"><span>${t}</span><b>${fmt(v, nd)}</b><small>${j}</small></div>`).join("");
  $("#ograniczajacy").textContent = A.parametr;
  $("#ostrzezenia").innerHTML = (w.ostrzezenia || []).map((o) => `<div class="alert ostrz">⚠ ${esc(o)}</div>`).join("") +
    (w.uwagi || []).map((o) => `<div class="alert">ℹ ${esc(o)}</div>`).join("");
  const wiersze = [["Powierzchnia działki", w.pow_dzialki, "m²"], ["Długość frontu", w.dl_frontu, "m"],
    ["Obszar dopuszczalnej zabudowy", w.pow_obszaru_zabudowy, "m²"], ["Maks. zabudowa wg wskaźnika z planu", w.max_zabudowa_plan, "m²"],
    ["Maks. powierzchnia zabudowy (przyjęta)", w.max_zabudowa, "m²"], ["Maks. powierzchnia całkowita", w.max_calkowita, "m²"],
    ["Min. powierzchnia całkowita", w.min_calkowita, "m²"], ["Min. powierzchnia biologicznie czynna", w.min_pbc, "m²"],
    ["Pozostaje na dojazdy i utwardzenia", w.bilans_utwardzenia, "m²"], ["Szerokość obszaru zabudowy wzdłuż frontu", w.szer_obszaru_zabudowy, "m"],
    [`Liczba kondygnacji do obliczeń${w.kondygnacje_zrodlo ? " (" + w.kondygnacje_zrodlo + ")" : ""}`, w.kondygnacje_przyjete, "", 0]];
  const metody = { shapely: "dokładna (biblioteka shapely)", "półpłaszczyzny": "przycinanie półpłaszczyznami (działka wypukła – wynik dokładny)", siatka: "siatka punktów (działka wklęsła – wynik przybliżony)" };
  $("#tabela-wyniki tbody").innerHTML = wiersze.map(([a, v, j, nd]) => `<tr><td>${esc(a)}</td><td class="liczba">${fmt(v, nd ?? 2, j)}</td></tr>`).join("") +
    `<tr><td colspan="2" class="male">Obszar zabudowy – metoda: ${esc(metody[w.metoda_obszaru] || w.metoda_obszaru || "–")}</td></tr>`;
  const box = $("#odsuniecia");
  const reczne = P.zalozenia.odsuniecia_reczne || {};
  const aktywny = document.activeElement && document.activeElement.dataset.krawedz;
  if (!aktywny) {
    box.innerHTML = (w.krawedzie || []).map((k, i) => `<label class="pole">Krawędź ${i + 1}${i === w.krawedz_frontu ? " (front)" : ""} – ${fmt(k.dlugosc, 1)} m
      <input data-krawedz="${i}" inputmode="decimal" value="${esc(reczne[String(i)] ?? "")}" placeholder="${fmt(w.odsuniecia[i], 1)} m"></label>`).join("");
  }
  rysujPlan($("#rys-analiza"));
}

// ---------- KROK 4: otoczenie ----------
function rysujOtoczenie() {
  const o = P.otoczenie;
  const m = o.mpzp;
  const stanMpzp = m ? (m.jest_plan === true ? ["ok", "W tym miejscu obowiązuje plan miejscowy (wg KIMPZP)."]
    : m.jest_plan === false ? ["ostrz", "W Krajowej Integracji MPZP nie ma planu w tym miejscu – prawdopodobnie ścieżka WZ."]
    : ["ostrz", "Nie udało się ustalić, czy jest plan – sprawdź w gminie."]) : null;
  const bezpiecznyLink = (u) => /^https:\/\//.test(u || "") ? `<a href="${esc(u)}" target="_blank" rel="noopener">${u.includes("Rysunek") ? "rysunek" : "dokument"}</a>` : "";
  $("#wynik-mpzp").innerHTML = m ? `<div class="alert ${stanMpzp[0]}" style="margin-top:10px"><b>${stanMpzp[1]}</b>
    ${(m.plany || []).map((pl) => `<br>• ${esc(pl.tytul)}${pl.status ? ` <span class="male">(${esc(pl.status)})</span>` : ""} ${bezpiecznyLink(pl.dokument)} ${bezpiecznyLink(pl.rysunek)}`).join("")}
    ${!(m.plany || []).length && m.opis ? `<br><span class="male">${esc(m.opis)}</span>` : ""}
    <br><span class="male">${esc(m.uwaga || "")} Sprawdzono: ${esc(m.sprawdzono || "")}.</span></div>` : "";
  const t = o.teren;
  $("#wynik-nmt").innerHTML = t ? `<table class="tabela" style="margin-top:10px"><tbody>
    <tr><td>Wysokość min. / maks.</td><td class="liczba">${fmt(t.h_min, 2)} / ${fmt(t.h_max, 2)} m n.p.m.</td></tr>
    <tr><td>Różnica wysokości</td><td class="liczba">${fmt(t.roznica, 2, "m")}</td></tr>
    <tr><td>Największy spadek między narożnikami</td><td class="liczba">${fmt(t.spadek_max_proc, 1, "%")}</td></tr>
    <tr><td colspan="2" class="male">Narożniki: ${(t.wysokosci || []).map((h, i) => `${i + 1}: ${h == null ? "–" : fmt(h, 2)}`).join(", ")} · ${esc(t.zrodlo || "")}</td></tr></tbody></table>` : "";
}

// ---------- KROK 5: checklista ----------
function rysujChecklisty() {
  const box = $("#lista-checklisty");
  if (!A) { box.innerHTML = '<p class="alert ostrz">Checklista pojawi się po wybraniu działki.</p>'; $("#ocena-checklisty").textContent = ""; return; }
  const pods = A.podsumowanie;
  const oc = $("#ocena-checklisty");
  oc.className = "alert " + (pods.liczby.ryzyko ? "ryzyko" : pods.liczby["do sprawdzenia"] ? "ostrz" : "ok");
  oc.innerHTML = `<b>${esc(pods.ocena)}</b> OK: ${pods.liczby.OK} · do sprawdzenia: ${pods.liczby["do sprawdzenia"]} · ryzyko: ${pods.liczby.ryzyko} · nie dotyczy: ${pods.liczby["nie dotyczy"]}`;
  if (box.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;  // nie przerywaj pisania
  const grupy = {};
  for (const p of A.checklista) (grupy[p.obszar] = grupy[p.obszar] || []).push(p);
  box.innerHTML = Object.entries(grupy).map(([g, lista]) => `<div class="karta grupa-checklisty"><h2>${esc(g)}</h2>${lista.map((p) => `
    <div class="punkt" data-id="${p.id}">
      <div><div class="nazwa">${esc(p.nazwa)}</div><div class="gdzie">${p.opis ? esc(p.opis) + " · " : ""}${esc(p.gdzie)}</div></div>
      <div>${p.automatyczny ? `<span class="znacznik ${{ OK: "ok", ryzyko: "ryzyko", "do sprawdzenia": "uwaga" }[p.status] || ""}">${esc(p.status)} · auto</span>`
        : `<select data-status class="${p.status === "OK" ? "OK" : p.status === "ryzyko" ? "ryzyko" : ""}">${["do sprawdzenia", "OK", "ryzyko", "nie dotyczy"].map((s) => `<option ${s === p.status ? "selected" : ""}>${s}</option>`).join("")}</select>`}</div>
      <input data-uwagi placeholder="uwagi" value="${esc(p.uwagi)}"></div>`).join("")}</div>`).join("");
}

// ---------- KROK 6: WZ ----------
// kolejność i numeracja jak w formularzu z Dz.U. 2024 poz. 351
const POLA_ZAMIERZENIA = [["organ", "1. Organ (np. Burmistrz Gminy Stęszew)"], ["funkcja", "7.1 / B.2. Nazwa inwestycji, funkcja budynku"],
  ["obecne", "7.4. Obecny sposób zagospodarowania terenu"], ["projektowane", "7.5. Projektowany sposób zagospodarowania"],
  ["pow_zabudowy", "7.6.1. Projektowana powierzchnia zabudowy [m²]"], ["pbc", "7.6.2. Projektowana pow. biologicznie czynna [m²]"],
  ["przeksztalcenie", "7.6.3. Powierzchnia podlegająca przekształceniu [m²]"], ["droga", "8. Obsługa komunikacyjna (dostęp do drogi)"],
  ["woda", "A.1.1. Woda"], ["scieki", "A.1.2. Ścieki"], ["wody_opadowe", "A.1.4. Wody opadowe"], ["energia", "A.1.5. Energia elektryczna"],
  ["gaz", "A.1.6. Gaz"], ["ogrzewanie", "A.1.7. Źródło ciepła"], ["odpady", "A.1.8. Odpady"], ["lacznosc", "A.1.9. Łączność"],
  ["lokale", "B.2.1. Liczba lokali mieszkalnych"], ["szer_elewacji", "B.4.1. Szerokość elewacji frontowej [m]"],
  ["pow_nadziemna", "B.4.2. Suma pow. kondygnacji nadziemnych [m²]"], ["kondygnacje", "B.4.3. Liczba kondygnacji nadziemnych"],
  ["wysokosc", "B.4.6. Wysokość budynku [m]"], ["wys_elewacji", "Wysokość górnej krawędzi elewacji frontowej [m]"],
  ["dach", "B.4.7 / B.5. Dach: rodzaj, kąt, kalenica"], ["odl_okna", "B.6. Odległość ściany z oknami od granicy [m]"],
  ["odl_bez_okien", "B.7. Odległość ściany bez okien od granicy [m]"]];

function rysujWz() {
  const pyt = $("#pytania-wz");
  pyt.innerHTML = STATUS.pytania_wz.map(([k, t]) => {
    const v = P.wz[k];
    return `<div class="pytanie" data-k="${k}"><p>${esc(t)}</p><div class="segment">
      <button data-v="tak" class="${v === true ? "wybrany" : ""}">Tak</button><button data-v="nie" class="${v === false ? "wybrany" : ""}">Nie</button>
      <button data-v="?" class="${v == null ? "wybrany" : ""}">Nie wiem</button></div></div>`;
  }).join("");
  const kw = A ? A.kwalifikacja : null;
  const wz = $("#wynik-wz");
  if (kw) {
    wz.className = "alert " + ({ mozliwe: "ok", niepotrzebne: "ok", ryzyko: "ryzyko" }[kw.wynik] || "ostrz");
    wz.innerHTML = `<b>${esc(kw.tytul)}</b><br>${esc(kw.opis)}` + ((kw.podstawa || []).length ? `<br><span class="male">Podstawa: ${esc(kw.podstawa.join("; "))}</span>` : "");
  }
  else wz.textContent = "";
  const box = $("#pola-zamierzenia");
  if (!box.dataset.zbudowane) {
    box.innerHTML = POLA_ZAMIERZENIA.map(([k, t]) => `<label class="pole">${esc(t)}<input data-k="${k}"></label>`).join("");
    box.dataset.zbudowane = "1";
    box.addEventListener("input", (e) => { const k = e.target.dataset.k; if (k) { P.zamierzenie[k] = e.target.value; zmiana({ przeliczaj: false }); } });
  }
  const pod = A ? { pow_zabudowy: A.wynik.max_zabudowa && `maks. ${fmt(A.wynik.max_zabudowa, 0)}`, pbc: A.wynik.min_pbc && `min. ${fmt(A.wynik.min_pbc, 0)}`,
    pow_nadziemna: A.wynik.max_calkowita && `maks. ${fmt(A.wynik.max_calkowita, 0)}` } : {};
  for (const inp of $$("input", box)) {
    if (inp !== document.activeElement) inp.value = P.zamierzenie[inp.dataset.k] || "";
    inp.placeholder = pod[inp.dataset.k] || "";
  }
}

// ---------- eksport ----------
async function eksportuj(typ, przycisk) {
  if (!P.dzialka) { toast("Najpierw wybierz działkę.", "blad"); return; }
  await zajety(przycisk, async () => {
    const odp = await api("/api/eksport/" + typ, { metoda: "POST", dane: P, plik: true });
    const blob = await odp.blob();
    const cd = odp.headers.get("Content-Disposition") || "";
    const m = cd.match(/filename\*=UTF-8''([^;]+)/);
    const nazwa = m ? decodeURIComponent(m[1]) : "karta_dzialki." + typ;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = nazwa; document.body.appendChild(a); a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    toast("Pobrano " + nazwa, "ok");
  });
}

// ---------- panel boczny ----------
function rysujBoczne() {
  const b = $("#boczne");
  if (!A) { b.innerHTML = ""; return; }
  b.innerHTML = `<span class="male">Maks. pow. zabudowy</span><span class="liczba">${fmt(A.wynik.max_zabudowa, 0, "m²")}</span>
    <span class="male">Maks. pow. całkowita</span><span class="liczba">${fmt(A.wynik.max_calkowita, 0, "m²")}</span>
    <span class="male">${esc(A.podsumowanie.ocena)}</span>`;
}

function rysujWszystko() {
  odswiezNaglowek();
  rysujDzialke();
  rysujTabeleWskaznikow();
  rysujZalozenia();
  rysujAnalize();
  rysujOtoczenie();
  rysujChecklisty();
  rysujWz();
  rysujBoczne();
  warstwaDz1 = rysujNaMapie(mapa1, warstwaDz1, false);
  if ($("#krok-otoczenie").classList.contains("aktywny")) rysujNaMapie2(false);
}

// ---------- przeciągnij i upuść ----------
function strefaUpuszczania(etykieta, input, fn) {
  input.addEventListener("change", () => { if (input.files[0]) fn(input.files[0]); input.value = ""; });
  ["dragenter", "dragover"].forEach((t) => etykieta.addEventListener(t, (e) => { e.preventDefault(); etykieta.classList.add("nad"); }));
  ["dragleave", "drop"].forEach((t) => etykieta.addEventListener(t, (e) => { e.preventDefault(); etykieta.classList.remove("nad"); }));
  etykieta.addEventListener("drop", (e) => { const f = e.dataTransfer.files[0]; if (f) fn(f); });
}

// ---------- start ----------
async function start() {
  try { STATUS = await api("/api/status"); }
  catch (e) { document.body.innerHTML = `<div class="alert ryzyko" style="margin:40px">${esc(e.message)}</div>`; return; }
  $("#zastrzezenie").textContent = STATUS.zastrzezenie;
  $("#zastrz-wz").textContent = STATUS.zastrzezenie_wz;

  $$(".kroki button[data-krok]").forEach((b) => b.addEventListener("click", () => pokazKrok(b.dataset.krok)));
  $("#form-szukaj").addEventListener("submit", (e) => {
    e.preventDefault();
    const q = $("#pole-szukaj").value.trim();
    if (!q) return;
    zajety($("#form-szukaj button"), async () => pokazWynikiSzukania((await api("/api/uldk?q=" + encodeURIComponent(q))).dzialki));
  });
  $("#wybor-frontu").addEventListener("change", (e) => ustawFront(+e.target.value));
  $("#btn-dolacz").addEventListener("click", () => ustawTrybLaczenia(!trybLaczenia));
  $("#btn-anuluj-laczenie").addEventListener("click", () => ustawTrybLaczenia(false));
  $("#skladowe").addEventListener("click", (e) => {
    const b = e.target.closest("[data-usun-skladowa]"); if (b) usunSkladowa(b.dataset.usunSkladowa);
  });
  strefaUpuszczania($("#drop-dxf"), $("#plik-dxf"), wczytajDxf);
  strefaUpuszczania($("#drop-pdf"), $("#plik-pdf"), (f) => wczytajPdf(f));
  $$("[data-testpdf]").forEach((b) => b.addEventListener("click", () => wczytajPdf(b.dataset.testpdf)));
  $$("[data-testdxf]").forEach((b) => b.addEventListener("click", () => wczytajDxf(b.dataset.testdxf)));

  $("#odsuniecia").addEventListener("input", (e) => {
    const i = e.target.dataset.krawedz; if (i === undefined) return;
    const r = P.zalozenia.odsuniecia_reczne = P.zalozenia.odsuniecia_reczne || {};
    if (e.target.value.trim() === "") delete r[i]; else r[i] = e.target.value.trim();
    zmiana();
  });
  $("#odsuniecia").addEventListener("focusout", () => setTimeout(rysujAnalize, 300));
  $("#lista-checklisty").addEventListener("change", (e) => {
    const el = e.target.closest(".punkt"); if (!el) return;
    const id = el.dataset.id, r = P.checklista[id] = P.checklista[id] || {};
    if (e.target.matches("[data-status]")) r.status = e.target.value;
    if (e.target.matches("[data-uwagi]")) r.uwagi = e.target.value;
    zmiana();
  });
  $("#pytania-wz").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    const k = b.closest(".pytanie").dataset.k;
    P.wz[k] = b.dataset.v === "tak" ? true : b.dataset.v === "nie" ? false : null;
    zmiana();
    rysujWz();
  });
  $$("[data-eksport]").forEach((b) => b.addEventListener("click", () => eksportuj(b.dataset.eksport, b)));
  $("#btn-mpzp").addEventListener("click", (e) => {
    if (!A || !A.mapa.dzialka.length) { toast("Potrzebna działka w układzie państwowym (z ULDK lub DXF z georeferencją).", "blad"); return; }
    zajety(e.currentTarget, async () => {
      P.otoczenie.mpzp = await api("/api/mpzp", { metoda: "POST", dane: { punkty: P.dzialka.punkty, epsg: P.dzialka.epsg } });
      if (P.otoczenie.mpzp.jest_plan === true && P.wz.mpzp == null) P.wz.mpzp = true;
      zmiana(); rysujOtoczenie();
      if (mapa2 && P.otoczenie.mpzp.punkt_wgs) L.circleMarker(P.otoczenie.mpzp.punkt_wgs, { radius: 6, color: "#2f6fb0" }).bindTooltip("punkt sprawdzenia MPZP").addTo(mapa2);
    });
  });
  $("#btn-nmt").addEventListener("click", (e) => {
    if (!P.dzialka) { toast("Najpierw wybierz działkę.", "blad"); return; }
    zajety(e.currentTarget, async () => { P.otoczenie.teren = await api("/api/nmt", { metoda: "POST", dane: { punkty: P.dzialka.punkty, epsg: P.dzialka.epsg } }); zmiana(); rysujOtoczenie(); });
  });

  $("#btn-demo").addEventListener("click", (e) => zajety(e.currentTarget, async () => {
    if (P.dzialka && !confirm("Zastąpić bieżący projekt przykładem?")) return;
    ustawTrybLaczenia(false);
    P = await api("/api/demo"); PDF = null; rysujPdf(); zmiana(); await przelicz();
    if (mapa1 && P.dzialka.wgs.length) mapa1.fitBounds(L.polygon(P.dzialka.wgs).getBounds(), { maxZoom: 19 });
    toast("Wczytano projekt przykładowy (dane fikcyjne).", "ok");
  }));
  $("#btn-nowy").addEventListener("click", () => {
    if (P.dzialka && !confirm("Zacząć nowy projekt? Niezapisane zmiany zostaną utracone.")) return;
    ustawTrybLaczenia(false);
    P = nowyProjekt(); A = null; PDF = null; rysujPdf(); $("#wyniki-szukaj").innerHTML = ""; $("#dxf-wybor").innerHTML = "";
    zmiana(); rysujWszystko(); pokazKrok("dzialka");
  });
  $("#btn-zapisz").addEventListener("click", (e) => eksportuj("json", e.currentTarget));
  $("#plik-projekt").addEventListener("change", async (e) => {
    const f = e.target.files[0]; e.target.value = "";
    if (!f) return;
    try {
      const d = JSON.parse(await f.text());
      if (typeof d !== "object" || d === null || !("wskazniki" in d || "dzialka" in d)) throw new Error("To nie jest plik projektu tej aplikacji.");
      P = { ...nowyProjekt(), ...d }; delete P._program;
      zmiana(); await przelicz(); toast("Otwarto projekt " + f.name, "ok");
    } catch (err) {
      toast("Nie udało się otworzyć pliku projektu: " + (err instanceof SyntaxError ? "plik jest uszkodzony albo to nie jest plik JSON z tej aplikacji." : err.message), "blad");
    }
  });

  inicjujMapy();
  const zapis = wczytajLokalnie();
  if (zapis) P = { ...nowyProjekt(), ...zapis };
  rysujWszystko();
  await przelicz();
  if (mapa1 && A && A.mapa.dzialka.length) mapa1.fitBounds(L.polygon(A.mapa.dzialka).getBounds(), { maxZoom: 19 });
  const krok = location.hash.slice(1);
  if ($("#krok-" + krok)) pokazKrok(krok);
}

document.addEventListener("DOMContentLoaded", start);
