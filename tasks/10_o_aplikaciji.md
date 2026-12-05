# Faza 10 — O aplikaciji

**Referentna slika:** `docs/zadatak/UI_slike/o_aplikaciji.jpeg`
**Ruta:** `/o-aplikaciji`
**Izvor zahteva:** slika (strogo, `tasks/00_plan.md` §1.9), projektni zadatak §1.

Stranica je statična. Sadržaj je **samo** ono što je na slici i što je implementirano u projektu. Ne dodaju se sekcije poput „Naivni vs. Greedy“ ili „Arhitektura sistema“.

**Izmena u odnosu na sliku:** kartica „Moguće integracije“ se **ne pravi** (`00_plan.md` §1.9), jer integracije nisu implementirane. Kartica „Tehnologije“ zauzima ceo donji red.

---

## Raspored (odozgo nadole)

```
Zaglavlje: „O aplikaciji“ + podnaslov
Cilj projekta (tekst + 4 oznake)       │ Ilustracija data centra
Kako funkcioniše? — 3 koraka sa strelicama (cela širina)
Tehnologije — 3 pločice (cela širina)
```

---

## Sekcije

### 10.1. Zaglavlje

- Naslov: **„O aplikaciji“**.
- Podnaslov: „Energetski svesno raspoređivanje AI poslova“.
- Desno nema ničega.

### 10.2. Cilj projekta

- Kartica sa ikonom `track_changes` (meta, plava) i naslovom „Cilj projekta“.
- Tekst (≈ 16 px), tekst autora (odluka autora; duži od teksta sa slike, jer je kartica sa kratkim tekstom bila poluprazna): „Cilj projekta je smanjenje troškova električne energije i bolje iskorišćenje solarne energije u data centru kroz pametno raspoređivanje odloživih AI poslova (treniranje modela, batch obrada). Aplikacija za svaki posao pronalazi najpovoljnije vreme početka između trenutka prispeća i krajnjeg roka — birajući periode kada je solarna proizvodnja veća ili cena struje niža — uz poštovanje maksimalnog opterećenja mreže. Uspešnost optimizacije meri se poređenjem sa standardnim (naivnim) rasporedom, gde se svaki posao pokreće odmah po dolasku.“
- Ispod su četiri oznake jednake širine u jednom redu, svaka sa svetlom obojenom pozadinom, ikonom levo i tekstom u dva reda:

  | Tekst | Ikona | Pozadina / boja ikone |
  |---|---|---|
  | Solarna proizvodnja | `wb_sunny` | `--solar-soft` / `--solar` |
  | Cena električne energije | `bolt` | `--grid-soft` / `--grid` |
  | Rokovi poslova | `calendar_month` | `--optimized-soft` / `--optimized` |
  | Ograničenja snage mreže | `cell_tower` | `--primary-soft` / `--primary` |

### 10.3. Ilustracija

- Kartica desno od „Cilja projekta“, iste visine, sa ilustracijom `app/assets/images/o_aplikaciji_data_centar.png` preko cele kartice (zaobljeni uglovi 13 px).

### 10.4. Kako funkcioniše?

- Kartica preko cele širine, sa ikonom `account_tree` i naslovom „Kako funkcioniše?“.
- Tri pločice jednake širine u jednom redu, između njih siva strelica `arrow_forward`. Svaka pločica ima svetlu pozadinu, veliku ikonu levo, podebljan naslov i opis:

  | # | Naslov | Opis | Ikona | Pozadina / boja |
  |---|---|---|---|---|
  | 1 | 1. Analiza resursa | Solarna proizvodnja i cena energije | `sym_o_database` | `--primary-soft` / `--primary` |
  | 2 | 2. Greedy optimizacija | Raspored poslova prema rokovima i ograničenjima | `psychology` | `--optimized-soft` / `--optimized` |
  | 3 | 3. Pregled rezultata | Poređenje troška, emisija i solarne energije | `bar_chart` | `--secondary-soft` / `--secondary` |

### 10.5. Tehnologije

- Kartica preko cele širine, sa ikonom `layers` i naslovom „Tehnologije“.
- Tri pločice jednake širine sa svetlom pozadinom, logotipom levo i podebljanim nazivom:
  - Python — `--primary-soft`, logo `app/assets/images/logo_python.svg`;
  - NiceGUI — `--optimized-soft`, logo `app/assets/images/logo_nicegui.svg`;
  - Tailwind CSS — `--secondary-soft`, logo `app/assets/images/logo_tailwind.svg`.
- Logotipi se **ne generišu**, već se preuzimaju zvanični SVG fajlovi (vidi `ilustracije_promptovi.md`).
- Logotipi se prikazuju onakvi kakvi su zvanični fajlovi, bez bojenja. Zvanični NiceGUI logo je crn, pa ostaje crn, iako je na slici plav (`00_plan.md` §1.9).

---

## Kontrolna lista za vizuelnu proveru (screenshot vs. `o_aplikaciji.jpeg`)

- [ ] Raspored 2 + 1 + 1 kartica: kao na slici, ali bez kartice „Moguće integracije“, a „Tehnologije“ zauzima ceo donji red.
- [ ] Svi tekstovi doslovno kao u ovom fajlu.
- [ ] Četiri oznake u „Cilju projekta“ i tri koraka sa strelicama u „Kako funkcioniše?“.
- [ ] Ilustracija data centra i logotipi tehnologija na svojim mestima (NiceGUI logo crn, kao zvanični fajl).
- [ ] Nema dodatnih sekcija i nema pominjanja integracija.
