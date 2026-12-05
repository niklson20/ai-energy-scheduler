# Podaci

Ulazni podaci za simulaciju: realni satni podaci (solarna proizvodnja, cena električne energije, faktor emisije CO₂) i sopstveni simulacioni model (osnovna potrošnja data centra, AI poslovi).

| Podatak | Izvor | Vrsta | Status |
|---|---|---|---|
| PV profil po 1 kWp | PVGIS (EU JRC) | realni podaci (satelitski) | preuzeto |
| Cena električne energije | Ember (podaci ENTSO-E) | realni podaci | preuzeto |
| Faktor emisije CO₂ | izračunat iz ENTSO-E proizvodnje po vrsti elektrane i IPCC emisionih faktora (zamena za Electricity Maps, OP-5) | realni podaci + emisioni faktori | preuzeto |
| Osnovna potrošnja data centra | sopstveni model | **simulirano** | gotovo |
| AI poslovi | sopstveni model | **simulirano** | gotovo |

## Struktura

```text
data/
├── raw/          # originalni preuzeti fajlovi
├── processed/    # očišćeni podaci koje aplikacija čita
└── jobs/         # skupovi AI poslova
```

## Kako se podaci prave

Iz korena projekta (`pip install -r requirements.txt`):

```bash
python scripts/fetch_pvgis.py          # PVGIS → data/raw/pvgis_novi_sad_2023.json
python scripts/fetch_prices.py         # Ember → data/raw/ember_prices_serbia_hourly.csv
python scripts/fetch_generation.py     # ENTSO-E → data/raw/entsoe_generation_rs_2023.xml (treba token)
python scripts/build_dataset.py        # data/raw/ → data/processed/simulation_data.csv
python scripts/make_base_load.py       # → data/processed/base_load_profile.csv
python scripts/make_jobs.py            # → data/jobs/*.csv, sa validacijom
python scripts/scenario_candidates.py  # predlog dana za scenarije
```

Sve skripte osim `fetch_*` rade samo nad fajlovima u `data/raw/` i uvek daju isti rezultat.

Sirovi ENTSO-E podaci nisu u repozitorijumu (vidi 1.5). Gotov `data/processed/simulation_data.csv` jeste, pa aplikacija radi bez preuzimanja. Za ponovno pravljenje dataset-a potreban je besplatan ENTSO-E token, upisan u `.env` u korenu projekta:

```text
ENTSOE_API_TOKEN=<token>
```

---

## 1. Izvori

### 1.1. PVGIS — solarna proizvodnja

| Stavka | Vrednost |
|---|---|
| Link | https://re.jrc.ec.europa.eu/pvg_tools/en/ |
| Način preuzimanja | API `https://re.jrc.ec.europa.eu/api/v5_3/seriescalc`, bez registracije i ključa (ograničenje: 30 zahteva u sekundi) |
| Baza zračenja | PVGIS-SARAH3 (satelitski podaci), meteorološki podaci ERA5 |
| Dostupan period | 2005–2023 (2024 API odbija) |
| Rezolucija | 1 sat |
| Lokacija | Novi Sad, 45,25° N, 19,84° E, nadmorska visina 84 m |
| Parametri sistema | 1 kWp, c-Si moduli, montaža na tlu, gubici sistema 14 %, optimalni nagib 39° i azimut −3° (izračunao PVGIS) |
| Format | JSON; polje `P` = snaga PV sistema [W], `time` = vreme u UTC (`YYYYMMDD:HHMM`) |
| Datum preuzimanja | 30. 11. 2026. |
| Licenca | PVGIS priručnik: „completely free to use, with no restrictions on what the results can be used for, and with no registration necessary“. Oznaka izvora koju koristi PVGIS: „© PVGIS © European Communities“. |
| U repozitorijumu | **da** (`data/raw/pvgis_novi_sad_2023.json`) |

### 1.2. SEEPEX — cena (primarni izvor, ne koristi se)

Stranica https://seepex-spot.rs/day-ahead-market-data prikazuje samo poslednje aukcije, poslednju nedelju i mesec. Istorijski podaci se dobijaju preko platforme HUPX LABS (podaci od 2020), na koju SEEPEX upućuje. Besplatan pristup je ograničen („60 days of free access“), a dalji pristup je po cenovniku HUPX LABS. Alternativa iz `docs/zadatak/izvori_podataka_za_projekat.md`, ENTSO-E, traži nalog i API token. Zato se koriste iste ENTSO-E cene preko Embera (1.3), uz odobrenje autora projekta (OP-5).

### 1.3. Ember — cena

| Stavka | Vrednost |
|---|---|
| Link | https://ember-energy.org/data/european-wholesale-electricity-price-data/ |
| Šta nudi | satne, dnevne i mesečne veleprodajne day-ahead cene za evropske zemlje; satni podaci potiču sa ENTSO-E |
| Način preuzimanja | direktno preuzimanje ZIP arhive, bez registracije; iz arhive se čuva samo fajl `Serbia.csv` |
| Period | od decembra 2016. do dana preuzimanja |
| Rezolucija | 1 sat |
| Format | CSV; kolone `Datetime (UTC)`, `Datetime (Local)`, `Price (EUR/MWhe)` |
| Provera | 2023. ima 8760 sati, bez rupa i duplikata, bez negativnih cena (15 sati sa cenom 0). Cene za 13. 6. 2023. su identične podacima sa Energy-Charts (Fraunhofer ISE). |
| Datum preuzimanja | 30. 11. 2026. |
| Licenca | „All content is released under a Creative Commons Attribution Licence (CC-BY-4.0)“. Izvor: Ember, European wholesale electricity prices (podaci ENTSO-E). ENTSO-E serija day-ahead cena (član 12.1.D Transparency Regulation) nije na ENTSO-E listi podataka za slobodno ponovno korišćenje („List of Data Available for Free Re-use“, 18. 10. 2023, vidi 1.5; provereno 3. 12. 2026). |
| U repozitorijumu | **da** (`data/raw/ember_prices_serbia_hourly.csv`) |

### 1.4. Electricity Maps — faktor emisije CO₂ (primarni izvor, ne koristi se)

Electricity Maps je ukinuo besplatno preuzimanje skupova podataka za opšte korisnike („sunset its datasets product for general users“, https://help.electricitymaps.com/en/articles/13168512-academic-data-access-and-availability). Preuzimanje je ostalo samo za akademske korisnike uz odobrenje. Besplatni API ne daje istoriju za celu 2023. godinu. U besplatnom nalogu (provereno 30. 11. 2026) opcija preuzimanja nije ponuđena.

**Zamena (OP-5, odobrio autor projekta):** satni faktor emisije računa se iz realnih podataka ENTSO-E (vidi 1.5).

### 1.5. ENTSO-E — faktor emisije CO₂ (izračunat)

| Stavka | Vrednost |
|---|---|
| Link | https://transparency.entsoe.eu/ |
| Način preuzimanja | REST API `https://web-api.tp.entsoe.eu/api`; potreban besplatan nalog i token (bez tokena API vraća „Authentication failed“). Token se čita iz `.env` (`ENTSOE_API_TOKEN`), koji nije u repozitorijumu. |
| Serija | stvarna proizvodnja po vrsti elektrane (Actual Generation per Production Type [16.1.B&C], documentType `A75`, processType `A16`), Srbija `10YCS-SERBIATSOV` |
| Period, rezolucija | 2023, 1 sat (`PT60M`), 8760 sati za svaku vrstu, bez rupa |
| Format | XML; kriva tipa `A03`: tačka se navodi samo kad se vrednost promeni i važi do sledeće tačke, pa se izostavljene pozicije popunjavaju prethodnom vrednošću |
| Vrste u podacima | lignit B02 (59,2 % proizvodnje 2023), protočne hidroelektrane B11 (30,7 %), akumulacione B12 (2,8 %), vetar B19 (2,6 %), reverzibilne B10 (1,8 %), gas B04 (1,7 %), biomasa B01 (0,7 %), ostalo B20 (0,65 %). Solarne elektrane (B16) za Srbiju 2023. nisu objavljene. |
| Datum preuzimanja | 30. 11. 2026. |
| Licenca | Uslovi korišćenja („General Terms and Conditions for the use of the ENTSO-E Transparency Platform“, čl. 5) dozvoljavaju korišćenje uz obavezu da se „ENTSO-E Transparency Platform“ navede kao izvor. Slobodno ponovno objavljivanje bez saglasnosti vlasnika podataka važi samo za podatke sa liste koju ENTSO-E objavljuje. **Provera 3. 12. 2026:** uslovi korišćenja (verzija koju je odobrio ENTSO-E Market Committee 8. 11. 2018, https://eepublicdownloads.entsoe.eu/clean-documents/mc-documents/transparency-platform/ENTSOE_Transparency_Terms_Conditions.pdf, čl. 5) kažu: „ENTSO-E publishes on the Transparency Platform and regularly updates the list of the Transparency Platform Data which can be freely re-used with no need to seek for the prior agreement of the respective Primary Owner of Data. The Data User has responsibility to check this list before each re-use of the Transparency Platform Data.“ Lista („List of Data Available for Free Re-use“, „Last modified: 18 October 2023“, https://transparencyplatform.zendesk.com/hc/en-us/article_attachments/40921869379729) kaže da se podaci sa liste mogu slobodno ponovo koristiti pod licencom „Creative Commons Attribution 4.0 International License (CC-BY 4.0)“, uz navođenje izvora i oznaku izmena. Lista ima 35 stavki (članovi 6.1.b–e, 9.1, 10.1, 11.1, 11.4, 12.1.a–c, 12.1.g, 13.1, 17.1, 17.2 Transparency Regulation i stavke Electricity Balancing i System Operation Regulation). **Serija koju koristimo, „Actual Generation per Production Type“ (član 16.1.B&C, API `documentType=A75`, `processType=A16`), nije na listi.** Za podatke kojih nema na listi uslovi (čl. 5) traže da se ne povredi autorsko ili srodno pravo vlasnika podataka („Primary Owner of Data“), a ako takav rizik postoji, da se traži njegova prethodna saglasnost. |
| U repozitorijumu | **ne** (`data/raw/entsoe_*` je u `.gitignore`); preuzima se skriptom uz sopstveni token. U repozitorijumu je samo izračunat faktor emisije u `simulation_data.csv`, uz navođenje izvora: ENTSO-E Transparency Platform. |

**Proračun faktora emisije za svaki sat:**

```
faktor(t) = Σ proizvodnja_vrste(t) [MW] × emisioni_faktor_vrste [g/kWh] / Σ proizvodnja_vrste(t) [MW]
```

Emisioni faktori su medijane **životnog ciklusa** iz IPCC AR5 WG III (2014), Annex III, tabela A.III.2 (https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf). Životni ciklus obuhvata sagorevanje goriva, ali i vađenje i transport goriva i izgradnju elektrane, pa i obnovljivi izvori imaju malu vrednost veću od nule.

| ENTSO-E vrsta | IPCC red | g CO₂eq/kWh |
|---|---|---|
| B02 lignit | Coal — PC (IPCC nema poseban red za lignit) | 820 |
| B04 gas | Gas — Combined Cycle | 490 |
| B01 biomasa | Biomass — dedicated | 230 |
| B10, B11, B12 hidroelektrane | Hydropower | 24 |
| B19 vetar | Wind onshore | 11 |
| B20 ostalo | nema faktora: **izostavlja se** iz proseka (0,65 % proizvodnje) | — |

**Ograničenja:**
- Faktor opisuje proizvodnju u Srbiji. Uvoz i izvoz struje nisu uračunati.
- Reverzibilne hidroelektrane (B10) proizvode struju koju su ranije upumpale. Ovde se računaju kao hidro (24 g/kWh), bez porekla upumpane energije.
- Sopstvena PV elektrana data centra nije deo ovog faktora. U simulaciji se CO₂ računa samo za energiju preuzetu iz mreže (`tasks/00_plan.md` §1.3).

## 2. Izabrani period

**2. 1. 2023. 00:00 – 31. 12. 2023. 23:00 po lokalnom vremenu** (364 cela dana, 8736 sati).

- PVGIS ima podatke najkasnije za 2023, pa svi izvori koriste 2023. godinu.
- PVGIS 2023 počinje u 00:00 UTC, a to je 01:00 po lokalnom vremenu. Ponoć 1. 1. 2023. zato nema podatak, pa period počinje 2. 1. 2023. i sadrži samo cele dane.

## 3. Transformacije

### 3.1. Vreme i prelazak na letnje/zimsko računanje vremena

Svi izvori daju vreme u UTC. Vreme se pretvara u lokalno vreme `Europe/Belgrade` i zapisuje **sa pomakom od UTC** (`+01:00` zimi, `+02:00` leti), npr. `2023-06-04T12:00:00+02:00`. Vremenska oznaka predstavlja početak sata.

- **26. 3. 2023.** sat 02:00–03:00 ne postoji, pa dan ima 23 reda.
- **29. 10. 2023.** sat 02:00–03:00 se ponavlja: prvi put kao `02:00+02:00`, drugi put kao `02:00+01:00`, pa dan ima 25 redova.

Svaki red je stvaran sat bez dopunjavanja i spajanja. Skripta proverava da nema rupa ni duplikata u odnosu na sve lokalne sate perioda.

### 3.2. PV

- PVGIS daje vrednost sa oznakom `HH:10` UTC, opisanu kao satni prosek. Ta vrednost se dodeljuje satu `HH:00–HH+1:00` UTC. Provera na podacima: najveća visina Sunca 21. 6. 2023. pada u 10:41 UTC, što se poklapa sa solarnim podnevom u Novom Sadu (≈ 10:40 UTC). Oznaka `HH:10` je dakle stvarno vreme, pa dodela unosi pomak od oko 20 minuta.
- Jedinica: `pv_kw_per_kwp = P [W] / 1000`, jer je sistem 1 kWp. Aplikacija računa `PV(t) = pv_kw_per_kwp(t) × instalisana snaga [kWp]`.

### 3.3. Cena i CO₂

- Cena: koristi se kolona `Datetime (UTC)` kao početak sata, a vrednost se pretvara iz €/MWh u €/kWh (deljenje sa 1000). Opseg u periodu je 0–0,318 €/kWh, prosek 0,104 €/kWh.
- CO₂: proizvodnja je u MW po satu u UTC (početak sata). Faktor se računa po formuli iz 1.5 i dobija se direktno u g CO₂/kWh, jer se jedinica MW skraćuje. Opseg u periodu je 233–763 g/kWh, prosek 514 g/kWh.

### 3.4. Rezultat: `data/processed/simulation_data.csv`

| Kolona | Jedinica | Izvor |
|---|---|---|
| `timestamp` | lokalno vreme sa pomakom od UTC, početak sata | — |
| `pv_kw_per_kwp` | kW/kWp | PVGIS |
| `price_eur_per_kwh` | €/kWh | Ember (ENTSO-E) |
| `co2_g_per_kwh` | g CO₂/kWh | izračunato iz ENTSO-E proizvodnje |

8736 sati (364 dana), bez rupa i duplikata. Vrednosti su zaokružene: PV na 4 decimale, cena na 5 i CO₂ na 1.

## 4. Osnovna potrošnja data centra (simulirano)

`data/processed/base_load_profile.csv`: kolone `hour, base_load_kw`, 24 vrednosti koje se ponavljaju za svaki dan perioda.

Osnovna potrošnja predstavlja neodloživo opterećenje data centra, odnosno sve što mora da radi odmah i ne može da se pomeri na kasniji termin: odgovaranje na upite korisnika AI modelima, hlađenje, mrežnu opremu, diskove i servere koji su stalno uključeni. Model je jedan zbirni broj po satu, bez podele na ove delove. Odloživi su samo AI poslovi iz §5 (trening, batch obrada, evaluacija).

Oblik prati primer iz `docs/zadatak/izvori_podataka_za_projekat.md` §4 (35 → 40 → 45 → 50 → 38 kW u 00, 06, 12, 18 i 23 h), pomnožen približno 11,5 puta do skale aplikacije (~400–600 kW):

- 00–18 h: raste za 10 kW po satu, od 400 do 580 kW;
- 19–23 h: pada za 30 kW po satu, do 430 kW.

Dnevna potrošnja je 11.760 kWh.

Vrednosti je odobrio autor projekta (OP-1).

## 5. AI poslovi (simulirano)

Format `data/jobs/<naziv>.csv`: `id, naziv, tip, snaga_kw, trajanje_h, dolazak_h, rok_h`.

- `tip` ∈ {`trening`, `batch`, `evaluacija`}.
- `dolazak_h` i `rok_h` su sati od početka perioda (0–24 za jedan dan).

Poslove generiše `scripts/make_jobs.py` sa fiksnim seed-om, pa svako pokretanje daje iste poslove. Snaga je 50–250 kW (korak 10 kW), trajanje 1–4 h, a tip se bira slučajno. Broj poslova i njihove karakteristike odobrio je autor projekta (OP-2).

| Skup | Scenariji | Broj poslova | Vremenski prozor | Ukupna energija |
|---|---|---|---|---|
| `osnovni.csv` | 1 i 2 | 25 | rok − dolazak − trajanje = 4–12 h (do kraja dana) | 9.310 kWh |
| `povecan_kratki_rokovi.csv` | 3 | 50 | rok − dolazak − trajanje = 0–2 h | 18.260 kWh |

Validacija svakog posla: `naziv` nije prazan, `snaga > 0`, `trajanje ≥ 1`, `dolazak ≥ 0`, `dolazak + trajanje ≤ rok`, `rok ≤ 24`, jedinstven `id`, dozvoljen `tip`. Oba skupa prolaze validaciju.

## 6. Datumi scenarija

Datume je izabrao autor projekta (OP-3) između kandidata koje daje `scripts/scenario_candidates.py` na osnovu dnevne PV energije po kWp. Sva tri dana su radni dani u dve uzastopne nedelje juna 2023, pa su uslovi uporedivi. Vikendi su izbegnuti, jer su tada cene obično niže.

| Scenario | Datum | Dnevna PV energija | Cena min – maks | Skup poslova |
|---|---|---|---|---|
| `visok_solar` | 13. 6. 2023. (utorak) | 6,03 kWh/kWp (maksimum leta je 6,04) | 0,070 – 0,132 €/kWh | `osnovni.csv` |
| `nizak_solar` | 15. 6. 2023. (četvrtak) | 1,43 kWh/kWp (minimum leta) | 0,091 – 0,156 €/kWh | `osnovni.csv` |
| `mnogo_poslova` | 9. 6. 2023. (petak) | 5,20 kWh/kWp (medijana leta je 5,16) | 0,060 – 0,108 €/kWh | `povecan_kratki_rokovi.csv` |
