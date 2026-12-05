# Faza 07 — Podešavanja

**Referentna slika:** `docs/zadatak/UI_slike/podesavanja.jpeg`
**Ruta:** `/podesavanja`
**Izvor zahteva:** slika, projektni zadatak §3 (menjanje parametara i karakteristika AI poslova), `tasks/00_plan.md` §1.6, §1.7 i §1.9.

**Izmena u odnosu na sliku:** sekcija **„Ograničenja i opcije“ se ne implementira** (`00_plan.md` §1.7), jer njene opcije nisu definisane projektnim zadatkom, a maksimalna snaga iz mreže već postoji u „Osnovnim parametrima“. Dugme „Pokreni simulaciju“ ostaje ispod liste poslova.

---

## Raspored (odozgo nadole)

```
Zaglavlje: „Podešavanja“ + podnaslov
┌ Osnovni parametri ──────────────────────────────────────────────────────┐
│ Period simulacije  ┆  Maksimalna snaga iz mreže  ┆  Instalisana solarna snaga │
├ Izbor scenarija ────────────────────────────────────────────────────────┤
│ (●) kartica 1      │ ( ) kartica 2         │ ( ) kartica 3             │
├ Lista AI poslova ─────────────────────────────────── [+ Dodaj posao] ──┤
│ tabela                                                                  │
└─────────────────────────────────────────────────────────────────────────┘
                                                   [▶ Pokreni simulaciju]
```

---

## Sekcije

### 7.1. Zaglavlje

- Naslov: **„Podešavanja“**.
- Podnaslov: „Definišite ulazne podatke i parametre simulacije“.
- Desno nema ničega (nema badge-a ni zupčanika, kao na slici).

### 7.2. Osnovni parametri

- Kartica sa ikonom `settings` (plava) i naslovom „Osnovni parametri“.
- Tri kolone razdvojene tankim vertikalnim linijama (`--border`). U svakoj su ikona i labela gore, a kontrola ispod preko širine kolone:

  | Ikona | Labela | Kontrola |
  |---|---|---|
  | `calendar_month` | Period simulacije | izbor opsega datuma, prikaz „24.06.2025 – 25.06.2025“, strelica desno; dozvoljeni samo datumi iz dostupnih podataka; ispod kontrole mali sivi natpis „Dostupni podaci: 2023.“ (`00_plan.md` §1.9) |
  | `bolt` | Maksimalna snaga iz mreže | numeričko polje + sufiks „kW“ |
  | `solar_power` | Instalisana solarna snaga | numeričko polje + sufiks „kW“ (`00_plan.md` §1.9) |

- Iste kontrole i validacija kao na Dashboard-u (`form_controls.py`). Vrednosti se odmah upisuju u `state.params`. Delovi koji su sada samo u `app/pages/dashboard.py`, a trebaju i ovoj stranici (potvrda pa zamena poslova, dugme „Pokreni simulaciju“ i njegovo pokretanje), premeštaju se na zajedničko mesto i koriste na obe stranice, bez kopiranja (`00_plan.md` §1.9, „Ista komponenta na svim stranicama“).
- Promena perioda pravi novu listu poslova funkcijom `simulation.scenarios.jobs_for_period` iz dnevnog skupa poslednjeg izabranog scenarija (OP-4, `04_scenariji_i_runner.md` §4.2). Ako je korisnik ručno menjao poslove (`jobs_modified`), pre toga se traži potvrda istim dijalogom kao u 7.3; na „Ne“ period ostaje nepromenjen.

### 7.3. Izbor scenarija

- Kartica sa ikonom `science` i naslovom „Izbor scenarija“.
- Tri kartice-opcije jednake širine u jednom redu. Svaka ima radio krug levo, ikonu, podebljan naslov i opis u dva reda (tekstovi iz `00_plan.md` §1.6):

  | Scenario | Ikona | Boja ikone |
  |---|---|---|
  | Dan sa visokim solarnim prinosom | `wb_sunny` | `--solar` |
  | Dan sa smanjenim solarnim prinosom | `partly_cloudy_day` / `wb_cloudy` | `--secondary` |
  | Povećan broj poslova i kratki rokovi | `layers` / `stacks` | `--secondary` |

- Izabrana opcija: zelena ivica `--optimized`, pozadina `--optimized-soft`, popunjen zeleni radio. Neizabrane opcije: pozadina `--bg-surface-muted`, ivica `--border`, prazan radio.
- Kada je `params.scenario_id` `None` (posle izmene perioda, limita, PV snage ili poslova, `05_ui_osnova.md` §5.6), **nijedna** opcija nije istaknuta, što odgovara „Prilagođeno“ na Dashboard-u i Izveštaju. Klik na bilo koju opciju, i na poslednji izabrani scenario, ponovo postavlja scenario, isto kao na Dashboard-u (odluka autora).
- Cela kartica je klikabilna. Izbor postavlja `scenario_id`, predloženi period i skup poslova scenarija (`05_ui_osnova.md` §5.6). Dnevni skup scenarija se čuva u `state`, jer se iz njega prave kopije pri kasnijoj promeni perioda (7.2). Ako je korisnik ručno menjao poslove (`jobs_modified`), pre zamene se traži potvrda (jednostavan `ui.dialog` sa „Da“ / „Ne“).

### 7.4. Lista AI poslova

- Kartica sa ikonom `layers` i naslovom „Lista AI poslova“. Desno u istom redu je outline dugme „+ Dodaj posao“.
- Tabela (stil iz UI specifikacije §17: svetlo zaglavlje `--bg-surface-muted`, horizontalne linije, bez vertikalnih) prikazuje sve poslove perioda, uključujući kopije za svaki dan (OP-4, `04_scenariji_i_runner.md` §4.2). Redovi su sortirani po najranijem pokretanju. Tabela ima fiksnu visinu i skroluje se unutar kartice, bez paginacije i filtera.

  | Kolona | Sadržaj |
  |---|---|
  | Naziv posla | tekst |
  | Tip | badge sa ikonom: Trening modela (`psychology`), Batch obrada (`sym_o_database`), Evaluacija (`bar_chart`); boja teksta i ikone iz `00_plan.md` §1.9, a pozadina je svetla verzija iste boje |
  | Snaga (kW) | broj |
  | Trajanje | „4 h“ |
  | Najranije pokretanje | datum i vreme, „24.06.2025 00:00“ |
  | Rok | datum i vreme, „24.06.2025 12:00“; kraj dana je početak sledećeg dana, kao u tooltip-u Gantt-a (`00_plan.md` §1.9): rok 24 na dan 13.06.2023 je „14.06.2023 00:00“ |
  | Akcije | dva mala kvadratna dugmeta: izmena (`edit`, plava ikona na `--primary-soft`) i brisanje (`delete`, crvena ikona na `--danger-bg`) |

- Natpis na badge-u je pun naziv tipa iz UI specifikacije §12 (slika prikazuje „Trening“ i „Obrada“; nazivi se ujednačavaju po `00_plan.md` §1.9).
- „+ Dodaj posao“ i izmena otvaraju isti jednostavan `ui.dialog` sa poljima: naziv, tip (padajuća lista), snaga (kW), trajanje (h), najranije pokretanje i rok (datum i sat unutar izabranog perioda), plus dugmad „Sačuvaj“ i „Otkaži“. Dijalog nije prikazan na slici, pa koristi standardne NiceGUI kontrole u stilu teme.
- Novi posao automatski dobija ID u istom formatu kao u CSV-u: sledeći broj posle najvećeg dodeljenog od izbora scenarija (posle `AI-025` dolazi `AI-026`). Sufiks dana kod kopija (`AI-001-2`) se ne računa u broj, pa i za period od više dana posle `AI-025` dolazi `AI-026`. Korisnik ga ne unosi. Brojač se čuva u `state`, pa se ID obrisanog posla ne koristi ponovo dok se ne izabere scenario.
- Validacija funkcijom `validate_job` iz `simulation/data_loader.py` (faza 04, 4.3), sa porukom kod polja. Pravila se ne kopiraju u UI. Neispravan posao se ne može sačuvati. Odluke autora:
  - `validate_job` vraća poruke bez oznake polja, pa se u `simulation/data_loader.py` dodaje funkcija koja vraća greške po polju posla (npr. `job_field_errors(job, period_hours) -> dict[str, str]`, ključ je ime polja iz `Job`), sa testovima. Pravilo „dolazak + trajanje ≤ rok“ pripada polju roka. `validate_job` se gradi iz nje i zadržava potpis, poruke (sa prefiksom ID-a) i redosled poruka, pa `load_jobs` i `runner.validate` ostaju isti. Dijalog prikazuje poruku ispod polja i crvenu ivicu (UI specifikacija §8), kao polja za kW. Prazno polje je neispravan unos, a poruka ne sadrži „None“.
  - `validate_job` vraća **sve greške posla odjednom**, da bi dijalog pokazao sve greške odjednom. Ranije je posao sa greškom tipa (npr. snaga NaN ili trajanje `2.0`) i još nekom greškom (npr. pogrešan tip) dobijao samo grešku tipa. Poruke i njihov redosled su isti, pa `load_jobs` radi kao ranije (brojeve proverava pre `validate_job`), a `runner.validate` samo u tom mešovitom slučaju daje poruku više. To je prihvatljivo.
  - **Poruke u dijalogu koriste nazive iz UI-ja**, a ne interne nazive iz CSV-a, jer korisnik treba da vidi isti naziv koji piše iznad polja i rečenicu koja kaže šta da uradi: za praznu padajuću listu „Izaberite tip“, „Izaberite najranije pokretanje“ i „Izaberite rok“ (ne „… mora biti ceo broj“ ni „trening/batch/evaluacija“); „najranije pokretanje“ umesto „dolazak“; rok posle kraja perioda kao datum, npr. „Rok je posle kraja perioda (27.03.2023 00:00)“, a ne „Rok mora biti ≤ 23“. Pravila ostaju u `simulation/`, a menja se samo tekst koji vidi korisnik. Poruke `validate_job` i `load_jobs` za CSV i komandnu liniju ostaju iste.
  - **Naziv posla je obavezan:** novo pravilo „naziv ne sme biti prazan“ (prazan tekst ili samo razmaci) ide u istu funkciju, pa važi i za `validate_job`, `load_jobs` i `run_simulation`. Oba CSV skupa ga zadovoljavaju. Pravilo se dopisuje i u `data/README.md` §5.
- Sati su uvek celi brojevi, jer simulacija radi sa korakom od 1 sata (`00_plan.md` §1.2). Polje za trajanje dozvoljava samo cele brojeve, a izbor vremena za najranije pokretanje i rok nudi samo pune sate (bez minuta). Dijalog predaje `trajanje_h`, `dolazak_h` i `rok_h` kao `int`, jer `validate_job` odbija decimalne vrednosti, i one kao `24.0` (NiceGUI polje za broj vraća `float`).
- Izbor vremena (odluka autora): „Najranije pokretanje“ i „Rok“ su po jedna padajuća lista (`ui.select`) sa svim punim satima izabranog perioda, ispisanim sa `fmt_datetime` („13.06.2023 14:00“). Opcije se prave iz satnih vremenskih oznaka perioda (`load_inputs(...).timestamps`, kao u `jobs_for_period`), pa dani promene vremena (23 i 25 sati) rade sami. Najranije pokretanje: sati 0 … broj sati perioda − 1. Rok: sati 1 … broj sati perioda, a kraj perioda se ispisuje kao početak sledećeg dana, isto kao u tabeli. Broj sati perioda za `validate_job` je broj tih oznaka, nikada 24 × broj dana.
- Posao čija vrednost nije među ponuđenim satima (npr. rok 24 u periodu od 23 sata) ne sme da obori dijalog: polje tada počinje prazno, sa porukom ispod polja. Poslovi scenarija to nikada nisu, jer ih `jobs_for_period` prilagođava danima sa 23 i 25 sati (`04_scenariji_i_runner.md` §4.2); ovo je samo zaštita.
- U tabeli (odluka autora): ako posao ima grešku u vremenu, tj. ono ne postoji u periodu (npr. rok 24 u periodu od 23 sata), ćelija „Najranije pokretanje“ ili „Rok“ umesto datuma prikazuje crveno „—“ sa ikonom greške (`--danger`), a poruka greške je u tooltip-u. Datum bi tu bio pogrešan, jer bi rok 24 i rok 23 na takav dan bili ispisani isto („27.03.2023 00:00“).
- Brisanje traži potvrdu.
- U UI-ju se vreme prikazuje kao datum i vreme. Interno se čuva kao sat od početka perioda (`dolazak_h`, `rok_h`).

### 7.5. Pokreni simulaciju

- Veliko primarno dugme „▶ Pokreni simulaciju“, poravnato desno ispod liste poslova. To je ista komponenta kao na Dashboard-u, visoka 54 px (`00_plan.md` §1.9).
- Tokom izvršavanja: disabled, spinner i tekst „Simulacija u toku...“. Dok je polje za kW neispravno, dugme je disabled, kao na Dashboard-u. Dvostruki klik ne pokreće dve simulacije.
- Posle uspešne simulacije: prelazak na `/rezultati`, uz `ui.notify` tipa `warning` za svako upozorenje iz `result.warnings` (kao na Dashboard-u, `06_dashboard.md` §6.9). Pošto se `ui.notify` pozvan pre prelaska gubi, upozorenja se upisuju u stanje, a prikazuje ih `page_layout` pri učitavanju sledeće stranice (`05_ui_osnova.md` §5.6, odluka autora). Kod greške: poruka (`ui.notify`, `negative`), korisnik ostaje na stranici.

---

## Kontrolna lista za vizuelnu proveru (screenshot vs. `podesavanja.jpeg`)

- [ ] Zaglavlje, „Osnovni parametri“ (3 kolone sa razdelnicima), „Izbor scenarija“ (3 kartice-opcije), „Lista AI poslova“ (tabela + dugme) izgledaju kao na slici.
- [ ] Sekcija „Ograničenja i opcije“ ne postoji; dugme „Pokreni simulaciju“ je desno ispod liste.
- [ ] Izabrani scenario je zeleno istaknut.
- [ ] Badge-ovi tipova posla i ikone akcija kao na slici, sa bojama iz UI specifikacije.
- [ ] Datumi i vremena u formatu `dd.mm.gggg HH:MM`.

## Funkcionalni kriterijumi

- [ ] Izmene parametara i poslova utiču na sledeću simulaciju i vide se na Dashboard-u.
- [ ] Neispravan posao ne može da uđe u simulaciju.
- [ ] Nema opcija mimo navedenih (`00_plan.md` §1.7).
