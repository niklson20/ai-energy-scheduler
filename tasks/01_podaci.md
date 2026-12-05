# Faza 01 — Podaci

**Cilj:** obezbediti realne satne ulazne podatke (PV, cena, CO₂) za isti vremenski period i definisati sopstveni model osnovne potrošnje i AI poslova.

**Izvor zahteva:** `docs/zadatak/izvori_podataka_za_projekat.md`, projektni zadatak §2 („Ulazni podaci“), `tasks/00_plan.md` §1.2.

**Pravilo faze:** pre preuzimanja proveriti šta svaki izvor zaista nudi (dostupnost za Srbiju i Novi Sad, period, rezolucija, uslovi korišćenja, da li je potrebna registracija). Nalaze upisati u `data/README.md`. Ako izvor nije dostupan, ne zamenjivati ga samostalno, već postaviti pitanje OP-5.

---

## Zadaci

### 1.1. Istraživanje izvora

Za svaki izvor zabeležiti: šta nudi, za koju lokaciju i zonu, koji period, rezoluciju, format, način preuzimanja (ručno ili API), potrebu za registracijom ili tokenom i licencu.

| Podatak | Primarni izvor | Alternativa | Šta proveriti |
|---|---|---|---|
| PV profil | PVGIS (re.jrc.ec.europa.eu) | — | satni podaci (hourly radiation / PV output) za Novi Sad, koje godine su dostupne, vremenska zona (PVGIS daje UTC) |
| Cena | SEEPEX (seepex-spot.rs) | ENTSO-E Transparency Platform | day-ahead satne cene za Srbiju, koliko istorije je besplatno, valuta i jedinica (€/MWh → €/kWh) |
| CO₂ faktor | Electricity Maps | simulirani profil (samo uz odobrenje, OP-5) | ugljenični intenzitet za Srbiju po satu, besplatna dostupnost istorijskih podataka |

### 1.2. Izbor zajedničkog perioda

- Izabrati godinu, odnosno period, za koji postoje **svi** realni izvori (dokument o podacima, §8: „koristi isti vremenski period za sve podatke“).
- Cilj je cela godina, kako bi korisnik mogao slobodno birati period. Minimum su dani potrebni za tri scenarija.

### 1.3. Preuzimanje i obrada

- Skripte u `scripts/` (npr. `fetch_pvgis.py`, `fetch_prices.py`, `fetch_co2.py`, `build_dataset.py`). Originalne fajlove sačuvati u `data/raw/`.
- Repozitorijum je javan (`00_plan.md`). Podaci se commituju samo ako licenca izvora dozvoljava objavljivanje. Ako ne dozvoljava, fajlovi tog izvora idu u `.gitignore`, a `data/README.md` objašnjava kako se preuzimaju skriptom. Odluku za svaki izvor upisati u `data/README.md`.
- API ključevi (npr. ENTSO-E) se čitaju iz `.env` fajla koji je u `.gitignore`. Nikada se ne upisuju u kod.
- PV: sačuvati profil **po 1 kWp** instalisane snage, kako bi aplikacija mogla da ga skalira (`PV(t) = profil_po_kWp(t) × snaga_kWp`).
- Sve vremenske serije svesti na **lokalno vreme (Europe/Belgrade)**, sa jasnim rešenjem za prelazak na letnje i zimsko računanje vremena. Rešenje dokumentovati.
- Cene pretvoriti u €/kWh, a CO₂ u g CO₂/kWh.
- Rezultat: jedan satni fajl `data/processed/simulation_data.csv` sa kolonama po dokumentu o podacima §7, osim osnovne potrošnje (vidi 1.4):

  | timestamp (lokalno) | pv_kw_per_kwp | price_eur_per_kwh | co2_g_per_kwh |
  |---|---|---|---|

### 1.4. Model osnovne potrošnje data centra

- Sopstveni simulacioni model (dokument o podacima §4), na nivou Dashboard skale (`00_plan.md` §1.2).
- Oblik dnevnog profila prati primer iz dokumenta o podacima §4 (niže noću, više u popodnevnim i večernjim satima).
- **Tačne vrednosti: OP-1.** Pitati autora pre implementacije.
- Sačuvati kao `data/processed/base_load_profile.csv` (24 vrednosti po satu dana, ponavljaju se za svaki dan perioda).

### 1.5. Skupovi AI poslova

- Format: `data/jobs/<naziv>.csv` sa kolonama `id, naziv, tip, snaga_kw, trajanje_h, dolazak_h, rok_h`.
  - `tip` ∈ {`trening`, `batch`, `evaluacija`} (UI specifikacija §12).
  - `dolazak_h` i `rok_h` su sati od početka perioda (0–24 za jedan dan).
- `osnovni.csv`: osnovni skup za scenarije 1 i 2. Struktura po primeru iz dokumenta o podacima §5, na Dashboard skali.
- `povecan_kratki_rokovi.csv`: scenario 3, sa većim brojem poslova i užim prozorima (`rok − dolazak` blizu `trajanje`).
- **Broj poslova u skupovima: OP-2.** Pitati autora.
- Validacija svakog posla: `snaga > 0`, `trajanje ≥ 1`, `0 ≤ dolazak`, `dolazak + trajanje ≤ rok`, `rok ≤ dužina perioda`.

### 1.6. Izbor dana za scenarije

- Za svaki dan u skupu izračunati dnevnu PV energiju po kWp.
- Predložiti autoru: sunčan dan (visoka dnevna PV energija), oblačan dan (niska) i tipičan dan (blizu medijane) iz istog godišnjeg doba. **Konačan izbor: OP-3.**

### 1.7. Dokumentacija

`data/README.md`: izvori sa linkovima, datum preuzimanja, licence, izabrani period, sve transformacije (vremenska zona, jedinice), model osnovne potrošnje, opis skupova poslova i izabrani datumi scenarija.

---

## Kriterijumi prihvatanja

- [ ] Za svaki izvor zabeleženo je šta nudi i da li se koristi; svaka zamena je odobrena (OP-5).
- [ ] `simulation_data.csv` ima neprekidan niz sati bez rupa i duplikata u lokalnom vremenu.
- [ ] Svi izvori pokrivaju isti period.
- [ ] Jedinice: PV kW/kWp, cena €/kWh, CO₂ g/kWh.
- [ ] Osnovna potrošnja i skupovi poslova postoje, prolaze validaciju i odgovaraju dogovorenim vrednostima (OP-1, OP-2).
- [ ] Datumi scenarija su izabrani i dokumentovani (OP-3).
- [ ] Skripte se mogu ponovo pokrenuti i daju isti rezultat iz `data/raw/`.
