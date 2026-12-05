# Faza 09 — Izveštaj i PDF izvoz

**Referentna slika:** `docs/zadatak/UI_slike/izvestaj_simulacije.jpeg`
**Ruta:** `/izvestaj`
**Izvor zahteva:** slika, projektni zadatak §2 („Očekivani rezultati“), `tasks/00_plan.md` §1.4 i §1.9.

---

## Raspored (odozgo nadole)

```
Zaglavlje: „Izveštaj simulacije“ + podnaslov                 [⬇ Preuzmi PDF]
Osnovne informacije            │ Ušteda u troškovima (zelena kartica)
Sažetak rezultata              │ Poređenje sa naivnim rasporedom (tabela)
Detaljna analiza (cela širina)
Zaključak (cela širina, zelena traka sa ilustracijom)
```

---

## Sekcije

### 9.1. Zaglavlje

- Naslov: **„Izveštaj simulacije“**.
- Podnaslov: „Pregled rezultata i ostvarenih ušteda“.
- Desno: outline dugme sa ikonom `download` i tekstom „Preuzmi PDF“ (vidi 9.8). Nema badge-a statusa ni zupčanika.

### 9.2. Osnovne informacije

Kartica sa ikonom `settings` i naslovom „Osnovne informacije“. Tri reda razdvojena tankim linijama, svaki sa ikonom, labelom i vrednošću:

| Ikona | Labela | Vrednost |
|---|---|---|
| `calendar_month` | Period simulacije | „24.06.2025 – 25.06.2025“ |
| `science` | Izabrani scenario | naziv scenarija iz `result.params.scenario_id`, ili „Prilagođeno“ ako je `scenario_id` `None`, tj. ako je posle izbora scenarija bilo šta menjano: poslovi, period, limit mreže ili PV snaga (`05_ui_osnova.md` §5.6) |
| `layers` | Korišćeni algoritam | „Greedy“ |

### 9.3. Ušteda u troškovima

- Kartica sa pozadinom `--optimized-soft`. Levo ilustracija `app/assets/images/usteda_novcici.png`, zatim tanka vertikalna linija, pa sadržaj desno:
  - naslov „Ušteda u troškovima“;
  - velika vrednost (≈ 40 px / 700): strelica nadole `--optimized` + procenat uštede, npr. „↓ 18,7 %“;
  - ispod: „94,70 € u odnosu na naivni raspored“ (iznos podebljan).
- Ako je Greedy jeftiniji, ali ima nezavršenih poslova: naslov „Promena troškova“, a pozadina, strelica i procenat ostaju kao u povoljnom slučaju (isto kao KPI kartica troška). Ispod piše „65,92 € manje u odnosu na naivni raspored“, bez dodatne napomene, jer razliku objašnjavaju Detaljna analiza i Zaključak. Reč „ušteda“ se ne koristi, jer naivni raspored plaća i poslove koje Greedy nije pokrenuo, pa manji trošak nije ušteda za isti obavljeni posao (OP-7, odluka autora). To se dešava u scenarijima „Dan sa smanjenim solarnim prinosom“ (4 nezavršena posla) i „Povećan broj poslova i kratki rokovi“ (11 poslova).
- Ako je Greedy skuplji: naslov „Promena troškova“, strelica nagore u `--danger`, pozadina `--danger-bg` i tekst „… više u odnosu na naivni raspored“. Ne prikazivati negativnu uštedu kao uštedu.
- Ako su troškovi jednaki: naslov „Bez promene troškova“, pozadina `--bg-surface-muted`, vrednost „0 %“ u `--text-muted`, bez strelice (`00_plan.md` §1.4).

### 9.4. Sažetak rezultata

Kartica sa ikonom `bar_chart` i naslovom „Sažetak rezultata“. Pet redova razdvojenih linijama: obojeni kvadrat sa ikonom (boje iz KPI palete, `05_ui_osnova.md` §5.8), naziv i podebljana vrednost Greedy rasporeda poravnata desno:

- Ukupan trošak energije;
- Emisija CO₂;
- Iskorišćenost solarne energije;
- Vršna snaga iz mreže;
- Nezavršeni poslovi.

### 9.5. Poređenje sa naivnim rasporedom

- Kartica sa ikonom `balance` i naslovom „Poređenje sa naivnim rasporedom“.
- Tabela (zaglavlje `--bg-surface-muted`):

  | Metrika | Naivni raspored | Greedy raspored | Poboljšanje |
  |---|---|---|---|
  | Trošak energije | | | badge „↓ −18,7 %“ |
  | Emisija CO₂ | | | badge „↓ −20,1 %“ |
  | Iskorišćenost solarne energije | | | badge „↑ +5,5 pp“ |
  | Vršna snaga | | | badge „↓ −11,4 %“ |

- Badge „Poboljšanje“ je zelen (`--success-bg` / `--success`) kada je promena povoljna, a crven (`--danger-bg` / `--danger`) kada je nepovoljna (`metrics.compare`). Bez promene je siv (`--bg-surface-muted` / `--text-muted`), bez strelice, npr. „0 %“ ili „0 pp“.

### 9.6. Detaljna analiza

- Kartica preko cele širine, sa ikonom `tune` i naslovom „Detaljna analiza“.
- Stavke iz `conclusions.detailed_analysis(result)` (faza 04, 4.5), razdvojene linijama, uključujući stavke za upozorenja iz `result.warnings`. Iste stavke ulaze i u PDF (9.8). Svaka ima ikonu (`check_circle` zelena za `ok`, `warning` u `--warning` za `upozorenje`), **podebljan naslov**, crticu i opis.

### 9.7. Zaključak

- Traka preko cele širine sa pozadinom `--optimized-soft`.
- Levo: velika zelena ikona `check_circle` i naslov „Zaključak“ (≈ 28 px / 700). Zatim tanka vertikalna linija, pa tekst iz `conclusions.conclusion(result)` (≈ 16 px).
- Desno: ilustracija `app/assets/images/zakljucak_traka.png` (vetrenjače i solarni paneli), poravnata dole desno.
- Traka je posebna sekcija Izveštaja, kao na slici, a ne kartica „Zaključak“ sa Dashboard-a (`06_dashboard.md` §6.8), pa se ne krši pravilo „Ista komponenta na svim stranicama“ (`00_plan.md` §1.9). Tekst je isti, iz `conclusions.conclusion(result)`, a kartica na Dashboard-u ostaje nepromenjena (odluka autora).

### 9.8. Preuzmi PDF

- PDF sadrži iste sekcije istim redom (9.2–9.7) kao tekst i tabele. Ilustracije nisu obavezne.
- Jedna mala biblioteka, preporuka `fpdf2`, sa TTF fontom koji podržava srpsku latinicu (č, ć, ž, š, đ), npr. DejaVu Sans u `app/assets/fonts/`.
- Generisanje u `app/report_pdf.py`. Svi tekstovi i brojevi dolaze iz istih funkcija kao na stranici (`conclusions`, `formatting`). Preuzimanje preko `ui.download`, naziv fajla npr. `izvestaj_simulacije_2025-06-24.pdf`.
- Bez rezultata: dugme je disabled.

### 9.9. Stanja

- Bez rezultata: zaglavlje (dugme disabled) i `empty_state()`.
- Izveštaj prati stanje kao Rezultati (`08_rezultati.md` §8.7): mali `ui.timer` (npr. svakih 0,5 s) poredi `state.last_result` identitetom (`is`) sa prikazanim i, samo kada se promeni, osveži sadržaj i dugme „Preuzmi PDF“. Izveštaj nema badge, pa ne prati status. Kada se simulacija pokrenuta na drugoj stranici ili u drugoj kartici pregledača završi, novi izveštaj se prikaže bez ponovnog učitavanja stranice. Tokom simulacije i posle greške ostaje prethodni izveštaj (ili `empty_state()`), bez nove poruke. Bez promene rezultata ništa se ne pravi ponovo (odluka autora).

---

## Kontrolna lista za vizuelnu proveru (screenshot vs. `izvestaj_simulacije.jpeg`)

- [ ] Raspored: 2 + 2 kartice, zatim 2 kartice preko cele širine, kao na slici.
- [ ] Dugme „Preuzmi PDF“ gore desno, outline stil.
- [ ] Kartica uštede sa ilustracijom, velikim procentom i iznosom.
- [ ] Tabela poređenja sa zelenim i crvenim badge-ovima.
- [ ] Nazivi ujednačeni („Naivni“, „Greedy“, „Iskorišćenost solarne energije“).
- [ ] Brojevi u srpskom formatu.

## Funkcionalni kriterijumi

- [ ] Svi brojevi i tekstovi na stranici i u PDF-u su iz `SimulationResult`.
- [ ] PDF ispravno prikazuje srpska slova.
- [ ] Tekstovi su tačni i kada Greedy nije bolji.
- [ ] Dodata je samo jedna nova zavisnost (PDF biblioteka).
