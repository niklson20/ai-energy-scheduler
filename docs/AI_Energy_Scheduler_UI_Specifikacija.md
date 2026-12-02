# UI specifikacija — AI Energy Scheduler

**Namena dokumenta:** strogo, ali jednostavno uputstvo za AI coding agenta koji implementira korisnički interfejs aplikacije.  
**Projekat:** Energetski svesno raspoređivanje AI poslova u mikromreži data centra  
**Primarna tehnologija:** Python + NiceGUI  
**Stilizacija:** HTML/CSS uz Tailwind CSS klase koje NiceGUI podržava  
**Ciljna platforma:** desktop računar  
**Jezik interfejsa:** srpski, latinica

---

## 1. Cilj i osnovna pravila

Implementirati čist, pregledan desktop dashboard koji omogućava korisniku da:

1. podesi parametre simulacije;
2. izabere jedan od tri simulaciona scenarija;
3. pokrene simulaciju;
4. pregleda energetski bilans i cenu električne energije;
5. vidi raspored AI poslova;
6. uporedi naivni i Greedy raspored;
7. promeni parametre i ponovi simulaciju radi what-if analize.

Interfejs treba vizuelno da prati odobreni koncept: tamna leva navigacija, svetla radna površina, bele kartice, plavi primarni elementi i različite akcentne boje za energetske kategorije.

### Obavezna ograničenja

- Aplikacija se koristi samo na desktop računaru.
- Ne implementirati tablet ili mobilni raspored, hamburger navigaciju niti responsive breakpoint-e.
- Ne uvoditi komplikovan frontend framework.
- Ne praviti sopstveni sistem komponenti ako su dovoljne standardne NiceGUI komponente i nekoliko malih pomoćnih funkcija.
- Ne menjati simulacionu logiku radi izgleda interfejsa.
- Ne prikazivati izmišljene rezultate kao rezultate stvarne simulacije.
- Ne dodavati funkcionalnosti koje nisu navedene u ovom dokumentu.

---

## 2. Tehnološki pristup i struktura

### 2.1. Preporučeni stack

- Python 3.x
- NiceGUI
- HTML/CSS za manje vizuelne dorade
- Tailwind CSS klase kroz NiceGUI `ui.*` komponente i `classes()`
- Jedna biblioteka za grafikone, po mogućnosti ECharts integracija koju NiceGUI već podržava
- Lucide ikone samo ako su jednostavno dostupne; u suprotnom koristiti ikone koje NiceGUI već podržava

Ne uvoditi React, Vue, Node.js build pipeline, zaseban frontend projekat ili dodatni state-management sistem.

### 2.2. Predložena struktura projekta

Prilagoditi postojeću strukturu ako projekat već ima organizaciju. Ako se UI tek postavlja, koristiti jednostavnu strukturu:

```text
project/
├── main.py
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── layout.py
│   ├── state.py
│   ├── pages/
│   │   ├── dashboard.py
│   │   ├── settings.py
│   │   └── results.py
│   ├── components/
│   │   ├── sidebar.py
│   │   ├── page_header.py
│   │   ├── kpi_card.py
│   │   ├── charts.py
│   │   └── form_controls.py
│   └── styles/
│       └── theme.css
└── simulation/
    └── ...
```

Ne praviti fajl za svaku sitnu komponentu. Ako je komponenta kratka i koristi se samo na jednom mestu, može ostati u fajlu stranice.

### 2.3. Razdvajanje odgovornosti

- `main.py`: pokretanje NiceGUI aplikacije i registracija stranica.
- `layout.py`: zajednički raspored stranice.
- `sidebar.py`: leva navigacija.
- `dashboard.py`: sastavljanje dashboard sekcija.
- `components/`: samo komponente koje se ponavljaju ili imaju jasnu zasebnu odgovornost.
- `state.py`: stanje UI-ja i trenutno izabrani parametri.
- `simulation/`: postojeća simulaciona logika; UI je poziva, ali je ne kopira.

UI callback funkcije treba da budu kratke. Proračune i raspoređivanje ne implementirati unutar UI komponenti.

---

## 3. Design tokens — boje

Sve boje definisati centralno u `theme.css` ili u jednom centralnom Python/CSS mestu. Ne upisivati proizvoljne HEX vrednosti po komponentama.

```css
:root {
  /* Pozadine */
  --bg-app: #F4F7FC;
  --bg-surface: #FFFFFF;
  --bg-surface-hover: #F7FAFF;
  --bg-surface-muted: #EEF3FA;

  /* Sidebar */
  --sidebar-bg: #17263D;
  --sidebar-bg-hover: #263F60;
  --sidebar-bg-active: #2780EC;
  --sidebar-text: #AFC0D7;
  --sidebar-text-active: #FFFFFF;

  /* Primarna boja */
  --primary: #2F80ED;
  --primary-hover: #1F70DC;
  --primary-active: #155EBF;
  --primary-disabled: #A9C9F4;
  --primary-soft: #E8F2FF;

  /* Sekundarna boja */
  --secondary: #6C63E8;
  --secondary-hover: #594FD3;
  --secondary-soft: #F0EEFF;

  /* Energetske kategorije */
  --solar: #FFB82E;
  --solar-soft: #FFF5E1;
  --grid: #9147D5;
  --grid-soft: #F2EAFE;
  --load: #2787F5;
  --load-soft: #E8F2FF;
  --optimized: #20B66A;
  --optimized-soft: #E5F8EE;

  /* Tekst */
  --text-primary: #142039;
  --text-secondary: #526078;
  --text-muted: #8592A6;
  --text-disabled: #ADB6C3;
  --text-inverse: #FFFFFF;

  /* Ivice */
  --border: #DFE6F0;
  --border-light: #EAF0F6;
  --border-strong: #C8D3E2;
  --focus: #2F80ED;

  /* Statusi */
  --success: #16A66A;
  --success-bg: #E4F8EF;
  --warning: #ECA52A;
  --warning-bg: #FFF5DE;
  --danger: #E55353;
  --danger-bg: #FDECEC;
  --info: #3485E8;
  --info-bg: #E9F2FF;

  /* Tooltip i overlay */
  --tooltip-bg: #17263D;
  --tooltip-text: #FFFFFF;
  --overlay: rgba(15, 30, 52, 0.45);
}
```

### 3.1. Pravila upotrebe boja

| Element | Boja |
|---|---|
| Pozadina aplikacije | `--bg-app` |
| Kartice i paneli | `--bg-surface` |
| Glavni tekst | `--text-primary` |
| Opisni tekst | `--text-secondary` |
| Pomoćni tekst | `--text-muted` |
| Primarno dugme | `--primary` |
| Solarni podaci | `--solar` |
| Potrošnja data centra | `--load` |
| Snaga iz mreže | `--grid` |
| Optimizovani raspored | `--optimized` |
| Greška / neuspešan posao | `--danger` |

Boja kategorije mora biti ista na grafikonu, legendi, KPI oznaci i odgovarajućem objašnjenju.

---

## 4. Tipografija

### 4.1. Font

Koristiti **Inter**.

Fallback:

```css
font-family: Inter, "Segoe UI", Arial, sans-serif;
```

Ako Inter nije lokalno dostupan, koristiti sistemski fallback. Ne uvoditi komplikovano učitavanje fontova.

### 4.2. Tipografska skala

| Uloga | Veličina | Težina | Line-height |
|---|---:|---:|---:|
| H1 — naslov stranice | 28 px | 700 | 1.25 |
| H2 — naslov sekcije | 20 px | 700 | 1.35 |
| H3 — naslov kartice | 16 px | 600 | 1.4 |
| H4 — manji naslov | 14 px | 600 | 1.4 |
| Body | 14 px | 400 | 1.5 |
| Body medium | 14 px | 500 | 1.5 |
| Caption | 12 px | 400 | 1.4 |
| Label | 13 px | 500 | 1.4 |
| Button | 13 px | 600 | 1.4 |
| KPI vrednost | 24 px | 700 | 1.2 |

```css
:root {
  --font-family: Inter, "Segoe UI", Arial, sans-serif;
}

body {
  font-family: var(--font-family);
  font-size: 14px;
  line-height: 1.5;
  color: var(--text-primary);
}

h1 { font-size: 28px; font-weight: 700; line-height: 1.25; }
h2 { font-size: 20px; font-weight: 700; line-height: 1.35; }
h3 { font-size: 16px; font-weight: 600; line-height: 1.4; }
h4 { font-size: 14px; font-weight: 600; line-height: 1.4; }
```

KPI brojevi treba da koriste tabularne numerale:

```css
.kpi-value {
  font-variant-numeric: tabular-nums;
}
```

Ne koristiti više od navedenih tipografskih nivoa bez opravdanog razloga.

---

## 5. Desktop layout i geometrija

### 5.1. Ciljna veličina ekrana

Dizajn prvenstveno cilja desktop prikaz od **1536 × 1024 px**. Layout treba da bude upotrebljiv i na uobičajenim desktop rezolucijama, ali nije potrebno razvijati mobilni ili tablet prikaz.

### 5.2. Osnovni raspored

- Leva navigacija je fiksna.
- Glavni sadržaj zauzima preostalu širinu.
- Glavni sadržaj se vertikalno skroluje.
- Sidebar ostaje na mestu tokom skrolovanja.
- Dashboard koristi dve kolone za glavne grafikone i donje sekcije.
- Ne koristiti nepotrebne nested kontejnere.

```text
┌──────────────────┬──────────────────────────────────────────────────────┐
│                  │ Naslov stranice                    Status simulacije  │
│   LOGO           ├──────────────────────────────────────────────────────┤
│                  │ Period | Mreža | Solar | Scenario | Pokreni           │
│   Dashboard      ├──────────────────────────────────────────────────────┤
│   Podešavanja    │ KPI 1 | KPI 2 | KPI 3 | KPI 4 | KPI 5                 │
│   Rezultati      ├────────────────────────┬─────────────────────────────┤
│   Izveštaj       │ Energetski bilans      │ Cena električne energije    │
│   O aplikaciji   ├────────────────────────┼─────────────────────────────┤
│                  │ Raspored AI poslova    │ Poređenje algoritama        │
│                  ├────────────────┬───────┴──────────────┬──────────────┤
│                  │ What-if analiza│ Zaključak            │ Integracije  │
└──────────────────┴────────────────┴──────────────────────┴──────────────┘
```

### 5.3. Dimenzije

| Element | Vrednost |
|---|---:|
| Sidebar širina | 190 px |
| Glavni padding | 22 px |
| Razmak između glavnih sekcija | 16 px |
| Razmak između kartica | 14 px |
| KPI kolone | 5 jednakih kolona |
| Glavni grafikoni | 2 jednake kolone |
| Donje kartice | 3 kolone |
| Sidebar visina | 100vh |

Glavni sadržaj ne treba ograničavati na usku maksimalnu širinu. Koristiti raspoloživu širinu prozora uz stabilan unutrašnji padding.

### 5.4. Spacing skala

Koristiti sledeće vrednosti:

```css
:root {
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
}
```

Pravila:

- Glavni sadržaj: `22px` padding.
- Kartica: `16px` padding.
- Unutrašnji razmak kartice: `10–12px`.
- Razmak između sekcija: `16px`.
- Razmak između label-e i inputa: `6px`.
- Razmak između ikone i teksta: `8px`.
- Razmak između kontrola: `12px`.

Ne uvoditi proizvoljne vrednosti ako se postojeća skala može iskoristiti.

### 5.5. Zaobljenja i senke

```css
:root {
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-card: 13px;
  --radius-modal: 16px;
  --radius-pill: 9999px;

  --shadow-card: 0 2px 8px rgba(25, 45, 75, 0.045);
  --shadow-card-hover: 0 5px 14px rgba(25, 45, 75, 0.08);
  --shadow-dropdown: 0 8px 20px rgba(25, 45, 75, 0.12);
}
```

- Kartice: radius 13px, ivica 1px.
- Inputi: radius 8px.
- Dugmad: radius 8px.
- Badge oznake: potpuno zaobljene.
- Senke moraju biti suptilne.
- Ne koristiti jake ili višeslojne senke.

---

## 6. Navigacija — sidebar

### Izgled

- Širina: 190px.
- Pozadina: `#17263D`.
- Fiksirana uz levu ivicu prozora.
- Unutrašnji padding: 12px.
- Logo i naziv aplikacije na vrhu.
- Navigacione stavke ispod logotipa.
- Kratak opis ili dekorativni element pri dnu.

### Sadržaj

| Stavka | Ikona / značenje |
|---|---|
| Dashboard | početna kontrolna tabla |
| Podešavanja | parametri simulacije |
| Rezultati | rezultati simulacija |
| Izveštaj | pregled ili izvoz rezultata |
| O aplikaciji | informacije o projektu |

### Navigaciona stavka

- Visina: 42px.
- Horizontalni padding: 10px.
- Radius: 8px.
- Ikona: 18px.
- Tekst: 13px, weight 500.

Stanja:

- Default: transparentna pozadina, tekst `#AFC0D7`.
- Hover: pozadina `#263F60`.
- Active: pozadina `#2780EC`, beli tekst.
- Disabled: tekst `#718096`, bez reakcije na klik.

Klik na stavku treba da promeni prikaz stranice. Ne praviti dodatni kompleksni routing sistem ako je dovoljno jednostavno NiceGUI rutiranje.

---

## 7. Zaglavlje dashboarda

Leva strana:

- Naslov: **Energetski svesno raspoređivanje AI poslova**
- Opis: „Optimizacija rasporeda za niže troškove, manju emisiju i efikasnije korišćenje solarne energije“

Desna strana:

- Status simulacije.
- Dugme ili ikona za podešavanja, samo ako vodi do postojeće funkcije.

Dimenzije:

- Naslov: 28px, weight 700.
- Opis: 13px, boja `#526078`.
- Minimalna visina zaglavlja: 64px.
- Razmak između naslova i opisa: 5px.

Statusi:

- Spremna za simulaciju — neutralna/plava oznaka.
- Simulacija u toku — plava oznaka.
- Simulacija završena — zelena oznaka.
- Greška simulacije — crvena oznaka.

---

## 8. Panel za parametre simulacije

Prikazati jednu belu karticu sa pet kontrola u horizontalnom redu:

1. Period simulacije.
2. Maksimalna snaga iz mreže.
3. Instalisana solarna snaga.
4. Scenario.
5. Dugme „Pokreni simulaciju“.

### Izgled

- Pozadina: bela.
- Ivice: `#DFE6F0`.
- Radius: 13px.
- Padding: 14px.
- Kontrole poravnati po visini.
- Label iznad kontrole.
- Dugme jasno izdvojiti plavom bojom.

### Polja

| Polje | Kontrola | Jedinica / primer |
|---|---|---|
| Period | izbor datuma ili opsega | datum |
| Maksimalna snaga mreže | numeric input | kW |
| Instalisana solarna snaga | numeric input | kW |
| Scenario | dropdown | jedan od tri scenarija |
| Pokretanje | primary button | Pokreni simulaciju |

Scenariji:

- Dan sa visokom solarnom proizvodnjom.
- Dan sa smanjenom solarnom proizvodnjom.
- Povećan broj poslova i kratki rokovi.

### Stanja kontrola

- Default: bela pozadina, ivica `#DFE6F0`.
- Hover: ivica `#C8D3E2`.
- Focus: ivica `#2F80ED` i blagi plavi focus ring.
- Invalid: ivica `#E55353` i kratka poruka ispod polja.
- Disabled: pozadina `#F1F3F6`, tekst `#ADB6C3`.

Dugme „Pokreni simulaciju“:

- Visina: 40px.
- Pozadina: `#2F80ED`.
- Hover: `#1F70DC`.
- Active: `#155EBF`.
- Disabled: `#A9C9F4`.
- Tekst: beli, 13px, weight 600.
- Tokom izvršavanja prikazati spinner i tekst „Simulacija u toku...“.

---

## 9. KPI kartice

Prikazati pet kartica u jednom redu.

| KPI | Primer prikaza | Akcentna boja |
|---|---|---|
| Ukupan trošak energije | 412,50 € | plava |
| Emisija CO₂ | 842,3 kg | zelena |
| Iskorišćenost solarne energije | 87,6 % | narandžasta |
| Vršna snaga iz mreže | 930 kW | ljubičasta |
| Nezavršeni poslovi | 0 | zelena |

Navedene brojke su samo primer vizuelnog formata. Stvarne vrednosti moraju dolaziti iz simulacije.

### Dimenzije i izgled

- Visina: približno 105px.
- Padding: 14px.
- Radius: 13px.
- Pozadina: bela.
- Ivice: `#DFE6F0`.
- Ikona: 22–24px.
- Glavna vrednost: 23–24px, weight 700.
- Naziv KPI-ja: 12–13px.
- Poređenje sa naivnim rasporedom: 11–12px.

Svetle pozadine ikona:

- Trošak: `#E8F2FF`.
- CO₂: `#E5F8EE`.
- Solar: `#FFF5E1`.
- Mreža: `#F2EAFE`.
- Nezavršeni poslovi: `#E4F8EF`.

Poređenje mora jasno pokazati da li je promena povoljna ili nepovoljna. Ne tretirati automatski svako smanjenje kao poboljšanje.

---

## 10. Kartica — energetski bilans

Naslov: **Energetski bilans**

Prikazati linijski grafikon sa tri serije:

| Serija | Boja |
|---|---|
| Solarna proizvodnja | `#FFB82E` |
| Ukupno opterećenje data centra | `#2787F5` |
| Snaga preuzeta iz mreže | `#9147D5` |

Podešavanja grafikona:

- X osa: vreme.
- Y osa: snaga (kW).
- Za dnevnu simulaciju prikazati satne intervale od 00:00 do 23:00.
- Legenda iznad grafikona.
- Suptilne horizontalne grid linije.
- Tooltip na hover sa vremenom i vrednostima sve tri serije.
- Grafikon treba da popuni širinu kartice.

Kartica:

- Visina: približno 250px.
- Padding: 16px.
- Naslov: 16px, weight 600.

Ne koristiti 3D grafikone, animacije koje odvlače pažnju ili dekorativne efekte.

---

## 11. Kartica — cena električne energije

Naslov: **Cena električne energije**

Prikazati linijski grafikon satne cene električne energije.

- Linija: `#9147D5`.
- X osa: vreme.
- Y osa: cena (€/kWh).
- Isti vremenski interval kao na grafikonu energetskog bilansa.
- Tooltip: vreme i cena.
- Legenda nije potrebna ako postoji samo jedna serija.

Kartica treba da ima istu visinu, padding, naslov i stil kao kartica energetskog bilansa.

---

## 12. Kartica — raspored AI poslova

Naslov: **Raspored AI poslova**

Prikazati jednostavan Gantt dijagram:

- Svaki red predstavlja jedan AI posao.
- Horizontalna osa predstavlja vreme.
- Traka predstavlja interval izvršavanja.
- Naziv posla prikazati levo od trake.
- Početak i kraj prikazati u tooltip-u ili oznakama.

Boje poslova:

| Tip posla | Boja |
|---|---|
| Trening modela | `#3485E8` |
| Batch obrada | `#20B66A` |
| Evaluacija | `#9147D5` |
| Neuspešan / neraspoređen | `#E55353` |

Na hover prikazati:

- naziv;
- tip posla;
- potrebnu snagu (kW);
- trajanje;
- vreme početka;
- vreme završetka;
- rok;
- status.

Statusi moraju imati i tekstualnu oznaku, ne samo boju.

Ne ručno postavljati pozicije traka. Prikaz mora koristiti rezultate stvarnog raspoređivanja.

Ako postojeća biblioteka grafikona ne podržava jednostavan Gantt prikaz, napraviti jednostavan HTML/CSS prikaz sa redovima i horizontalnim trakama. Ne uvoditi novu veliku biblioteku samo zbog Gantt dijagrama.

---

## 13. Kartica — poređenje algoritama

Naslov: **Poređenje algoritama**

Porediti:

- Naivni raspored.
- Optimizovani raspored (Greedy).

Prikazati četiri metrike:

1. Trošak energije (€).
2. Emisija CO₂ (kg).
3. Iskorišćenost solarne energije (%).
4. Vršna snaga iz mreže (kW).

Grafikon: grupisani stubičasti grafikon.

- Naivni raspored: `#3485E8`.
- Greedy raspored: `#20B66A`.
- Legenda na vrhu.
- Vrednosti iznad stubića, ako ostaju čitljive.
- Tooltip sa tačnim vrednostima i jedinicama.

Oba algoritma moraju biti poređena na istom periodu i sa istim ulaznim podacima.

---

## 14. Kartica — what-if analiza

Naslov: **What-if analiza**

Namena: promena ključnih parametara i ponovno pokretanje simulacije.

Kontrole:

- Instalisana solarna snaga (kW).
- Maksimalna snaga preuzimanja iz mreže (kW).

Za svaku kontrolu koristiti:
- slider;
- numeričko polje;
- jasno prikazanu jedinicu.

Promena slider-a mora ažurirati numeričko polje i obrnuto.

Dugmad:

- „Ponovo pokreni simulaciju“ — primarno dugme.
- „Vrati početne vrednosti“ — sekundarno/outline dugme.

Pravila:

- What-if vrednosti držati odvojeno od prethodno izvršene simulacije.
- Ne menjati prethodne rezultate dok nova simulacija nije završena.
- Ponovno pokretanje mora pozvati stvarnu simulacionu logiku.
- Ne dodavati komplikovane animacije ili grafike u ovu karticu.

---

## 15. Kartica — zaključak

Naslov: **Zaključak**

- Svetlozelena pozadina: `#E5F8EE`.
- Ikona uspeha: zelena.
- Naslov: 16px, weight 600.
- Tekst: 13px, line-height 1.5.
- Padding: 16px.
- Radius: 13px.

Tekst zaključka generisati na osnovu rezultata simulacije. Primer teksta služi samo kao vizuelni uzorak:

„Optimizovani raspored smanjio je troškove energije i emisiju CO₂ u odnosu na naivni raspored.“

Ne upisivati unapred procente u tekst.

---

## 16. Kartica — integracije i proširenja

Naslov: **Moguće integracije**

Prikazati tri stavke:

- Sistemi za upravljanje mikromrežom (GMS).
- Baterijska skladišta energije (BESS).
- Slurm / Kubernetes.

Vizuelni stil:

- Svetla ljubičasta pozadina: `#F2EAFE`.
- Ljubičasta ikona.
- Naslov 16px.
- Stavke 13px.
- Jednostavan vertikalni raspored.

Ove stavke predstavljaju moguća proširenja iz projektnog zadatka. Ne označavati ih kao aktivne integracije ako nisu implementirane.

---

## 17. Zajedničke komponente

Koristiti standardne NiceGUI kontrole gde god je moguće.

### Kartica

- Bela pozadina.
- Ivica `1px solid #DFE6F0`.
- Radius 13px.
- Padding 16px.
- Suptilna senka.
- Hover senka samo ako je kartica klikabilna.

### Dugme

| Svojstvo | Vrednost |
|---|---|
| Visina | 38–40px |
| Horizontalni padding | 14–16px |
| Radius | 8px |
| Font | 13px / 600 |
| Primary | `#2F80ED` |
| Hover | `#1F70DC` |
| Active | `#155EBF` |
| Disabled | `#A9C9F4` |

Koristiti najviše tri osnovna vizuelna tipa dugmeta: primary, secondary/outline i danger.

### Input

| Svojstvo | Vrednost |
|---|---|
| Visina | 38px |
| Padding | 10px |
| Radius | 8px |
| Font | 13px |
| Border | `#DFE6F0` |
| Focus border | `#2F80ED` |
| Error border | `#E55353` |

### Dropdown

- Ista visina i stil kao input.
- Jasno označena izabrana vrednost.
- Jednostavna lista opcija.
- Bez nepotrebnih custom animacija.

### Badge

- Visina: 23–24px.
- Font: 11–12px, weight 600.
- Horizontalni padding: 8px.
- Radius: 9999px.

### Tabela

Koristiti standardnu NiceGUI tabelu za liste poslova i detaljne rezultate kada je tabela potrebna.

- Zaglavlje: svetla pozadina `#EEF3FA`.
- Tekst zaglavlja: 12px, weight 600.
- Ćelije: 13px.
- Visina reda: približno 40px.
- Horizontalne linije: `#EAF0F6`.
- Hover reda: `#F7FAFF`.
- Ne koristiti nepotrebne vertikalne linije.

---

## 18. Stanja, povratne informacije i greške

Obavezno implementirati sledeća stanja:

### Pre prve simulacije

Prikazati prazan prikaz sa porukom:

**„Još uvek nema rezultata simulacije.“**

Opis:

„Podesite parametre i pokrenite simulaciju da biste videli energetski bilans i raspored AI poslova.“

Ne prikazivati izmišljene KPI vrednosti ili grafikone.

### Tokom simulacije

- Dugme za pokretanje je disabled.
- Prikazati spinner.
- Status: „Simulacija u toku...“
- Ne dozvoliti dvostruko pokretanje iste akcije.

### Uspešna simulacija

- Ažurirati KPI kartice.
- Ažurirati grafikone.
- Ažurirati Gantt prikaz.
- Ažurirati poređenje algoritama.
- Prikazati status „Simulacija završena“.

### Greška

- Prikazati jasnu poruku.
- Koristiti crvenu statusnu boju.
- Ne uklanjati prethodne validne rezultate.
- Ne prikazivati tehnički traceback korisniku.

---

## 19. Formatiranje podataka

Koristiti srpski format prikaza:

| Podatak | Format |
|---|---|
| Trošak | `412,50 €` |
| Energija | `1.250,5 kWh` |
| Snaga | `930 kW` |
| Solarni kapacitet | `1.500 kW` |
| CO₂ | `842,3 kg` |
| Procenat | `87,6 %` |
| Cena energije | `0,15 €/kWh` |
| Vreme | `14:00` |

- Decimalni separator: zarez.
- Separator hiljada: razmak ili tačka, dosledno u celoj aplikaciji; za srpski prikaz koristiti tačku u primerima iz ove specifikacije.
- Vreme: 24-časovni format.
- Jedinice prikazivati uz vrednosti.
- Snagu uvek prikazivati u kW, uključujući instalisanu solarnu snagu; ne koristiti MW.

---

## 20. Pravila jednostavnosti — obavezno za agenta

Ovaj projekat je simulaciona aplikacija sa preglednim dashboardom, a ne kompleksna enterprise platforma.

Agent mora da:

1. Koristi NiceGUI komponente pre nego što pravi custom HTML.
2. Koristi običan Python za stanje i callback funkcije.
3. Drži simulacionu logiku odvojeno od prikaza.
4. Koristi jednu centralnu temu i mali broj CSS klasa.
5. Ponovo koristi komponente samo kada se stvarno ponavljaju.
6. Koristi jednu biblioteku za grafikone.
7. Koristi jednostavan HTML/CSS Gantt ako je to dovoljno.
8. Izbegava nepotrebne apstrakcije, generičke framework-e i složene konfiguracione sisteme.
9. Ne pravi zaseban frontend build proces.
10. Ne dodaje bazu podataka, API servis ili autentifikaciju ako nisu zahtevani postojećim projektom.
11. Ne menja postojeću simulacionu logiku.
12. Ne uvodi responsive CSS, mobilni meni ili tablet layout.
13. Ne kopira istu poslovnu logiku u više callback funkcija.
14. Ne pravi lažne podatke da bi dashboard izgledao popunjeno.
15. Održava kod čitljivim i jednostavnim za pokretanje.

### Zabranjena nepotrebna kompleksnost

- React/Vue frontend uz NiceGUI.
- Redux ili drugi veliki state-management sistem.
- Više biblioteka za grafikone.
- Kompleksan sistem tema.
- Više različitih fontova.
- Nepotrebne animacije.
- Custom komponenta za svaki pojedinačni tekst ili ikonu.
- Mikroservisi ili dodatni backend slojevi bez zahteva.
- Mobilni/tablet responsive sistem u ovoj fazi.

---

## 21. Završni kriterijumi prihvatanja

Implementacija je prihvatljiva kada važi sve sledeće:

### Vizuelno

- [ ] Tamnoplava leva navigacija.
- [ ] Svetla pozadina radne površine.
- [ ] Bele kartice sa suptilnim ivicama i senkama.
- [ ] Dosledne boje za solar, mrežu, opterećenje i optimizaciju.
- [ ] Pet KPI kartica u jednom redu.
- [ ] Energetski bilans i cena električne energije u dve kolone.
- [ ] Gantt raspored i poređenje algoritama u dve kolone.
- [ ] What-if, zaključak i integracije u donjem redu.
- [ ] Dosledna tipografija, razmaci i radius.

### Funkcionalno

- [ ] Parametri simulacije mogu da se menjaju.
- [ ] Moguće je izabrati sva tri scenarija.
- [ ] Simulacija se pokreće iz UI-ja.
- [ ] Prikazuje se stanje izvršavanja.
- [ ] KPI vrednosti potiču iz rezultata simulacije.
- [ ] Grafikoni koriste stvarne podatke simulacije.
- [ ] Gantt prikazuje stvarni raspored.
- [ ] Moguće je poređenje naivnog i Greedy algoritma.
- [ ] What-if parametri mogu da se promene i ponovo simuliraju.
- [ ] Greške i prazan prikaz imaju jasne poruke.

### Tehnički

- [ ] Aplikacija se pokreće jednostavnom Python komandom.
- [ ] Nema potrebe za zasebnim frontend build procesom.
- [ ] UI ne sadrži kopiranu simulacionu logiku.
- [ ] CSS vrednosti su centralizovane.
- [ ] Broj zavisnosti je sveden na minimum.
- [ ] Kod je organizovan u nekoliko jasnih modula.

---

## 22. Završno uputstvo AI coding agentu

Pre implementacije pregledaj postojeći projekat, njegove fajlove, zavisnosti i način pokretanja. Nemoj pretpostavljati da je projekat prazan i nemoj prepisivati postojeće funkcionalnosti.

Implementiraj dizajn iz ovog dokumenta koristeći Python + NiceGUI. Prednost daj standardnim NiceGUI elementima, jednostavnim CSS pravilima i malom broju jasno organizovanih Python modula.

Radi sledećim redosledom:

1. Pregledaj postojeći projekat.
2. Postavi centralne boje, tipografiju i osnovne CSS stilove.
3. Napravi glavni layout i sidebar.
4. Napravi zaglavlje i panel parametara simulacije.
5. Napravi KPI kartice.
6. Dodaj grafikone energetskog bilansa i cene.
7. Dodaj Gantt prikaz AI poslova.
8. Dodaj poređenje algoritama.
9. Dodaj what-if kontrole.
10. Dodaj zaključak i informacije o integracijama.
11. Poveži UI sa postojećom simulacionom logikom.
12. Testiraj sve kontrole i osnovni tok rada.

**Najvažniji zahtev:** rezultat treba da bude vizuelno uredan, jednostavan za pokretanje i lak za održavanje. Nemoj komplikovati implementaciju da bi postigao efekat koji se može postići standardnim NiceGUI komponentama i malom količinom CSS-a.

Ako neki detalj dizajna nije moguće realizovati jednostavno, izaberi najjednostavnije vizuelno dosledno rešenje i nemoj uvoditi veliku novu zavisnost samo zbog tog detalja.
