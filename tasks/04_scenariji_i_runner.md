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

- `get_scenario(id)` vraća naziv, opis, predloženi period (od–do) i listu poslova.
- Podrazumevani `max_grid_kw` i `pv_installed_mw`: **OP-6**.

### 4.2. Više dana (OP-4)

- Pre implementacije pitati autora kako se poslovi definišu za period duži od jednog dana.
- Dok se ne odluči, `run_simulation` za period duži od jednog dana koristi poslove tačno onakve kakvi su prosleđeni. Validacija proverava `rok_h ≤ 24 × broj dana u periodu`.

### 4.3. `simulation/runner.py`

```python
def run_simulation(params: SimulationParams) -> SimulationResult:
    inputs = load_inputs(params.datum_od, params.datum_do, params.pv_installed_mw)
    validate(params, inputs)                 # poslovi u periodu, pozitivne vrednosti
    naive  = build_result("naive",  naive_schedule(params.jobs), inputs, params)
    greedy = build_result("greedy", greedy_schedule(params.jobs, inputs, params.max_grid_kw), inputs, params)
    return SimulationResult(params, inputs, naive, greedy)
```

- `build_result` poziva `compute_balance` i `compute_metrics`.
- Upozorenja (ne greške) vratiti uz rezultat, npr. „osnovna potrošnja probija limit mreže u N sati“.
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
| Solar | greedy iskorišćenost > naivna | **Efikasno korišćenje viška solarne energije** — veći deo potrošnje je preusmeren na period najveće solarne proizvodnje. |
| | inače | **Iskorišćenost solarne energije nije povećana** — {greedy} u odnosu na {naivni} kod naivnog rasporeda. |
| | Σ PV = 0 | **Nema solarne proizvodnje** — u izabranom periodu solarna elektrana ne proizvodi energiju. |
| Vršna snaga | greedy < naivni | **Smanjenje vršne snage iz mreže** — vršna snaga je smanjena za {x} (sa {naivni} na {greedy}). |
| | inače | **Vršna snaga iz mreže nije smanjena** — {naivni} kod naivnog i {greedy} kod Greedy rasporeda. |
| Poslovi | 0 nezavršenih | **Svi poslovi završeni u roku** — 0 nezavršenih poslova, uz poštovanje svih definisanih rokova. |
| | N > 0 | **Nezavršeni poslovi: {N}** — za njih nije pronađen termin u roku ispod maksimalne snage iz mreže. |

`conclusion(result) -> str`: jedna do dve rečenice. Nabraja koji pokazatelji su se poboljšali, sa stvarnim procentima (trošak, CO₂, iskorišćenost solara), a zatim one koji su se pogoršali, ako ih ima, i broj nezavršenih poslova. Obrazac za povoljan slučaj (Dashboard slika): „Greedy raspored omogućava uštedu od {x} u troškovima energije i smanjenje emisije CO₂ za {y}.“ Bez unapred upisanih brojeva (UI specifikacija §15).

Brojevi u tekstovima se formatiraju srpskim formatom (`00_plan.md` §1.9). Funkcije za formatiranje se zato nalaze u modulu koji ne zavisi od NiceGUI-ja (npr. `simulation/formatting.py`), a `app/` ih ponovo koristi.

### 4.6. Testovi (`tests/test_runner.py`, `tests/test_conclusions.py`)

- Svaki scenario se izvršava bez greške.
- Naivni i greedy koriste identične `inputs` (isti objekat ili jednake vrednosti).
- Neispravni parametri (negativna snaga, period van podataka) daju jasnu grešku.
- `detailed_analysis` i `conclusion` daju ispravan tekst za povoljan slučaj, nepovoljan slučaj i slučaj sa nezavršenim poslovima.

---

## Kriterijumi prihvatanja

- [ ] OP-3, OP-4 i OP-6 su razrešeni sa autorom.
- [ ] `run_simulation` je jedina funkcija koju UI treba da pozove za simulaciju.
- [ ] CLI provera radi za sva tri scenarija i ispisuje i tekstove iz `conclusions.py`.
- [ ] Svi testovi prolaze.
