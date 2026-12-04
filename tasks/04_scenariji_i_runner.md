# Faza 04 — Scenariji i jedinstvena ulazna tačka simulacije

**Cilj:** jedna funkcija koju UI poziva i koja izvršava oba algoritma nad istim podacima. Uz to, definicija tri scenarija i provera rezultata iz komandne linije pre početka UI-ja.

**Izvor zahteva:** projektni zadatak §2 (scenariji, poređenje sa naivnim), `tasks/00_plan.md` §1.6.

---

## Zadaci

### 4.1. `simulation/scenarios.py`

Tri scenarija kao jednostavni podaci (bez klasa i registara):

Nazivi i opisi su iz `00_plan.md` §1.6.

| id | Predloženi period | Skup poslova |
|---|---|---|
| `visok_solar` | datum iz OP-3 | `data/jobs/osnovni.csv` |
| `nizak_solar` | datum iz OP-3 | `data/jobs/osnovni.csv` |
| `mnogo_poslova` | datum iz OP-3 | `data/jobs/povecan_kratki_rokovi.csv` |

- `get_scenario(id)` vraća naziv, opis, predloženi period (od–do) i listu poslova (dnevni skup; predloženi period je jedan dan).
- `jobs_for_period(daily_jobs, datum_od, datum_do)` pravi listu poslova za izabrani period ponavljanjem dnevnog skupa (4.2).
- Podrazumevani `max_grid_kw = 1000` (kW) i `pv_installed_kw = 1500` (kW), isti za sva tri scenarija (**OP-6**, `00_plan.md` §4).

### 4.2. Više dana (OP-4)

- **Odluka (OP-4):** dnevni skup poslova se ponavlja svakog dana perioda. Svaki dan dobija svoju kopiju poslova sa istim satima dolaska i roka u okviru tog dana. Primer: AI-001 (dolazak 3, rok 12) za period 13.06.–14.06.2023 postaje jedan posao 13.06. od 03:00 do roka 12:00 i jedan 14.06. od 03:00 do roka 12:00. Osnovni skup za 2 dana daje 50 poslova.
- Detalji odluke (dogovoreni sa autorom):
  - **Gde se prave kopije:** funkcija `jobs_for_period` u `simulation/scenarios.py` (4.1). UI je poziva pri izboru scenarija i pri promeni perioda, pa je u `SimulationParams.jobs` cela lista poslova za period (sati od početka perioda). `run_simulation` radi nad `params.jobs` bez izmena.
  - **ID kopija:** prvi dan zadržava originalni ID, a kopije za sledeće dane dobijaju sufiks dana: `AI-001`, `AI-001-2`, `AI-001-3` … Naziv kopije je isti kao kod originala. Jednodnevni period ostaje neizmenjen.
  - **Dani sa 23 i 25 sati (odluka autora):** aplikacija se prilagođava svakom danu, bez grešaka. Sati dolaska i roka u dnevnom skupu su vreme na satu tog dana (dolazak 3 = 03:00, rok 24 = ponoć). `jobs_for_period` ih za svaki dan pretvara u redni broj sata u danu (broj sati tog dana pre tog vremena), pa dodaje broj sati (redova) svih prethodnih dana. Običan dan ostaje neizmenjen. Na 26. 3. 2023 (23 sata, nema 02:00) dolazak 02:00 postaje 03:00, a rok 24 postaje 23 (ponoć). Na 29. 10. 2023 (25 sati, 02:00 dvaput) dolazak 02:00 je prvo 02:00, 03:00 je sat 4, a rok 24 postaje 25 (ponoć). Posao kome je zbog nestalog sata prozor kraći od trajanja uklapa se u dan: rok se produžava za nestali sat, a ako bi prešao ponoć, rok je ponoć i dolazak se pomera ranije (npr. „Mnogo poslova“ na 26. 3.: AI-024 03:00–04:00, AI-032 03:00–07:00).
  - **Promena perioda posle ručne izmene poslova:** promena perioda pravi nove kopije iz dnevnog skupa poslednjeg izabranog scenarija. Ako je `jobs_modified`, pre toga se traži potvrda istim dijalogom kao pri izboru scenarija (`07_podesavanja.md` §7.3); na „Ne“ period se ne menja. Bez ručnih izmena kopije se prave bez pitanja.
  - **Duga lista kopija na Podešavanjima:** jedna tabela sa svim poslovima perioda, sortirana po najranijem pokretanju, fiksne visine sa skrolom unutar kartice (`07_podesavanja.md` §7.4).
- Validacija proverava `rok_h ≤ broj sati perioda`, odnosno broj redova u izdvojenom periodu (`len(inputs.timestamps)`), a ne `24 × broj dana`, jer dani prelaska na letnje i zimsko vreme imaju 23 i 25 sati (faza 02, 2.2.1).
- Poslovi scenarija uvek staju u izabrani period, i na danima sa 23 i 25 sati (iznad). Provera roka u `run_simulation` ostaje za poslove sa rednim brojevima sati van perioda (npr. lista poslova napravljena za drugi period): takav posao daje jasnu grešku sa ID-om posla, a rok se ne skraćuje.

### 4.3. `simulation/runner.py`

```python
def run_simulation(params: SimulationParams) -> SimulationResult:
    inputs = load_inputs(params.datum_od, params.datum_do, params.pv_installed_kw)
    validate(params, inputs)                 # poslovi u periodu, pozitivne vrednosti
    naive  = build_result("naive",  naive_schedule(params.jobs), inputs, params)
    greedy = build_result("greedy", greedy_schedule(params.jobs, inputs, params.max_grid_kw), inputs, params)
    return SimulationResult(params, inputs, naive, greedy)
```

- `validate` proverava poslove funkcijom `validate_job(job, period_hours) -> list[str]` (lista poruka, prazna ako je posao ispravan) i jedinstvenost `id`. Funkcija se dodaje u `simulation/data_loader.py` tako što se u nju izdvoje pravila koja su sada unutar `load_jobs` (faza 01, 1.5). Istu funkciju koriste `load_jobs` i dijalog za posao na Podešavanjima (`07_podesavanja.md` §7.4), pa se pravila nigde ne kopiraju.
- `build_result` poziva `compute_balance` i `compute_metrics`.
- Upozorenja (ne greške) vratiti uz rezultat, npr. „Osnovna potrošnja sama probija limit mreže tokom N sati perioda.“ (broj sati, ne vreme na satu). Za to se `SimulationResult` (faza 02, `models.py`) proširuje poljem `warnings: list[str]` (prazna lista ako upozorenja nema). Prikaz upozorenja: `detailed_analysis` (4.5) i UI faze 06, 07 i 09.
- Funkcija je čista: nema globalnog stanja i ne menja ulazne parametre.

### 4.4. Provera bez UI-ja

- `python -m simulation.runner --scenario visok_solar` ispisuje tabelu pokazatelja za naivni i greedy raspored i listu poslova sa početkom i statusom.
- Ručno pregledati sva tri scenarija i proveriti da rezultati imaju smisla:
  - u sunčanom danu poslovi se pomeraju ka podnevu;
  - u oblačnom danu odlučuje cena;
  - u scenariju 3 se pojavljuju neraspoređeni poslovi ili poslovi zbijeni blizu limita.
- Ako rezultat nema smisla, vratiti se na fazu 01–03. Ne „podešavati“ podatke da bi rezultat izgledao bolje.

### 4.5. `simulation/conclusions.py` — tekstovi iz rezultata

Tekstove koje prikazuju Dashboard (kartica Zaključak) i Izveštaj (Detaljna analiza, Zaključak) generiše jedna funkcija. UI ih samo prikazuje. Tekstovi sa slika su obrazac za povoljan slučaj. Za nepovoljan slučaj tekst mora tačno reći šta se desilo, jer se rezultat ne sme ulepšavati.

`detailed_analysis(result) -> list[(status, naslov, opis)]`, gde je `status` ∈ {`ok`, `upozorenje`}:

| Stavka | Uslov | Naslov — opis |
|---|---|---|
| Solar | Σ PV = 0 (proverava se prvo) | **Nema solarne proizvodnje** — u izabranom periodu solarna elektrana ne proizvodi energiju. |
| | greedy iskorišćenost > naivna | **Efikasno korišćenje viška solarne energije** — veći deo potrošnje je preusmeren na period najveće solarne proizvodnje. |
| | inače | **Iskorišćenost solarne energije nije povećana** — {greedy} u odnosu na {naivni} kod naivnog rasporeda. |
| Vršna snaga | greedy < naivni | **Smanjenje vršne snage iz mreže** — vršna snaga je smanjena za {x} (sa {naivni} na {greedy}). |
| | inače | **Vršna snaga iz mreže nije smanjena** — {naivni} kod naivnog i {greedy} kod Greedy rasporeda. |
| Poslovi | 0 nezavršenih | **Svi poslovi završeni u roku** — 0 nezavršenih poslova, uz poštovanje svih definisanih rokova. |
| | N > 0 | **Nezavršeni poslovi: {N}** — za njih nije pronađen termin u roku ispod maksimalne snage iz mreže. Naivni raspored plaća i ove poslove ({X kWh}), pa razlika u trošku i emisiji nije ušteda za isti obavljeni posao (OP-7). |
| Limit mreže | naivni ima `limit_exceeded_hours > 0` | status `upozorenje`, **Naivni raspored probija limit mreže** — tokom {N} sati perioda, najviše za {X kW}; Greedy raspored poštuje limit. Ako naivni ne probija limit, ove stavke nema. |
| Upozorenja | za svako upozorenje iz `result.warnings` | status `upozorenje`, **Upozorenje** — tekst upozorenja (npr. „Osnovna potrošnja sama probija limit mreže tokom N sati perioda.“ (broj sati, ne vreme na satu)). Bez upozorenja nema ni ove stavke. |

Status stavki Solar i Vršna snaga u slučaju „inače“ (odluka autora posle provere faze 04):

- Ako su vrednosti dva rasporeda **jednake** (neutralna promena, `00_plan.md` §1.4), status je `ok`, a tekst ostaje isti. Primer: scenario „Dan sa smanjenim solarnim prinosom“ ima iskorišćenost solara 100 % u oba rasporeda, jer osnovna potrošnja u svakom satu troši svu solarnu proizvodnju. To je najbolji mogući ishod, a ne problem.
- Ako je Greedy **lošiji** od naivnog rasporeda (manja iskorišćenost solara ili veća vršna snaga), status je `upozorenje`.
- Stavka **Nema solarne proizvodnje** (Σ PV = 0) ima status `upozorenje`. Bez solarne proizvodnje iskorišćenost solara nema vrednost („—“), a realni podaci za 2023. nemaju dan bez PV, pa se to dešava samo kada je instalisana solarna snaga 0 kW, što je verovatno greška pri unosu.

`conclusion(result) -> str`: jedna do dve rečenice, sa stvarnim procentima (trošak, CO₂, iskorišćenost solara). Bez unapred upisanih brojeva (UI specifikacija §15). Oblik zavisi od toga da li je Greedy pokrenuo sve poslove:

- **Svi poslovi pokrenuti:** nabraja koji pokazatelji su se poboljšali, a zatim one koji su se pogoršali, ako ih ima. Obrazac za povoljan slučaj (Dashboard slika): „Greedy raspored omogućava uštedu od {x} u troškovima energije i smanjenje emisije CO₂ za {y}.“
- **Ima nezavršenih poslova (OP-7):** reč „ušteda“ se ne koristi, jer naivni raspored plaća i poslove koje Greedy nije pokrenuo, pa manji trošak ne znači da je Greedy jeftiniji za isti obavljeni posao. Zaključak navodi promene kao „manji / veći“, redom trošak, CO₂ i iskorišćenost solara (samo one koje su se promenile), zatim broj nepokrenutih poslova i njihovu energiju ({X} = Σ snaga × trajanje nezavršenih poslova), pa rečenicu „Zato ova razlika nije ušteda za isti obavljeni posao.“ Primer (scenario „Dan sa smanjenim solarnim prinosom“): „Greedy raspored ima 3,2 % manji trošak energije i 4,8 % manju emisiju CO₂, ali nije pokrenuo 4 posla (980,0 kWh), koje naivni raspored plaća. Zato ova razlika nije ušteda za isti obavljeni posao.“

Brojevi u tekstovima se formatiraju srpskim formatom (`00_plan.md` §1.9). Funkcije za formatiranje se zato nalaze u modulu koji ne zavisi od NiceGUI-ja (npr. `simulation/formatting.py`), a `app/` ih ponovo koristi.

Poruke o greškama u `simulation/data_loader.py` (faza 02) sada pišu datum kao „2. 1. 2023.“ preko lokalne funkcije `format_date`. Kada nastane `formatting.py`, `format_date` se uklanja, a poruke koriste formater datuma odande (`dd.mm.gggg`, npr. „02.01.2023“, UI specifikacija §19), kako bi datumi bili isti u celoj aplikaciji.

### 4.6. Testovi (`tests/test_runner.py`, `tests/test_conclusions.py`)

- Svaki scenario se izvršava bez greške.
- Naivni i greedy koriste identične `inputs` (isti objekat ili jednake vrednosti).
- Neispravni parametri (negativna snaga, period van podataka) daju jasnu grešku.
- `detailed_analysis` i `conclusion` daju ispravan tekst za povoljan slučaj, nepovoljan slučaj i slučaj sa nezavršenim poslovima (bez reči „ušteda“, sa brojem nepokrenutih poslova, kWh i rečenicom „Zato ova razlika nije ušteda za isti obavljeni posao.“).
- Stavke Solar i Vršna snaga imaju status `ok` kada su vrednosti dva rasporeda jednake, a `upozorenje` samo kada je Greedy lošiji.
- Stavka „Naivni raspored probija limit mreže“ postoji samo kada naivni zaista probija limit.
- `validate_job` vraća iste poruke kao dosadašnja validacija u `load_jobs`, a postojeći testovi za `load_jobs` i dalje prolaze.
- Poruke o greškama za period (npr. period van dostupnih podataka) prikazuju datume u formatu `dd.mm.gggg`.
- Limit mreže niži od osnovne potrošnje daje upozorenje u `result.warnings` i odgovarajuću stavku u `detailed_analysis`.
- Rok veći od broja sati perioda daje jasnu grešku (npr. posao sa `rok_h = 24` prosleđen direktno u `run_simulation` za dan sa 23 sata, 26. 3. 2023).
- Sva tri scenarija rade bez greške na 26. 3. i 29. 10. 2023 i u periodima preko tih dana, jer `jobs_for_period` prilagođava poslove danu (4.2).

---

## Kriterijumi prihvatanja

- [ ] OP-3, OP-4 i OP-6 su razrešeni sa autorom.
- [ ] `run_simulation` je jedina funkcija koju UI treba da pozove za simulaciju.
- [ ] CLI provera radi za sva tri scenarija i ispisuje tekstove iz `conclusions.py` i upozorenja.
- [ ] Svi testovi prolaze.
