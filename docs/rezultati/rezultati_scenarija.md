# Rezultati scenarija

Rezultati simulacije za tri scenarija iz projektnog zadatka (§2): dan sa visokom solarnom proizvodnjom, dan sa smanjenom solarnom proizvodnjom i scenario sa povećanim brojem poslova i kratkim rokovima. Svaki scenario poredi naivni raspored (svaki posao počinje odmah po dolasku) i Greedy raspored (`tasks/00_plan.md` §1.5).

## Kako su rezultati dobijeni

- Simulacija je pokrenuta iz aplikacije (Dashboard → izbor scenarija → „Pokreni simulaciju“), sa podrazumevanim parametrima: maksimalna snaga iz mreže **1.000 kW**, instalisana solarna snaga **1.500 kW** (`tasks/00_plan.md` §4, OP-6).
- Brojevi su prepisani sa stranica Dashboard i Izveštaj. Isti su kao u izlazu komande `python -m simulation.runner --scenario <id>` za isti scenario.
- Podaci su realni satni podaci za 2023. godinu (PVGIS, Ember, ENTSO-E). Osnovna potrošnja data centra i AI poslovi su simulirani (`data/README.md`).

| Scenario | id | Datum | Poslovi | Dnevna PV energija |
|---|---|---|---|---|
| Dan sa visokim solarnim prinosom | `visok_solar` | 13.06.2023 | `osnovni.csv`, 25 poslova (9.310 kWh) | 6,03 kWh/kWp |
| Dan sa smanjenim solarnim prinosom | `nizak_solar` | 15.06.2023 | `osnovni.csv`, 25 poslova (9.310 kWh) | 1,43 kWh/kWp |
| Povećan broj poslova i kratki rokovi | `mnogo_poslova` | 09.06.2023 | `povecan_kratki_rokovi.csv`, 50 poslova (18.260 kWh) | 5,20 kWh/kWp |

## Zbirni pregled (Greedy u odnosu na naivni raspored)

| Pokazatelj | Visok solarni prinos | Smanjen solarni prinos | Više poslova, kratki rokovi |
|---|---|---|---|
| Ukupan trošak energije | 1.289,00 € → 1.100,80 € (−14,6 %) | 2.036,38 € → 1.970,46 € (−3,2 %) | 2.008,64 € → 1.407,95 € (−29,9 %) |
| Iskorišćenost solarne energije | 90,0 % → 100,0 % (+10,0 pp) | 100,0 % → 100,0 % (0 pp) | 98,7 % → 100,0 % (+1,3 pp) |
| Emisija CO₂ | 5.562,0 kg → 5.029,7 kg (−9,6 %) | 6.283,1 kg → 5.983,3 kg (−4,8 %) | 8.685,4 kg → 6.339,7 kg (−27,0 %) |
| Vršna snaga iz mreže | 1.142 kW → 990 kW (−13,2 %) | 1.140 kW → 980 kW (−14,1 %) | 1.865 kW → 983 kW (−47,3 %) |
| Nezavršeni poslovi | 0 → 0 | 0 → 4 | 0 → 11 |

Manji trošak i manja emisija u drugom i trećem scenariju **nisu ušteda za isti obavljeni posao**, jer Greedy raspored nije pokrenuo sve poslove, a naivni raspored ih plaća (objašnjenje je ispod).

---

## 1. Dan sa visokim solarnim prinosom (13.06.2023)

| Pokazatelj | Naivni | Greedy | Promena |
|---|---|---|---|
| Ukupan trošak energije | 1.289,00 € | 1.100,80 € | −14,6 % |
| Iskorišćenost solarne energije | 90,0 % | 100,0 % | +10,0 pp |
| Emisija CO₂ | 5.562,0 kg | 5.029,7 kg | −9,6 % |
| Vršna snaga iz mreže | 1.142 kW | 990 kW | −13,2 % |
| Nezavršeni poslovi | 0 | 0 | — |

**Očekivano:** poslovi se pomeraju u sate sa solarnim viškom, raste iskorišćenost solara.

**Rezultat:** odgovara očekivanju.

- Greedy raspored pomera poslove ka podnevu. Kod Greedy rasporeda 20 od 25 poslova počinje između 08:00 i 15:00, a kod naivnog 9. Solarna proizvodnja je tog dana najveća između 10:00 i 14:00 (996–1.196 kW), a cena je tada i najniža (0,070–0,085 €/kWh).
- Naivni raspored ne iskoristi 10 % solarne energije, jer se u podne potrošnja ne poklapa sa proizvodnjom (višak solara se gubi, `tasks/00_plan.md` §1.2). Greedy iskoristi svu solarnu proizvodnju.
- Ušteda je 188,20 € (14,6 %) za isti obavljeni posao, jer su svi poslovi završeni u roku.
- Naivni raspored probija limit mreže tokom 5 sati perioda, najviše za 142 kW. Greedy raspored poštuje limit (vršna snaga 990 kW).

Zaključak iz aplikacije: „Greedy raspored omogućava uštedu od 14,6 % u troškovima energije, smanjenje emisije CO₂ za 9,6 % i povećanje iskorišćenosti solarne energije za 10,0 pp.“

## 2. Dan sa smanjenim solarnim prinosom (15.06.2023)

| Pokazatelj | Naivni | Greedy | Promena |
|---|---|---|---|
| Ukupan trošak energije | 2.036,38 € | 1.970,46 € | −3,2 % |
| Iskorišćenost solarne energije | 100,0 % | 100,0 % | 0 pp |
| Emisija CO₂ | 6.283,1 kg | 5.983,3 kg | −4,8 % |
| Vršna snaga iz mreže | 1.140 kW | 980 kW | −14,1 % |
| Nezavršeni poslovi | 0 | 4 | — |

**Očekivano:** manji efekat solara, poslovi prate jeftinije sate.

**Rezultat:** delimično odgovara očekivanju. Ponašanje koje se razlikuje od očekivanog objašnjeno je ispod. Podaci, scenario i algoritam nisu menjani da bi rezultat izgledao bolje.

- **Iskorišćenost solara je 100 % u oba rasporeda.** Solarna proizvodnja tog dana je najviše 392 kW, a osnovna potrošnja je 400–580 kW, pa osnovna potrošnja u svakom satu troši svu solarnu energiju. To je najbolji mogući ishod, pa promena „0 pp“ nije problem (`tasks/04_scenariji_i_runner.md` §4.5).
- **Poslovi prate jeftinije sate dok to limit mreže dozvoljava.** Najjeftiniji sati su od 11:00 do 16:00 (0,091–0,099 €/kWh), a najskuplji od 19:00 do 21:00 (0,140–0,156 €/kWh). Greedy raspored poslove pomera u sate od 11:00 do 15:00 i u noćne sate (01:00–02:00), ali je sa malo solara mreža u tim satima brzo puna. Od 11:00 do 24:00 Greedy raspored iz mreže uzima 892–980 kW, pa poslovi koji se obrađuju kasnije idu u skuplje večernje sate.
- **4 posla nisu pokrenuta:** Batch obrada #9, Batch obrada #14, Evaluacija #18 i Batch obrada #21, ukupno 980,0 kWh. Svi imaju rok 24, pa ih Greedy (EDF, po roku rastuće) obrađuje poslednje. Tada u njihovom vremenskom prozoru (od 11:00 ili 17:00 do 24:00) nema termina ispod maksimalne snage iz mreže.
- **Manji trošak i emisija nisu ušteda.** Aplikacija to kaže u Zaključku i u Detaljnoj analizi: „Greedy raspored ima 3,2 % manji trošak energije i 4,8 % manju emisiju CO₂, ali nije pokrenuo 4 posla (980,0 kWh), koje naivni raspored plaća. Zato ova razlika nije ušteda za isti obavljeni posao.“ Isti scenario bez ta 4 posla daje za naivni raspored 1.935,39 € i 5.955,6 kg CO₂, a za Greedy 1.970,46 € i 5.983,3 kg (`tasks/00_plan.md` §4, OP-7). Za isti obavljeni posao Greedy je u ovom scenariju skuplji i ima veću emisiju.
- Naivni raspored probija limit mreže tokom 7 sati perioda, najviše za 140 kW. Greedy raspored poštuje limit (vršna snaga 980 kW).

## 3. Povećan broj poslova i kratki rokovi (09.06.2023)

| Pokazatelj | Naivni | Greedy | Promena |
|---|---|---|---|
| Ukupan trošak energije | 2.008,64 € | 1.407,95 € | −29,9 % |
| Iskorišćenost solarne energije | 98,7 % | 100,0 % | +1,3 pp |
| Emisija CO₂ | 8.685,4 kg | 6.339,7 kg | −27,0 % |
| Vršna snaga iz mreže | 1.865 kW | 983 kW | −47,3 % |
| Nezavršeni poslovi | 0 | 11 | — |

**Očekivano:** manje slobode, mogući neraspoređeni poslovi, vršna snaga blizu limita.

**Rezultat:** odgovara očekivanju.

- Prozor poslova je kratak (rok − dolazak − trajanje = 0–2 h), pa Greedy ima malo izbora. Mnogi poslovi počinju odmah ili sat-dva posle dolaska.
- **Vršna snaga Greedy rasporeda je 983 kW**, blizu limita od 1.000 kW. Naivni raspored uzima i do 1.865 kW i probija limit u 12 sati, najviše za 865 kW.
- **11 poslova nije pokrenuto** (6.030,0 kWh), jer za njih nije pronađen termin u roku ispod maksimalne snage iz mreže. Zaključak iz aplikacije: „Greedy raspored ima 29,9 % manji trošak energije, 27,0 % manju emisiju CO₂ i 1,3 pp veću iskorišćenost solarne energije, ali nije pokrenuo 11 poslova (6.030,0 kWh), koje naivni raspored plaća. Zato ova razlika nije ušteda za isti obavljeni posao.“
- Veliki deo razlike od 29,9 % potiče od nepokrenutih poslova. Isti scenario bez tih 11 poslova daje za naivni raspored 1.441,74 € i 6.376,5 kg CO₂, a za Greedy 1.407,95 € i 6.339,7 kg. To je dodatna provera istom simulacijom (`simulation.runner.run_simulation` bez tih poslova) i aplikacija je ne prikazuje.

## Zajedničko za sva tri scenarija

- **Naivni raspored probija limit mreže od 1.000 kW u sva tri scenarija** (5, 7 i 12 sati). On limit ne proverava (`tasks/00_plan.md` §1.5 i OP-6). Aplikacija to prikazuje kao upozorenje u Detaljnoj analizi, a probijanje se vidi u vršnoj snazi.
- **Greedy raspored poštuje limit u sva tri scenarija**, a vršna snaga mu je za 13–47 % manja nego kod naivnog rasporeda.
- Greedy bira termin po najmanjem dodatnom trošku (`tasks/00_plan.md` §1.5). Emisija CO₂ se ne optimizuje direktno, već se menja kao posledica izabranih termina.
