# Plan izrade — Energetski svesno raspoređivanje AI poslova

| Naziv | Vrednost |
|---|---|
| Repozitorijum / projekat | `ai-energy-scheduler` (naziv repozitorijuma i naslov u `README.md`) |
| Vidljivost | **javni** GitHub repozitorijum, koristi se kao portfolio; u repozitorijum ne ulaze lični podaci, tajni ključevi ni podaci čija licenca ne dozvoljava objavljivanje |
| Jezik dokumentacije | srpski (latinica), uključujući `README.md` |
| Git commitovi | poruke na **engleskom**, bez oznaka AI autorstva (npr. bez `Co-Authored-By`) |
| Naziv aplikacije u UI-ju | AI Energy Scheduler |
| Naslov projekta | Energetski svesno raspoređivanje AI poslova |

Ovaj dokument je pregled plana. Svaka faza ima svoj fajl u `tasks/` sa zadacima i kriterijumima prihvatanja, tako da se može predati AI coding agentu kao zasebna celina.

**Izvori zahteva** (svi u `docs/zadatak/`):

- `projektni_zadatak_rasporedjivanje_AI_poslova.md` — šta sistem mora da radi.
- `izvori_podataka_za_projekat.md` — odakle se uzimaju ulazni podaci.
- `UI_slike/` — **obavezan izgled** svake stranice:
  - `dashboard.png` — Dashboard
  - `podesavanja.jpeg` — Podešavanja
  - `rezultati_simulacije.jpeg` — Rezultati
  - `izvestaj_simulacije.jpeg` — Izveštaj
  - `o_aplikaciji.jpeg` — O aplikaciji
- `AI_Energy_Scheduler_UI_Specifikacija.md` — ponašanje, stanja, boje, tipografija, dimenzije i pravila jednostavnosti UI-ja.

### Pravilo prioriteta

Kada se izvori razlikuju, važi sledeći redosled:

1. **Projektni zadatak:** šta sistem radi. Ništa što zadatak ne definiše se ne implementira, čak i ako postoji na slici.
2. **Odluke u ovom planu** (§1).
3. **Slike u `docs/zadatak/UI_slike/`:** raspored, sekcije, tekstovi, ikone i elementi na stranici.
4. **UI specifikacija:** boje, tipografija, dimenzije, stanja i ponašanje kontrola, kao i sve što slike ne pokazuju.

Sve što nije definisano u dokumentima ili u odlukama ispod se **ne izmišlja**, već se upisuje u sekciju „Otvorena pitanja“ i dogovara.

---

## 1. Usvojene odluke

Odluke donete u dogovoru sa autorom projekta. Agenti ih ne menjaju.

### 1.1. Tehnologija

| Stavka | Odluka | Izvor |
|---|---|---|
| Jezik | Python 3.x | UI specifikacija §2.1 |
| UI | NiceGUI, Tailwind klase, jedan `theme.css` | UI specifikacija §2.1 |
| Grafikoni | ECharts kroz NiceGUI (`ui.echart`) — jedna biblioteka | UI specifikacija §2.1, §20 |
| Ikone | Material ikone koje NiceGUI već podržava | UI specifikacija §2.1 |
| Ilustracije | PNG fajlovi koje autor dostavlja prema `tasks/ilustracije_promptovi.md` | dogovor sa autorom |
| Platforma | samo desktop (ciljno 1536 × 1024 px), srpski latinica | UI specifikacija §1, §5 |

### 1.2. Domenski model i pravila

| Pravilo | Odluka |
|---|---|
| Vremenski korak | 1 sat (svi izvori i UI rade sa satnim podacima). |
| Trajanje perioda | jedan ili više dana (projektni zadatak §2), bira se kao opseg datuma od–do. |
| Skala sistema | nivo iz Dashboard slike: osnovna potrošnja reda ~400–600 kW, poslovi reda ~50–400 kW, PV reda ~1000 kW, limit mreže reda ~1000 kW. Tačne vrednosti se utvrđuju u fazi 01. |
| Višak solarne energije | **gubi se** (nema baterije ni izvoza; ne smanjuje trošak). |
| Prekid posla | posao se **ne prekida**; izvršava se u jednom neprekidnom bloku. Prekidivi poslovi su u zadatku navedeni samo kao proširenje. |
| Vremenski prozor posla | početak `s` mora zadovoljiti `s ≥ najranije pokretanje` i `s + trajanje ≤ rok`. |
| Tip posla | Trening modela, Batch obrada ili Evaluacija (UI specifikacija §12). |
| Podaci | **realni podaci** iz izvora navedenih u `izvori_podataka_za_projekat.md` gde god su dostupni. Osnovna potrošnja data centra i AI poslovi su sopstveni simulacioni model, kako preporučuje isti dokument. |

### 1.3. Energetski bilans (za svaki sat `t`)

```
opterećenje(t)       = osnovna(t) + Σ snaga poslova koji rade u satu t
solar_iskorišćen(t)  = min(PV(t), opterećenje(t))
iz_mreže(t)          = max(0, opterećenje(t) − PV(t))
trošak(t)            = iz_mreže(t) [kWh] × cena(t) [€/kWh]
CO₂(t)               = iz_mreže(t) [kWh] × faktor(t) [g/kWh]
PV(t)                = profil_po_kWp(t) × instalisana_snaga [kWp]
```

### 1.4. Pokazatelji (projektni zadatak §2, „Očekivani rezultati“)

| Pokazatelj | Formula | Bolje je |
|---|---|---|
| Ukupan trošak energije | Σ trošak(t) [€] | manje |
| Iskorišćenost solarne energije | Σ solar_iskorišćen(t) / Σ PV(t) × 100 [%] (ako je Σ PV = 0, prikazati „—“) | više |
| Emisija CO₂ | Σ CO₂(t) / 1000 [kg] | manje |
| Vršna snaga iz mreže | max iz_mreže(t) [kW] | manje |
| Nezavršeni poslovi | broj poslova bez dodeljenog termina u roku | manje |

Promena iskorišćenosti solara između dva rasporeda se izražava u **procentnim poenima (pp)**. Ostale promene se izražavaju u %.

- Ako je vrednost naivnog rasporeda 0 (npr. trošak 0 € ili 0 nezavršenih poslova), procentualna promena se ne računa i prikazuje se kao „—“.
- Ako se vrednosti dva rasporeda ne razlikuju, promena nije ni povoljna ni nepovoljna (neutralna oznaka): siva (`--text-muted`, badge na `--bg-surface-muted`), bez strelice, npr. „0 %“ ili „0 pp“.
- Ako Greedy ostavi poslove neraspoređene, njegov trošak i CO₂ su manji delom i zato što ti poslovi nisu potrošili energiju, dok naivni raspored uvek pokreće sve poslove. Tekstovi rezultata to moraju reći (faza 04, 4.5).

### 1.5. Algoritmi

**Naivni raspored:** svaki posao počinje u svom najranijem vremenu pokretanja. Limit mreže se **ignoriše**. Ako se limit probije, to se vidi u vršnoj snazi, a posao se ne broji kao nezavršen.

**Greedy raspored** (projektni zadatak §2, „Način obrade“):

1. Poslovi se sortiraju **po roku rastuće (EDF)**. Kod istog roka ide prvo posao sa većom energijom (snaga × trajanje), a zatim po ID-u, radi determinizma.
2. Za svaki posao razmatraju se svi dozvoljeni počeci u okviru njegovog prozora.
3. Početak je **izvodljiv** ako ni u jednom satu izvršavanja `iz_mreže(t)` (uz već raspoređene poslove) ne prelazi maksimalnu snagu iz mreže.
4. Za svaki izvodljiv početak računa se **dodatni trošak**: Σ [iz_mreže_novo(t) − iz_mreže_staro(t)] × cena(t).
5. Bira se početak sa najmanjim dodatnim troškom. Kod jednakog troška bira se **raniji početak**.
6. Ako nema izvodljivog početka, posao je **nezavršen** (neraspoređen).
7. Izabrani termin se upisuje i opterećenje se ažurira pre obrade sledećeg posla.

Oba algoritma se uvek izvršavaju nad istim ulaznim podacima i istim periodom (UI specifikacija §13).

### 1.6. Scenariji (projektni zadatak §2)

Nazivi i opisi su sa slike Podešavanja.

| id | Naziv | Opis | Period | Skup poslova |
|---|---|---|---|---|
| `visok_solar` | Dan sa visokim solarnim prinosom | Visoka dostupnost solarne energije, povoljan za optimizaciju troškova. | unapred izabran sunčan dan | osnovni |
| `nizak_solar` | Dan sa smanjenim solarnim prinosom | Niži solarni prinos zbog oblačnosti, veći oslonac na mrežu. | unapred izabran oblačan dan | osnovni |
| `mnogo_poslova` | Povećan broj poslova i kratki rokovi | Veće opterećenje i stroži rokovi, test performansi raspoređivanja. | unapred izabran tipičan dan | povećan, sa kratkim rokovima |

Scenario **predlaže** period. Korisnik može ručno promeniti period nakon izbora scenarija.

### 1.7. Šta korisnik može da menja (projektni zadatak §3)

| Zahtev iz zadatka | Kako je pokriveno |
|---|---|
| Maksimalna snaga iz mreže | polje na Dashboard-u i Podešavanjima |
| Instalisana snaga solarne elektrane | polje na Dashboard-u i Podešavanjima |
| Profil solarne proizvodnje | izbor perioda (drugi dan znači drugi realni profil) i instalisana snaga |
| Cena električne energije | izbor perioda (drugi dan znači druge realne satne cene) |
| Karakteristike AI poslova | „Lista AI poslova“ na stranici Podešavanja (dodavanje, izmena, brisanje) |

**What-if analiza** (projektni zadatak §3: „menjanje parametara i ponovno pokretanje simulacije“) radi se kroz red parametara na Dashboard-u i dugme „Pokreni simulaciju“. Zasebna what-if kartica sa sliderima se ne pravi, jer bi ponavljala ista dva polja (§1.9).

Ne dodaju se opcije koje zadatak ne definiše. Zato je sa slike Podešavanja **izbačena cela sekcija „Ograničenja i opcije“**: prekidač limita mreže, „Korišćenje solarnih podataka iz profila“, „Optimizacija troškova“, „Minimizacija emisije CO₂“ i „Poštovanje prioriteta poslova“.

### 1.8. Stranice aplikacije

| Stranica | Ruta | Referentna slika | Faza |
|---|---|---|---|
| Dashboard (početna) | `/` | `dashboard.png` | 06 |
| Podešavanja | `/podesavanja` | `podesavanja.jpeg` | 07 |
| Rezultati | `/rezultati` | `rezultati_simulacije.jpeg` | 08 |
| Izveštaj | `/izvestaj` | `izvestaj_simulacije.jpeg` | 09 |
| O aplikaciji | `/o-aplikaciji` | `o_aplikaciji.jpeg` | 10 |

### 1.9. Odluke o izgledu (razrešene razlike između slika i specifikacije)

| Tema | Odluka |
|---|---|
| Boje | **UI specifikacija §3** važi svuda, i kada slika pokazuje drugu boju. Solarna proizvodnja je uvek žuta `#FFB82E` (na slici Rezultata je zelena). Tipovi poslova: Trening modela `#3485E8`, Batch obrada `#20B66A`, Evaluacija `#9147D5`, neraspoređen `#E55353` (na slikama Podešavanja i Rezultata su trening i obrada zamenjeni). Izuzetak je badge „Spremna za simulaciju“: zelen je, kao na slici Dashboard-a, iako ga UI specifikacija §7 navodi kao „neutralnu/plavu“ oznaku (plava je već „Simulacija u toku...“). |
| Font | **Segoe UI** (fallback Arial, sans-serif), a ne Inter iz UI specifikacije §4.1. Aplikacija ne učitava Inter, pa se on koristio samo ako je slučajno dostupan na računaru (instaliran ili ubačen preko ekstenzije pregledača). Sa Inter-om je na 1536 × 1024 tekst perioda na Dashboard-u bio isečen, promena na KPI karticama prelazila je ispod vrednosti, a tekst u Gantt trakama dodirivao je ivice. Izgled se proverava fontom Segoe UI. Vrednost je u `app/styles/theme.css` (`--font-family`). |
| Jedinica snage | **kW svuda**: limit mreže, instalisana solarna snaga, snaga poslova, vršna snaga, solarna proizvodnja i opterećenje. Slike prikazuju instalisanu solarnu snagu u MW („1,0 MW“), ali se ona unosi i prikazuje u kW („1.500 kW“), kako bi jedinica bila ista u celoj aplikaciji (UI specifikacija §19). |
| Format brojeva | **srpski** po UI specifikaciji §19 (`412,50 €`, `1.054,7 kg`, `87,6 %`), iako slike koriste engleski format. |
| Nazivi | ujednačeni na svim stranicama: „Naivni“ / „Greedy“ (ne „Naive“, „Optimizovani“, „Početni raspored“); „Nezavršeni poslovi“ (ne „Neizvršenih poslova“); „Instalisana solarna snaga“ (ne „Instalirana“); „Poređenje algoritama“ (ne „Poređenje rasporeda“); „Iskorišćenost solarne energije“ (ne „Solarno korišćenje“); statusi tačno kao u UI specifikaciji §7. |
| Vremenska osa | ista na svim grafikonima (bilans, cena, Gantt) i na obe stranice: za jedan dan od **00:00 do 24:00**, oznake na 4 sata, kao na slici Rezultata (slika Dashboard-a ide do 23:00). Tačke linijskih grafikona su na početku sata (00:00 … 23:00), a posao sa rokom 24 završava se u 24:00. Za period od više dana (odluka autora): linijski grafikoni (bilans, cena) su po jedan dan široki koliko i kartica, pa se kroz period skroluje vodoravno; oznake na osi ostaju na 4 sata, ponoć svakog dana je isprekidana vertikalna linija, a datum je za 2 dana na samoj osi u ponoć („14.06. 00:00“), a za više od 2 dana u redu datuma iznad grafikona („13.06.2023“ …). Osa Y je van skrola i uvek vidljiva. Gantt za više dana ima po jednu oznaku na početku svakog dana („13.06.“, „14.06.“ …), 24 px po satu (najmanje 576 px) i vodoravni skrol, a kolona sa nazivima poslova ostaje na mestu. Detalji su u `06_dashboard.md` §6.4–6.6. Tooltip uvek prikazuje datum i vreme (`fmt_datetime`, npr. „13.06.2023 14:00“), i za jedan dan. Ponoć na kraju dana je u tooltip-u početak sledećeg dana (posao na dan 13.06. sa rokom 24: „Rok: 14.06.2023 00:00“), iako traka Gantt-a i osa pišu „24:00“, jer su 24:00 i 00:00 isto vreme. |
| Veličine u sidebar-u | referenca je slika `dashboard.png` (ostale slike imaju malo krupnije elemente), a ne UI specifikacija §6: unutrašnji razmak sidebar-a 8 px (§6: 12 px), stavka navigacije visoka 44 px (§6: 42 px) sa razmakom 16 px levo i desno (§6: 10 px), ikona 22 px (§6: 18 px), razmak ikona–tekst 16 px (§5.4: 8 px), tekst stavke 15 px / 400, a aktivne stavke 15 px / 600 (§6: 13 px / 500). Logo se prikazuje u okviru 120 × 80 px (`ilustracije_promptovi.md`: ≈ 96 × 64 px), jer fajl ima prazne ivice, pa je vidljivi znak iste veličine kao na slici. Tekst pri dnu je 14 px, prored 1,55 (`05_ui_osnova.md` §5.3: 12–13 px), a ispod njega je 80 px praznog prostora. Širina ostaje 190 px (§6, `05_ui_osnova.md` §5.3), iako je na slici 182 px. Vrednosti su u `app/styles/theme.css`. |
| Ista komponenta na svim stranicama | komponenta koja se pojavljuje na više stranica (dugme „Pokreni simulaciju“, izbor perioda, polja za kW, potvrdni dijalog, kartice, badge-ovi, dugmad) izgleda i radi **isto na svakoj stranici**, bez varijanti po stranici. Stranice koriste zajedničku komponentu i klase iz `app/styles/theme.css`, a ne svoju kopiju. Razlikuju se samo mesto i širina na stranici, kada ih slika tako pokazuje. |
| Dugme „Pokreni simulaciju“ | visoko 54 px na Dashboard-u i na Podešavanjima, kao na slikama `dashboard.png` i `podesavanja.jpeg` (UI specifikacija §8: 40 px). To je ista komponenta na obe stranice (isti font, ikona, spinner, tekst „Simulacija u toku...“ i disabled stanje). Na Dashboard-u je preko cele širine svoje kartice u redu parametara, a na Podešavanjima je poravnato desno ispod liste poslova. Ostala dugmad ostaju po §8 i §17. Vrednost je u `app/styles/theme.css` (`--run-button-height`). |
| Polje za kW | na Dashboard-u ide preko cele širine svoje kartice u redu parametara (odluka autora), iako je na slici `dashboard.png` uže od kartice. Na Podešavanjima ide preko cele kolone, kao na slici `podesavanja.jpeg`. To je ista komponenta na obe stranice, razlikuje se samo širina. Vrednosti su u `app/styles/theme.css` (`.param-card > .kw-input`, `.param-column .kw-input`). |
| Ilustracija u kartici „Zaključak“ (Dashboard) | `zakljucak_kartica.png` se prikazuje u okviru 240 × 168 px (`ilustracije_promptovi.md`: ≈ 200 × 140 px), uz donju desnu ivicu kartice. Fajl ima prazan gornji deo, pa je vidljivi crtež približno iste veličine kao na slici, isto kao kod logotipa u sidebar-u. Vrednosti su u `app/styles/theme.css` (`--conclusion-image-width`, `--conclusion-image-height`). |
| Zupčanik u zaglavlju Dashboard-a | vodi na stranicu Podešavanja. Na ostalim stranicama ga nema, kao ni na slikama. |
| Elementi koji nisu na slici | ne dodaju se, čak i ako ih UI specifikacija pominje. Izuzetak su stanja iz UI specifikacije §18 (prazan prikaz, spinner, greška), poruke o upozorenjima (faza 04, 4.3) i natpis o dostupnim podacima kod izbora perioda (red ispod), jer ih statična slika ne može prikazati ili su potrebni da korisnik razume ograničenje. Izuzetak je i tabela „Raspored poslova“ na Rezultatima, koju traži projektni zadatak (red „Tabela „Raspored poslova“ (Rezultati)“ niže). Izuzetak je i legenda tipova poslova u kartici Gantt-a (odluka autora, `06_dashboard.md` §6.6), da bi se znalo šta koja boja trake predstavlja, kao kod energetskog bilansa. |
| Dostupni podaci | Realni podaci postoje samo za 2023. godinu (PVGIS nema novije satne podatke), pa slike sa 2025. godinom nisu moguće. Ispod izbora perioda (Dashboard i Podešavanja) stoji mali sivi natpis (`--text-muted`) „Dostupni podaci: 2023.“, kako bi bilo jasno zašto se ne mogu izabrati drugi datumi. Datumi se ne preslikavaju na druge godine. |
| What-if kartica (Dashboard) | **ne pravi se**, iako je na slici i u UI specifikaciji §14. PV snaga i limit mreže se menjaju samo u redu parametara (§1.7). Donji red Dashboard-a ima samo karticu „Zaključak“ preko cele širine. |
| „Moguće integracije“ | kartica se **ne pravi** ni na Dashboard-u ni na O aplikaciji, iako je na obe slike i u UI specifikaciji §16. Aplikacija prikazuje samo ono što je implementirano. Na O aplikaciji „Tehnologije“ zauzima ceo donji red. |
| Logotipi tehnologija (O aplikaciji) | prikazuju se zvanični SVG fajlovi onakvi kakvi jesu, bez bojenja (ni CSS maskom ni filterom). Zvanični NiceGUI logo je crn, pa je na stranici crn, iako je na slici `o_aplikaciji.jpeg` plav. Oznaka „Ograničenja snage mreže“ ima ikonu `cell_tower` (`10_o_aplikaciji.md` §10.2). |
| Tabela „Raspored poslova“ (Rezultati) | **dodaje se**, iako je nema na slici `rezultati_simulacije.jpeg`. Bez nje stranica Rezultati samo ponavlja deo Dashboard-a (iste KPI vrednosti i ista četiri grafikona). Projektni zadatak §3 traži da se rezultati prikažu „pomoću grafikona i tabela“, uz uporedni prikaz naivnog i optimizovanog rasporeda. Tabela ispod grafikona, preko cele širine, za svaki posao prikazuje termin u naivnom i u Greedy rasporedu i status. Izgleda kao tabela poslova na Podešavanjima. Detalji su u `08_rezultati.md` §8.6. |
| Primeri brojeva na slikama | samo ilustracija formata; sve vrednosti dolaze iz simulacije. |

---

## 2. Arhitektura i struktura projekta

```text
ai-energy-scheduler/
├── main.py                      # pokretanje NiceGUI aplikacije
├── requirements.txt
├── README.md                    # pokretanje, struktura, izvori podataka
├── data/
│   ├── raw/                     # originalni preuzeti fajlovi (PVGIS, cene, CO₂)
│   ├── processed/               # očišćen satni CSV koji aplikacija čita
│   ├── jobs/                    # skupovi AI poslova (osnovni, povećani)
│   └── README.md                # izvor, datum preuzimanja, licenca, transformacije
├── scripts/                     # jednokratne skripte za preuzimanje i obradu podataka
├── simulation/                  # poslovna logika, bez ikakvog UI koda
│   ├── models.py                # Job, SimulationParams, HourlyInputs, ScheduleResult, SimulationResult
│   ├── data_loader.py           # učitavanje i validacija podataka za period
│   ├── balance.py               # energetski bilans po satu
│   ├── metrics.py               # pokazatelji i poređenje
│   ├── schedulers.py            # naive_schedule, greedy_schedule
│   ├── scenarios.py             # definicije tri scenarija
│   ├── conclusions.py           # tekstovi zaključka i detaljne analize iz rezultata
│   ├── formatting.py            # srpski format brojeva, datuma i vremena (koriste ga i conclusions.py i app/)
│   └── runner.py                # run_simulation(params) → SimulationResult (oba algoritma)
├── app/                         # UI (UI specifikacija §2.2)
│   ├── layout.py, state.py, report_pdf.py
│   ├── pages/ (dashboard, settings, results, report, about)
│   ├── components/ (sidebar, page_header, kpi_card, charts, form_controls)
│   ├── assets/images/           # ilustracije (tasks/ilustracije_promptovi.md)
│   ├── assets/fonts/            # font za PDF
│   └── styles/theme.css
└── tests/                       # pytest testovi za simulation/
```

**Ključno pravilo:** UI poziva samo `simulation.runner.run_simulation(...)` i prikazuje rezultat. Proračuni se nikada ne kopiraju u UI (UI specifikacija §2.3, §20).

---

## 3. Faze

| # | Fajl | Sadržaj | Zavisi od |
|---|---|---|---|
| 01 | `01_podaci.md` | istraživanje izvora, preuzimanje i priprema realnih podataka, model osnovne potrošnje i AI poslova | — |
| 02 | `02_model_i_bilans.md` | modeli podataka, učitavanje, energetski bilans, pokazatelji | 01 |
| 03 | `03_algoritmi.md` | naivni i greedy raspored | 02 |
| 04 | `04_scenariji_i_runner.md` | tri scenarija, `run_simulation`, tekstovi zaključka, provera bez UI-ja | 03 |
| 05 | `05_ui_osnova.md` | tema, layout, sidebar, rutiranje, stanje, formatiranje, zajedničke komponente | 04 |
| 06 | `06_dashboard.md` | Dashboard prema `dashboard.png` | 05 |
| 07 | `07_podesavanja.md` | Podešavanja prema `podesavanja.jpeg` | 05 |
| 08 | `08_rezultati.md` | Rezultati prema `rezultati_simulacije.jpeg` | 06 |
| 09 | `09_izvestaj.md` | Izveštaj i PDF prema `izvestaj_simulacije.jpeg` | 06 |
| 10 | `10_o_aplikaciji.md` | O aplikaciji prema `o_aplikaciji.jpeg` | 05 |
| 11 | `11_testiranje_i_predaja.md` | provera kroz tri scenarija, what-if, vizuelna provera prema slikama, README | sve |
| — | `ilustracije_promptovi.md` | promptovi za AI agente koji prave ilustracije; autor postavlja fajlove u `app/assets/images/` | pre faza 05–10 |
| — | `promptovi/` | uputstvo i šablon za pravljenje promptova, gotovi promptovi za predaju faza AI agentu i prompt za testiranje faze | pre i posle svake faze |

Fajl `ilustracije_promptovi.md` i folder `promptovi/` su **lokalni radni fajlovi**. Nalaze se u `.gitignore` i ne objavljuju se u repozitorijumu. Ilustracije koje su po njima napravljene nalaze se u `app/assets/images/`.

Faze 01–04 se rade bez UI-ja i završavaju se tek kada se rezultati mogu proveriti iz komandne linije. Tek tada počinje UI. Dok ilustracije ne budu dostavljene, UI faze koriste prazan prostor istih dimenzija na njihovom mestu, a ne zamenske slike.

### Kako se proverava izgled (važi za faze 06–10)

1. Aplikacija se pokreće i stranica se otvara u prozoru 1536 × 1024 px (UI specifikacija §5.1), sa pokrenutom simulacijom scenarija „Dan sa visokim solarnim prinosom“.
2. Pravi se screenshot stranice i poredi sa referentnom slikom, sekciju po sekciju, prema kontrolnoj listi u fajlu faze.
3. Svako odstupanje mora biti ili ispravljeno, ili navedeno u §1.9 kao usvojena odluka.

---

## 4. Otvorena pitanja

Ova pitanja nisu definisana u dokumentima. Agent ih ne rešava sam, već ih postavlja autoru kada dođe do faze u kojoj su potrebna.

| # | Pitanje | Faza | Status |
|---|---|---|---|
| OP-1 | Tačne vrednosti osnovne potrošnje (profil po satu) na nivou Dashboard skale. | 01 | **rešeno:** 400 → 580 kW (00–18 h), pa do 430 kW (23 h); `data/README.md` §4 |
| OP-2 | Broj poslova u osnovnom skupu (dokument o podacima predlaže 20–30) i u povećanom skupu za scenario 3 (dokument pominje 10, 20 ili 50). | 01 | **rešeno:** 25 poslova (`osnovni.csv`) i 50 poslova (`povecan_kratki_rokovi.csv`); `data/README.md` §5 |
| OP-3 | Koji konkretni datumi se koriste za tri scenarija (zavisi od dostupnih podataka; slike prikazuju 2025, ali to je samo primer). | 01 | **rešeno:** 13. 6. 2023. (visok solar), 15. 6. 2023. (nizak solar), 9. 6. 2023. (mnogo poslova); `data/README.md` §6 |
| OP-4 | Kako se AI poslovi definišu kada period traje više dana (ponavljanje dnevnog skupa ili poseban skup za ceo period). | 04 | **rešeno:** dnevni skup se **ponavlja svakog dana** perioda. Svaki dan dobija svoju kopiju poslova sa istim satima dolaska i roka u okviru tog dana (za 2 dana osnovni skup daje 50 poslova). Scenariji opisuju tipičan dan data centra, pa više dana znači više takvih dana zaredom. Detalji su u `04_scenariji_i_runner.md` §4.2. |
| OP-5 | Ako neki realni izvor nije besplatno dostupan: koja zamena (drugi izvor ili simulacija)? | 01 | **rešeno:** cena iz Embera (podaci ENTSO-E) umesto SEEPEX-a; CO₂ izračunat iz ENTSO-E proizvodnje i IPCC faktora životnog ciklusa umesto Electricity Maps; `data/README.md` §1 |
| OP-6 | Podrazumevane vrednosti limita mreže i instalisane PV snage (slike prikazuju 1000 kW i 1,0 MW). | 04 | **rešeno:** limit mreže 1000 kW, instalisana solarna snaga 1500 kW (snaga se svuda izražava u kW, §1.9). Cilj je manje energije iz mreže i veća iskorišćenost solara: sa 1000 kW naivni raspored već iskoristi 98 % solara pa se efekat ne vidi, a sa 1500 kW u sunčan dan (13. 6. 2023.) Greedy uzima 7 % manje energije iz mreže (solar 90 → 100 %), bez nezavršenih poslova. Naivni raspored probija limit od 1000 kW u sva tri scenarija. |
| OP-7 | Kako tekstovi rezultata (Zaključak i stavka „Nezavršeni poslovi“, `04_scenariji_i_runner.md` §4.5) opisuju slučaj u kome nepokrenuti poslovi objašnjavaju **celu** razliku u trošku i emisiji, a ne samo deo. Primer, scenario „Dan sa smanjenim solarnim prinosom“ (15. 6. 2023, limit 1000 kW, PV 1500 kW): Greedy ostavlja 4 posla nepokrenuta (980 kWh), a zaključak navodi uštedu od 3,2 % i smanjenje emisije CO₂ za 4,8 % uz rečenicu „Deo razlike … potiče od 4 nepokrenuta posla“. Naivni raspored bez ta 4 posla košta 1.935,39 € i emituje 5.955,6 kg CO₂, a Greedy 1.970,46 € i 5.983,3 kg. Za isti obavljeni posao Greedy je, dakle, skuplji i ima veću emisiju. Ta formulacija je bila u skladu sa planom, ali u suprotnosti sa §1.4 i §4.5 („rezultat se ne sme ulepšavati“). Treba odlučiti da li se tekst menja i, ako se menja, na osnovu kog računa (bez izmišljanja procene troška nepokrenutih poslova). | 04 (tekstovi), 06 i 09 (prikaz) | **rešeno:** kada ima nezavršenih poslova, Zaključak ne koristi reč „ušteda“, nego navodi promene kao „manji / veći“, broj nepokrenutih poslova sa kWh i rečenicu „Zato ova razlika nije ušteda za isti obavljeni posao.“ Stavka „Nezavršeni poslovi“ to kaže istim rečima. Nema novog računa, pa se tekst slaže sa karticama pokazatelja. Detalji su u `04_scenariji_i_runner.md` §4.5. Na Izveštaju kartica troška tada ima naslov „Promena troškova“ (ne „Ušteda u troškovima“) i tekst „… manje u odnosu na naivni raspored“, a boja, strelica i procenat ostaju kao u povoljnom slučaju (`09_izvestaj.md` §9.3). |
