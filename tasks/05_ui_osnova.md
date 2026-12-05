# Faza 05 — Osnova korisničkog interfejsa

**Cilj:** zajednički okvir za svih pet stranica: tema, layout, bočna navigacija, zaglavlje, rutiranje, stanje aplikacije, formatiranje i komponente koje se ponavljaju na više slika.

**Izvor zahteva:** `docs/zadatak/UI_slike/` (sve slike), `docs/zadatak/AI_Energy_Scheduler_UI_Specifikacija.md` §1–7, §17–20, `tasks/00_plan.md` §1.8–1.9.

**Obavezno pre početka:**

- pročitati celu UI specifikaciju, a posebno §1 (ograničenja) i §20 (pravila jednostavnosti);
- pogledati svih pet slika u `docs/zadatak/UI_slike/`;
- pročitati pravilo prioriteta i odluke o izgledu u `00_plan.md`.

Ta pravila važe za sve UI faze (05–10).

---

## Zadaci

### 5.1. Zavisnosti i pokretanje

- `requirements.txt`: `nicegui` i ono što zahteva simulacija (npr. `pandas`), plus `pytest` za testove. PDF biblioteka se dodaje u fazi 09.
- `main.py` registruje stranice i statički folder `app/assets/` i pokreće aplikaciju jednom komandom: `python main.py`.

### 5.2. Tema — `app/styles/theme.css`

- Sve CSS promenljive iz UI specifikacije §3 (boje), §4 (tipografija), §5.4 (razmaci) i §5.5 (radius, senke), na jednom mestu.
- Font Segoe UI sa fallback-om Arial, sans-serif, bez komplikovanog učitavanja fontova (`00_plan.md` §1.9; UI specifikacija §4.1 navodi Inter).
- Mali broj klasa: `.card`, `.kpi-value`, stilovi dugmadi (primary, outline, danger), inputa, badge-a i tabele (§17).
- Dodatne svetle pozadine sa slika koje već postoje kao tokeni: `--primary-soft`, `--optimized-soft`, `--solar-soft`, `--grid-soft`, `--success-bg`, `--secondary-soft`. Ne uvoditi nove HEX vrednosti.

### 5.3. Sidebar — `app/components/sidebar.py` (isti na svih pet slika)

Odozgo nadole:

1. Ilustracija logotipa `app/assets/images/logo.png` (list i serverski orman), centrirana.
2. Naziv „AI Energy Scheduler“ u dva reda, beli, podebljan, centriran.
3. Navigacija sa ikonom i tekstom:

   | Stavka | Material ikona | Ruta |
   |---|---|---|
   | Dashboard | `home` | `/` |
   | Podešavanja | `tune` | `/podesavanja` |
   | Rezultati | `bar_chart` | `/rezultati` |
   | Izveštaj | `description` | `/izvestaj` |
   | O aplikaciji | `info` | `/o-aplikaciji` |

   Aktivna stavka ima plavu pozadinu `#2780EC` i beli tekst, a ostale su po UI specifikaciji §6.
4. Pri dnu: ilustracija `app/assets/images/sidebar_biljka.png` (biljka na zelenom brežuljku), a ispod nje centriran tekst „Pametnije korišćenje energije za održivu budućnost“ (12–13 px, `--sidebar-text`).

Dimenzije su po UI specifikaciji §6: širina 190 px, fiksiran, 100vh.

### 5.4. Zaglavlje stranice — `app/components/page_header.py`

- Levo: naslov (H1, 28 px / 700) i opcioni podnaslov (13–16 px, `--text-secondary`).
- Desno: opcioni sadržaj koji stranica prosleđuje (badge statusa, zupčanik, dugme). Šta je desno na kojoj stranici definiše faza te stranice, prema slici.
- Badge statusa: tekstovi i boje iz UI specifikacije §7 („Spremna za simulaciju“, „Simulacija u toku...“, „Simulacija završena“, „Greška simulacije“), sa tačkom u boji ispred teksta, kao na slikama. „Spremna za simulaciju“ je zelen badge (`--success` na `--success-bg`), kao na slici Dashboard-a (`00_plan.md` §1.9). „Simulacija u toku...“ je plav, „Simulacija završena“ zelen, a „Greška simulacije“ crven.

### 5.5. Layout i rutiranje — `app/layout.py`

- Glavni sadržaj: padding 22 px, vertikalno skrolovanje, sidebar ostaje na mestu (UI specifikacija §5.2).
- Jednostavne NiceGUI rute iz `00_plan.md` §1.8.
- Bez responsive breakpoint-a i mobilnog menija.

### 5.6. Stanje — `app/state.py`

Običan Python modul (bez state-management biblioteka), jedna instanca za aplikaciju:

- `params`: trenutni parametri (period od–do, limit mreže, PV snaga, scenario, lista poslova). Dele ih Dashboard i Podešavanja, a svaka izmena odmah se upisuje u `params` (nema dugmeta „Sačuvaj“).
- Izbor scenarija postavlja `params.scenario_id`, predloženi period i skup poslova. **Svaka** kasnija izmena (poslovi, period, limit mreže ili PV snaga) postavlja `params.scenario_id = None`, što Izveštaj prikazuje kao „Prilagođeno“ (`09_izvestaj.md` §9.2). Novi izbor scenarija ponovo postavlja `scenario_id`.
- `daily_jobs`: dnevni skup poslova poslednjeg izabranog scenarija (`get_scenario(id)["jobs"]`). Ostaje isti i kada se `scenario_id` posle izmena postavi na `None`.
- `params.jobs` je cela lista poslova za izabrani period: `simulation.scenarios.jobs_for_period(daily_jobs, datum_od, datum_do)` (OP-4, `04_scenariji_i_runner.md` §4.2). Pravi se pri izboru scenarija i pri svakoj promeni perioda, na Dashboard-u i na Podešavanjima.
- `jobs_modified`: da li su poslovi ručno menjani posle izbora scenarija (dodavanje, izmena, brisanje). Koristi se za potvrdu pre zamene poslova pri izboru scenarija (`07_podesavanja.md` §7.3) i pri promeni perioda (`07_podesavanja.md` §7.2): na „Da“ se prave nove kopije iz `daily_jobs`, na „Ne“ period i poslovi ostaju nepromenjeni.
- (dodaje faza 07) Brojač ID-a novih poslova (`07_podesavanja.md` §7.4): ponovo se postavlja samo pri izboru scenarija.
- (dodaje faza 07) Upozorenja koja čekaju prikaz: Podešavanja posle uspešne simulacije prelaze na `/rezultati`, a `ui.navigate.to` učitava novu stranicu, pa bi se `ui.notify` pozvan pre prelaska izgubio. Zato se `result.warnings` upisuju u stanje, a zajednički `page_layout` (`app/layout.py`) ih pri učitavanju sledeće stranice prikazuje kao `ui.notify` tipa `warning` (svako upozorenje posebno) i briše, tako da se ne ponavljaju (odluka autora, `07_podesavanja.md` §7.5). Dashboard ostaje na istoj stranici i upozorenja prikazuje odmah.
- What-if analiza nema posebno stanje: radi se kroz `params` i ponovno pokretanje (`00_plan.md` §1.7, §1.9).
- `last_result: SimulationResult | None` i `status`.
- Početno stanje pri pokretanju aplikacije: izabran je scenario `visok_solar`, kao na slikama Dashboard-a i Podešavanja. Period je predloženi period scenarija, limit mreže i instalisana solarna snaga su podrazumevane vrednosti iz OP-6 (`DEFAULT_MAX_GRID_KW`, `DEFAULT_PV_INSTALLED_KW`), `daily_jobs` je dnevni skup scenarija, a `params.jobs` se pravi funkcijom `jobs_for_period`; `jobs_modified = False`. Simulacija se ne pokreće sama: `last_result` je `None`, status je „Spremna za simulaciju“, a stranice prikazuju prazno stanje (UI specifikacija §18).
- `run()`: bez argumenta, uvek pokreće simulaciju sa trenutnim `state.params` (jedna instanca za celu aplikaciju; stranice samo menjaju `params` i pozivaju `run()`). Postavlja status „u toku“ i poziva `simulation.runner.run_simulation`. Kod uspeha menja `last_result`, a kod greške **zadržava** prethodni rezultat i čuva poruku greške (UI specifikacija §18). Upozorenja su u `last_result.warnings` (faza 04, 4.3).
- Zaštita od dvostrukog pokretanja dok simulacija traje.
- Simulaciju pokretati van UI petlje (npr. `run.io_bound` / `run.cpu_bound` u NiceGUI), kako bi spinner radio.

### 5.7. Formatiranje

- UI koristi funkcije iz `simulation/formatting.py` (faza 04, 4.5): `fmt_eur`, `fmt_kwh`, `fmt_kw`, `fmt_kg`, `fmt_pct`, `fmt_pp`, `fmt_price`, `fmt_time`, `fmt_datetime`, `fmt_period`.
- Srpski format (UI specifikacija §19): decimalni zarez, tačka za hiljade, 24-časovno vreme, `dd.mm.gggg`, jedinica uvek uz vrednost. Snaga je uvek u kW, i instalisana solarna snaga (`00_plan.md` §1.9).

### 5.8. Zajedničke komponente (ponavljaju se na više slika)

| Komponenta | Gde se koristi | Opis |
|---|---|---|
| `card(title, icon)` | sve stranice | bela kartica, ivica, radius 13 px, padding 16 px; naslov 16 px / 600 sa Material ikonom u `--primary` levo od naslova |
| `kpi_card(...)` | Dashboard, Rezultati | svetla obojena pozadina po metrici, ikona levo, naziv, vrednost (24 px / 700, tabularni brojevi), opcioni red poređenja ispod; varijanta sa poređenjem i bez njega |
| `charts.energy_balance(result)` | Dashboard, Rezultati | ECharts linijski grafikon sa tri serije, legenda gore, blago popunjena površina ispod linija, osa Y „Snaga (kW)“ |
| `charts.price(result)` | Dashboard, Rezultati | linijski grafikon cene sa tačkama, osa Y „Cena (€/kWh)“ |
| `gantt(result)` | Dashboard, Rezultati | redovi po poslu, vremenska osa gore, traka sa tekstom „HH:MM – HH:MM“ unutar trake; ako tekst ne staje, stoji pored trake (`06_dashboard.md` §6.6) |
| `charts.comparison(result)` | Dashboard, Rezultati | grupisani stubičasti grafikon Naivni/Greedy sa vrednostima iznad stubića |
| `job_type_badge(tip)` | Podešavanja | badge sa ikonom i nazivom tipa posla |
| `empty_state()` | Dashboard, Rezultati, Izveštaj | „Još uvek nema rezultata simulacije.“ i opis iz UI specifikacije §18 |
| `image_slot(path, w, h)` | sve stranice sa ilustracijom | prikazuje ilustraciju; ako fajl još ne postoji, ostavlja prazan prostor istih dimenzija |

KPI paleta (iz slika, tokeni iz UI specifikacije):

| Metrika | Ikona | Pozadina kartice | Boja ikone |
|---|---|---|---|
| Ukupan trošak energije | `sym_o_database` (novčići) | `--primary-soft` | `--primary` |
| Emisija CO₂ | `eco` (list) | `--optimized-soft` | `--optimized` |
| Iskorišćenost solarne energije | `wb_sunny` | `--solar-soft` | `--solar` |
| Vršna snaga iz mreže | `bolt` | `--grid-soft` | `--grid` |
| Nezavršeni poslovi | `check_circle` (0) / `error` (> 0) | `--success-bg` (0) / `--danger-bg` (> 0) | `--success` / `--danger` |

---

## Kriterijumi prihvatanja

- [ ] `python main.py` otvara aplikaciju sa sidebar-om koji izgleda kao na slikama i sa pet ruta (stranice mogu biti prazne).
- [ ] Sve boje i dimenzije dolaze iz `theme.css`.
- [ ] `state.run` poziva stvarnu simulaciju; greška ne briše prethodni rezultat.
- [ ] Formatiranje odgovara tabeli iz UI specifikacije §19.
- [ ] `app/` ne sadrži proračune bilansa ni algoritme.
- [ ] Nedostajuća ilustracija ne ruši aplikaciju (prazan prostor istih dimenzija).
