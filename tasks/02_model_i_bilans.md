# Faza 02 — Model podataka, energetski bilans i pokazatelji

**Cilj:** čista Python logika (bez UI-ja) koja učitava podatke za izabrani period i za dati raspored računa energetski bilans i pokazatelje.

**Izvor zahteva:** projektni zadatak §2 („Komponente sistema“, „Način obrade“, „Očekivani rezultati“), `tasks/00_plan.md` §1.3–1.4.

---

## Zadaci

### 2.1. `simulation/models.py`

Jednostavne `dataclass` strukture, bez frameworka:

- `Job`: `id, naziv, tip, snaga_kw, trajanje_h, dolazak_h, rok_h`.
- `SimulationParams`: `datum_od, datum_do, max_grid_kw, pv_installed_mw, scenario_id, jobs` (period je opseg datuma, uključujući oba dana, kao na slikama).
- `HourlyInputs`: vremenske oznake i nizovi `pv_kw, price_eur_per_kwh, co2_g_per_kwh, base_load_kw` iste dužine.
- `ScheduledJob`: `job, start_h | None, status` (`rasporeden` / `neraspoređen`).
- `HourlyBalance`: nizovi `load_kw, pv_kw, solar_used_kw, grid_kw, cost_eur, co2_g` i oznaka prekoračenja limita po satu.
- `Metrics`: `total_cost_eur, solar_utilization_pct | None, total_co2_kg, peak_grid_kw, unscheduled_count, limit_exceeded_hours, max_limit_excess_kw`.
- `ScheduleResult`: `algorithm, scheduled_jobs, balance, metrics`.
- `SimulationResult`: `params, inputs, naive: ScheduleResult, greedy: ScheduleResult`.

### 2.2. `simulation/data_loader.py`

- `load_inputs(datum_od, datum_do, pv_installed_mw) -> HourlyInputs`
  - čita `data/processed/simulation_data.csv` i `base_load_profile.csv`;
  - izdvaja sate perioda;
  - računa `pv_kw = pv_kw_per_kwp × pv_installed_mw × 1000`.
- `load_jobs(path) -> list[Job]` sa validacijom iz faze 01 (1.5).
- Jasne greške na srpskom (npr. period van dostupnih podataka, neispravan posao). UI ih kasnije prikazuje bez traceback-a (UI specifikacija §18).

### 2.3. `simulation/balance.py`

- `compute_balance(inputs, scheduled_jobs, max_grid_kw) -> HourlyBalance` po formulama iz `00_plan.md` §1.3.
- Posao sa početkom `s` i trajanjem `d` radi u satima `s … s+d−1`.
- Višak PV se gubi i ne ulazi u trošak.
- Prekoračenje: `grid_kw(t) > max_grid_kw`.

### 2.4. `simulation/metrics.py`

- `compute_metrics(balance, scheduled_jobs) -> Metrics` po tabeli iz `00_plan.md` §1.4.
- `compare(naive, greedy)`: apsolutna i procentualna razlika za svaki pokazatelj (za iskorišćenost solara razlika u procentnim poenima, `00_plan.md` §1.4), sa oznakom da li je promena **povoljna** prema smeru „bolje je“ (UI specifikacija §9: „Ne tretirati automatski svako smanjenje kao poboljšanje“).

### 2.5. Testovi (`tests/test_balance.py`, `tests/test_metrics.py`)

Mali ručno izračunati primeri, 3–4 sata:

- PV veći od opterećenja: mreža je 0, višak se gubi, iskorišćenost je manja od 100 %.
- Bez PV: mreža je jednaka opterećenju, a trošak i CO₂ se tačno računaju.
- Prekoračenje limita se ispravno detektuje.
- Σ PV = 0, pa je iskorišćenost `None`.
- `compare` ispravno označava smer za iskorišćenost solara (veće je bolje).

---

## Kriterijumi prihvatanja

- [ ] `simulation/` ne uvozi ništa iz `app/` ni NiceGUI.
- [ ] Formule odgovaraju `00_plan.md` §1.3–1.4.
- [ ] Svi testovi prolaze (`pytest`).
- [ ] Učitavanje realnog perioda iz faze 01 radi za jedan i za više dana.
