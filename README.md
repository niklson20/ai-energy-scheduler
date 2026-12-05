# ai-energy-scheduler

**Energetski svesno raspoređivanje AI poslova u mikromreži data centra.** Odložive AI poslove (treniranje modela, batch obrada, evaluacija) ne treba pokretati u satima kada je struja skupa ili kada nema dovoljno solarne energije. Aplikacija simulira data centar sa solarnom elektranom i ograničenim priključkom na mrežu i pohlepnim (Greedy) algoritmom bira termine poslova u okviru njihovih rokova. Rezultat poredi sa naivnim rasporedom, u kome svaki posao počinje odmah po dolasku, po trošku energije, emisiji CO₂, iskorišćenosti solarne energije, vršnoj snazi iz mreže i broju nezavršenih poslova.

![Dashboard aplikacije](docs/rezultati/screenshots/dashboard.png)

Ostale stranice: [Podešavanja](docs/rezultati/screenshots/podesavanja.png), [Rezultati](docs/rezultati/screenshots/rezultati.png), [Izveštaj](docs/rezultati/screenshots/izvestaj.png), [O aplikaciji](docs/rezultati/screenshots/o_aplikaciji.png).

Izveštaj o projektu (arhitektura, algoritam, scenariji, mogućnosti integracije): [docs/izvestaj/Energetski svesno raspoređivanje AI poslova u mikromreži data centra — izveštaj.md](<docs/izvestaj/Energetski svesno raspoređivanje AI poslova u mikromreži data centra — izveštaj.md>).

## Ključni rezultati

Tri scenarija iz projektnog zadatka, sa realnim satnim podacima za 2023. godinu, limitom mreže 1.000 kW i solarnom elektranom od 1.500 kW (Greedy u odnosu na naivni raspored):

| Pokazatelj | Visok solarni prinos | Smanjen solarni prinos | Više poslova, kratki rokovi |
|---|---|---|---|
| Ukupan trošak energije | 1.289,00 € → 1.100,80 € (−14,6 %) | 2.036,38 € → 1.970,46 € (−3,2 %) | 2.008,64 € → 1.407,95 € (−29,9 %) |
| Iskorišćenost solarne energije | 90,0 % → 100,0 % (+10,0 pp) | 100,0 % → 100,0 % (0 pp) | 98,7 % → 100,0 % (+1,3 pp) |
| Emisija CO₂ | 5.562,0 kg → 5.029,7 kg (−9,6 %) | 6.283,1 kg → 5.983,3 kg (−4,8 %) | 8.685,4 kg → 6.339,7 kg (−27,0 %) |
| Vršna snaga iz mreže | 1.142 kW → 990 kW (−13,2 %) | 1.140 kW → 980 kW (−14,1 %) | 1.865 kW → 983 kW (−47,3 %) |
| Nezavršeni poslovi | 0 → 0 | 0 → 4 | 0 → 11 |

- U sunčan dan Greedy pomera poslove ka podnevu, koristi svu solarnu proizvodnju i štedi 14,6 % troška za isti obavljeni posao.
- U druga dva scenarija Greedy ne pokreće sve poslove, jer za njih ne nalazi termin u roku ispod limita mreže. Manji trošak i emisija tada **nisu ušteda za isti obavljeni posao**, jer naivni raspored plaća i te poslove. Aplikacija to navodi i u zaključku.
- Naivni raspored probija limit mreže od 1.000 kW u sva tri scenarija, a Greedy ga poštuje.

Tabele po scenarijima i tumačenje: [docs/rezultati/rezultati_scenarija.md](docs/rezultati/rezultati_scenarija.md).

## Tehnologije

- **Python** (provereno sa Python 3.13.2)
- **NiceGUI**: korisnički interfejs u Python-u, sa Tailwind klasama i jednim CSS fajlom teme (`app/styles/theme.css`)
- **ECharts** (kroz NiceGUI, `ui.echart`): grafikoni
- **fpdf2**: izvoz izveštaja u PDF, sa fontom DejaVu Sans (licenca u `app/assets/fonts/LICENSE`)
- **pytest**: testovi simulacije
- **requests** i **pandas**: skripte za preuzimanje i pripremu podataka (`scripts/`)

## Instalacija i pokretanje

Iz korena projekta:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

Pokretanje aplikacije (otvara se u pregledaču na http://localhost:8080):

```bash
python main.py
```

Testovi:

```bash
pytest
```

Simulacija jednog scenarija bez korisničkog interfejsa (tabela pokazatelja, raspored poslova i zaključak):

```bash
python -m simulation.runner --scenario visok_solar     # ili nizak_solar, mnogo_poslova
```

Poređenje Greedy-ja sa potpunom pretragom termina za scenarije u kojima Greedy ne pokreće sve poslove (traje oko dva minuta):

```bash
python scripts/greedy_vs_exact.py
```

Pripremljeni podaci su u repozitorijumu, pa za pokretanje nije potrebno ništa preuzimati.

## Struktura projekta

```text
ai-energy-scheduler/
├── main.py              # pokretanje aplikacije
├── requirements.txt
├── simulation/          # poslovna logika, bez UI koda
│   ├── models.py        # poslovi, parametri i rezultati simulacije
│   ├── data_loader.py   # učitavanje i provera podataka i poslova za period
│   ├── balance.py       # energetski bilans po satu
│   ├── metrics.py       # pokazatelji i poređenje dva rasporeda
│   ├── schedulers.py    # naivni i Greedy raspored
│   ├── scenarios.py     # tri scenarija
│   ├── conclusions.py   # tekstovi zaključka i detaljne analize
│   ├── formatting.py    # srpski format brojeva, datuma i vremena
│   └── runner.py        # run_simulation: oba algoritma nad istim podacima; komandna linija
├── app/                 # korisnički interfejs (NiceGUI)
│   ├── pages/           # Dashboard, Podešavanja, Rezultati, Izveštaj, O aplikaciji
│   ├── components/      # sidebar, zaglavlje, KPI kartice, grafikoni, kontrole
│   ├── state.py         # parametri i poslednji rezultat simulacije
│   ├── report_pdf.py    # PDF izveštaj
│   ├── assets/          # ilustracije, logotipi i font za PDF
│   └── styles/theme.css # boje, tipografija i dimenzije
├── data/                # realni satni podaci, osnovna potrošnja i skupovi poslova
├── scripts/             # preuzimanje i priprema podataka, poređenje Greedy-ja sa potpunom pretragom
├── tests/               # pytest testovi za simulation/
├── docs/
│   ├── zadatak/         # projektni zadatak, izvori podataka, UI specifikacija, slike izgleda
│   ├── izvestaj/        # izveštaj o projektu i dijagram arhitekture
│   └── rezultati/       # rezultati scenarija i screenshot-ovi aplikacije
└── tasks/               # plan i faze izrade
```

Korisnički interfejs samo poziva `simulation.runner.run_simulation(...)` i prikazuje rezultat. Proračuni se ne ponavljaju u UI-ju.

## Algoritam

Za svaki sat simulacija računa energetski bilans: opterećenje = osnovna potrošnja + poslovi koji rade u tom satu; solarna energija se troši prva, a ostatak se uzima iz mreže i plaća po satnoj ceni.

**Naivni raspored:** svaki posao počinje u svom najranijem vremenu pokretanja. Limit mreže se ne proverava, pa se njegovo probijanje vidi u vršnoj snazi.

**Greedy raspored:**

1. Poslovi se sortiraju po roku, rastuće (EDF). Kod istog roka prvo ide posao sa većom energijom, pa po ID-u.
2. Za svaki posao razmatraju se svi počeci od najranijeg vremena pokretanja do poslednjeg sa kojim se posao završava u roku.
3. Početak je izvodljiv ako ni u jednom satu snaga iz mreže, uz već raspoređene poslove, ne prelazi maksimalnu snagu iz mreže.
4. Bira se izvodljiv početak sa najmanjim dodatnim troškom energije, a kod jednakog troška raniji početak.
5. Ako izvodljivog početka nema, posao ostaje nezavršen (neraspoređen).

Posao se izvršava u jednom neprekidnom bloku. Oba algoritma rade nad istim podacima i istim periodom.

## Podaci i ograničenja modela

| Podatak | Izvor |
|---|---|
| Solarna proizvodnja po 1 kWp (Novi Sad, 2023) | PVGIS, © European Communities |
| Satna cena električne energije za Srbiju | Ember, European wholesale electricity prices (podaci ENTSO-E), CC-BY-4.0 |
| Faktor emisije CO₂ po satu | izračunat iz proizvodnje po vrsti elektrane (ENTSO-E Transparency Platform) i emisionih faktora IPCC AR5 |
| Osnovna potrošnja data centra i AI poslovi | sopstveni simulacioni model |

Izvori, licence, datumi preuzimanja i sve transformacije podataka opisani su u [data/README.md](data/README.md).

Ograničenja modela:

- Vremenski korak je 1 sat. Satni podaci postoje samo za 2023. godinu (2. 1. – 31. 12. 2023), jer PVGIS nema novije podatke.
- Višak solarne energije se gubi: nema baterije ni predaje u mrežu.
- Posao se ne prekida, nego se izvršava u jednom neprekidnom bloku.
- Faktor emisije CO₂ opisuje proizvodnju u Srbiji, bez uvoza i izvoza struje. Emisija se računa samo za energiju preuzetu iz mreže.
- Osnovna potrošnja data centra i AI poslovi su simulirani, a ne izmereni. Za period od više dana dnevni skup poslova se ponavlja svakog dana.
- Greedy je heuristika: poslove raspoređuje jedan po jedan i ne garantuje najbolji mogući raspored. U scenariju sa smanjenim solarnim prinosom ostavlja 4 posla nepokrenuta, a za isti obavljeni posao je skuplji od naivnog rasporeda ([docs/rezultati/rezultati_scenarija.md](docs/rezultati/rezultati_scenarija.md)).

## Način rada

Projekat je rađen prema planu, fazu po fazu:

- [tasks/00_plan.md](tasks/00_plan.md): usvojene odluke (domenski model, algoritmi, scenariji, odluke o izgledu), arhitektura i spisak faza;
- `tasks/01_podaci.md` … `tasks/11_testiranje_i_predaja.md`: zadaci i kriterijumi prihvatanja svake faze;
- [docs/](docs/):
  - [docs/zadatak/](docs/zadatak/): projektni zadatak, izvori podataka, UI specifikacija i referentne slike izgleda svake stranice (`docs/zadatak/UI_slike/`);
  - [docs/izvestaj/](docs/izvestaj/): izveštaj o projektu ([.md](<docs/izvestaj/Energetski svesno raspoređivanje AI poslova u mikromreži data centra — izveštaj.md>) i .docx) i dijagram arhitekture;
  - [docs/rezultati/](docs/rezultati/): rezultati scenarija i snimci ekrana aplikacije.
