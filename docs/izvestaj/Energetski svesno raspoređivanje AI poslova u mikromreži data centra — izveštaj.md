# Energetski svesno raspoređivanje AI poslova u mikromreži data centra


**Predmet:** Napredni infrastrukturni sistemi\
**Student:** Nikola Jovičić\
**Broj indeksa:** E5 36/2026\
**Izvorni kod:** https://github.com/niklson20/ai-energy-scheduler


## 1. Uvod

Data centri specijalizovani za veštačku inteligenciju troše mnogo električne energije. Deo tog opterećenja čine odloživi poslovi, kao što su treniranje modela, batch obrada podataka i evaluacija. Ako se pokreću u satima visoke cene ili niske proizvodnje iz obnovljivih izvora, rastu trošak, emisija CO₂ i opterećenje priključka na mrežu.

Cilj projekta je simulaciona aplikacija koja za svaki odloživi AI posao u data centru sa sopstvenom solarnom elektranom bira najjeftiniji izvodljiv termin u okviru roka, uz poštovanje maksimalne snage iz mreže, i poredi taj raspored sa naivnim, u kome svaki posao počinje odmah po dolasku. Rasporedi se porede po pet pokazatelja: trošak električne energije, iskorišćenost solarne energije, emisija CO₂, vršna snaga iz mreže i broj nezavršenih poslova. Aplikacija koristi realne istorijske satne podatke za Srbiju iz 2023. godine, a korisnik kroz grafički interfejs menja parametre i ponovo pokreće simulaciju.

## 2. Opis sistema i ulazni podaci

Mikromreža ima tri dela: solarnu elektranu, priključak na elektroenergetsku mrežu sa ograničenom snagom i data centar. Data centar ima osnovno neodloživo opterećenje i listu odloživih AI poslova. Vremenski korak simulacije je 1 sat, pa je energija u kWh tokom jednog sata brojčano jednaka snazi u kW.

### 2.1. Komponente

- **Solarna elektrana** (Novi Sad): proizvodnja po satu je $PV(t) = p(t) \cdot P_{\text{inst}}$, gde je $p(t)$ proizvodnja po 1 kWp (kolona `pv_kw_per_kwp`), a $P_{\text{inst}}$ instalisana snaga. Instalisana snaga je parametar (podrazumevano 1.500 kW). Izražava se u kWp (vršna snaga panela), a 1 kWp odgovara 1 kW instalisane snage.
- **Priključak na mrežu**: daje energiju koja nedostaje, po satnoj ceni i sa satnim faktorom emisije CO₂. Maksimalna snaga iz mreže je parametar (podrazumevano 1.000 kW).
- **Data centar**: osnovna potrošnja (upiti korisnika, hlađenje, mrežna oprema) ne može da se pomeri. Odloživi su samo AI poslovi: trening modela, batch obrada i evaluacija.
- **Modul za raspoređivanje** bira početak svakog posla, a **modul za bilans i analizu** računa energetski bilans po satu i pokazatelje.

Višak solarne energije se gubi, jer model nema bateriju ni predaju u mrežu.

**Podrazumevane vrednosti.** Limit od 1.000 kW je postavljen malo ispod vršne snage koju naivni raspored uzima iz mreže (oko 1.140 kW u prva dva scenarija), da bi ograničenje mreže uticalo na raspored. Solarna elektrana od 1.500 kW pokriva oko četvrtine godišnje potrošnje modela i dovoljno je velika da izbor termina ima vidljiv efekat. Obe vrednosti korisnik može da promeni.

### 2.2. Ulazni podaci

Tabela 1 prikazuje ulazne podatke, njihove izvore i vrstu.

*Tabela 1. Ulazni podaci, izvori i vrsta podataka*

| Podatak | Jedinica | Izvor | Vrsta |
| --- | --- | --- | --- |
| Solarna proizvodnja po 1 kWp, Novi Sad, 2023. | kW | PVGIS (EU JRC), baza SARAH3 [1] | realni podaci |
| Cena električne energije za Srbiju, day-ahead | €/kWh | Ember (podaci ENTSO-E), CC-BY-4.0 [2] | realni podaci |
| Faktor emisije CO₂ | g/kWh | izračunat iz ENTSO-E proizvodnje po vrsti elektrane [4] i faktora IPCC AR5 [5] | realni podaci + faktori |
| Osnovna potrošnja data centra | kW | sopstveni model, 400–580 kW, 11.760 kWh dnevno | simulirano |
| AI poslovi | kW, h | sopstveni model, fiksni seed | simulirano |
| Maksimalna snaga iz mreže, instalisana solarna snaga | kW | korisnik | parametar |

Gde god je bilo moguće, korišćeni su realni satni podaci za Srbiju iz javnih izvora. Simulirani su samo potrošnja data centra i AI poslovi, za koje javnih podataka nema.

**Period.** Podaci pokrivaju period od 2. 1. do 31. 12. 2023. (8.736 sati), jer PVGIS nema satne podatke posle 2023. Vreme je svedeno na lokalno (`Europe/Belgrade`), pa dan prelaska na letnje računanje vremena ima 23 sata, a na zimsko 25.

**Solarna proizvodnja** je satna proizvodnja sistema od 1 kWp u Novom Sadu iz PVGIS-a [1] (baza SARAH3, gubici 14 %, optimalan nagib 39°), koju aplikacija množi instalisanom snagom. **Cene** su day-ahead cene za Srbiju (ENTSO-E, preuzete od Embera [2]), proverene za 13. 6. 2023. na platformi Energy-Charts [3].

**Faktor emisije CO₂** za svaki sat je prosek emisionih faktora vrsta elektrana iz IPCC AR5 [5] (lignit 820, gas 490, biomasa 230, hidroelektrane 24, vetar 11 g/kWh), ponderisan stvarnom proizvodnjom po vrsti elektrane u Srbiji sa ENTSO-E [4]. Prosek za 2023. je 514 g/kWh (233–763 g/kWh), jer lignit daje 59,2 % proizvodnje.

**Osnovna potrošnja** je sopstveni model koji prati oblik primera iz materijala za projekat: raste za 10 kW po satu, od 400 kW u 00 h do 580 kW u 18 h, a zatim pada do 430 kW u 23 h. **AI poslove** generiše skripta sa fiksnim seed-om, pa su uvek isti.

### 2.3. AI poslovi

Svaki posao ima snagu (kW), trajanje (h), najranije vreme početka (dolazak) i rok do kog mora da se završi. Posao se izvršava u jednom neprekidnom bloku i važi $\text{dolazak} \le \text{početak}$ i $\text{početak} + \text{trajanje} \le \text{rok}$.

Tabela 2 prikazuje dva skupa poslova.

*Tabela 2. Skupovi AI poslova*

| Skup poslova | Broj poslova | Slobodan prozor (rok − dolazak − trajanje) | Ukupna energija |
| --- | --- | --- | --- |
| `osnovni.csv` | 25 | 4–12 h | 9.310 kWh |
| `povecan_kratki_rokovi.csv` | 50 | 0–2 h | 18.260 kWh |

Snaga posla je 50–250 kW, a trajanje 1–4 h. Korisnik može da doda, izmeni ili obriše posao na stranici Podešavanja.

## 3. Arhitektura aplikacije

Aplikacija ima tri sloja: podatke (`data/`), simulaciju (`simulation/`) i korisnički interfejs (`app/`), prikazana na slici 1. Ključno pravilo je da interfejs simulaciju pokreće samo preko `run_simulation` i da nijedan proračun ne ponavlja: za poređenje rasporeda, tekst zaključka, provere unosa i formatiranje brojeva koristi gotove funkcije iz `simulation/`. Zato se simulacija može testirati i pokretati bez interfejsa.

![Arhitektura aplikacije: tri sloja i tok jedne simulacije](arhitektura.png)

*Slika 1. Arhitektura aplikacije: tri sloja i tok jedne simulacije*

Strelice pokazuju pozive i tok podataka, a natpis na strelici kaže šta se prenosi: `state.py` šalje parametre funkciji `run_simulation` i dobija `SimulationResult`, `data_loader.py` čita CSV fajlove, a skripte iz `scripts/` ih prave. Moduli u isprekidanim okvirima su pomoćni i koriste ih i simulacija i interfejs.

### 3.1. Moduli i njihove odgovornosti

Tabela 3 navodi odgovornost svakog modula.

*Tabela 3. Moduli i njihove odgovornosti*

| Modul | Odgovornost |
| --- | --- |
| `simulation/models.py` | strukture podataka (dataclass): posao, parametri, satni ulazi, raspored, bilans, pokazatelji, rezultat |
| `simulation/data_loader.py` | učitavanje satnih podataka i poslova za period i sva pravila provere ulaza |
| `simulation/scenarios.py` | tri scenarija i ponavljanje dnevnog skupa poslova za period od više dana |
| `simulation/schedulers.py` | naivni i Greedy algoritam; vraćaju samo raspored |
| `simulation/balance.py` | energetski bilans po satu za dati raspored |
| `simulation/metrics.py` | pet pokazatelja i poređenje dva rasporeda |
| `simulation/runner.py` | `run_simulation`: jedina ulazna tačka simulacije; i pokretanje iz komandne linije |
| `simulation/conclusions.py`, `formatting.py` | tekst zaključka i analize; srpski format brojeva i datuma |
| `app/state.py` | parametri, poslednji rezultat i status simulacije, zajednički za sve stranice |
| `app/layout.py`, `app/pages/`, `app/components/` | zajednički raspored stranice, pet stranica i komponente koje se ponavljaju (KPI kartice, grafikoni, polja) |
| `app/report_pdf.py` | PDF izveštaja |
| `scripts/` | preuzimanje i priprema podataka; predlog dana za scenarije; poređenje Greedy-ja sa potpunom pretragom |

### 3.2. Tok jedne simulacije

1. Korisnik menja parametre na stranici, a `state.py` ih odmah upisuje u `SimulationParams`.
2. Dugme „Pokreni simulaciju“ poziva `state.run()`. On kopira parametre i poziva `run_simulation` u pozadinskoj niti, da interfejs ne bi stao.
3. `run_simulation` učitava satne podatke za period, proverava parametre i poslove i pokreće oba algoritma nad istim podacima.
4. Za svaki raspored računa bilans i pokazatelje i vraća `SimulationResult`: parametre, ulazne podatke, oba rasporeda i upozorenja.
5. `state.py` čuva rezultat, a stranice iz njega prikazuju KPI kartice, grafikone, zaključak i PDF.

### 3.3. Projektne odluke

1. **Simulacija ne zavisi od interfejsa.** Paket `simulation/` ne uvozi ništa iz `app/`. Zato se simulacija testira i pokreće iz komandne linije bez interfejsa, a interfejs može da se zameni bez izmene proračuna.
2. **`run_simulation` je čista funkcija.** Radi nad kopijom parametara, ne koristi globalno stanje, a rezultat čuva kopiju parametara sa kojima je dobijen. Zato kasnija izmena polja u interfejsu ne menja već prikazani rezultat.
3. **Algoritmi vraćaju samo raspored.** Bilans i pokazatelje za oba rasporeda računa isti kod (`balance.py`, `metrics.py`), pa razlika u rezultatu potiče samo od izbora termina.
4. **Pravila provere su na jednom mestu.** Pravila su u `data_loader.py`, a koriste ih i `run_simulation`, i polja na Dashboard-u i Podešavanjima, i dijalog za posao. Zato se pravila ne dupliraju i svuda su ista, a dijalog u poruci menja samo nazive polja.
5. **Greške su `ValueError` sa porukom na srpskom.** Interfejs prikazuje poruku bez prekida rada, a prethodni rezultat ostaje prikazan.
6. **Simulacija radi u pozadinskoj niti.** `state.run()` je pokreće van petlje interfejsa, pa interfejs ostaje odzivan tokom računanja, a status „Simulacija u toku...“ sprečava dvostruko pokretanje.

### 3.4. Model podataka i tehnologije

Strukture podataka su Python dataclass klase u `simulation/models.py`: `Job`, `SimulationParams`, `HourlyInputs`, `ScheduledJob`, `HourlyBalance`, `Metrics`, `ScheduleResult` i `SimulationResult`. Satni nizovi su liste iste dužine, a indeks je redni broj sata od početka perioda. Strukture su ugnežđene: `SimulationResult` sadrži parametre (`SimulationParams`), satne ulaze (`HourlyInputs`), oba rasporeda (`ScheduleResult`) i upozorenja, a svaki `ScheduleResult` sadrži termine poslova (`ScheduledJob`), satni bilans (`HourlyBalance`) i pokazatelje (`Metrics`).

Aplikacija je pisana u Python-u 3.13. Korisnički interfejs koristi NiceGUI, sa Tailwind klasama i jednim CSS fajlom teme, grafikoni ECharts (kroz NiceGUI), a PDF izveštaj fpdf2 sa fontom DejaVu Sans. Podaci se preuzimaju i pripremaju bibliotekama requests i pandas, a testovi koriste pytest.

### 3.5. Testiranje

Simulacija ima 161 automatski test (pytest), koji se pokreću bez korisničkog interfejsa. Pokrivaju učitavanje i proveru podataka i poslova, sa danima od 23 i 25 sati, oba algoritma, sa EDF redosledom i poštovanjem limita mreže u svakom satu posla, energetski bilans, pokazatelje, tekst zaključka i srpski format brojeva. Svi testovi prolaze (`python -m pytest`). Pored testova, skripta `scripts/greedy_vs_exact.py` poredi Greedy sa potpunom pretragom termina (poglavlje 6.2).

## 4. Model i energetski bilans po satu

Za svaki sat $t$ simulacija računa opterećenje, iskorišćenu solarnu energiju, snagu iz mreže, trošak i emisiju. Solarna energija se troši prva, a ostatak se uzima iz mreže. Isti proračun (`simulation/balance.py`) koriste oba algoritma, pa su rezultati uporedivi.

Opterećenje je zbir osnovne potrošnje i snage poslova koji rade u satu $t$. Posao sa početkom $s$ i trajanjem $d$ radi u satima $s, s+1, \ldots, s+d-1$, a neraspoređen posao ne troši energiju.

```math
L(t) = B(t) + \sum_{j:\; s_j \le t < s_j + d_j} P_j
```

```math
S(t) = \min\big(PV(t),\, L(t)\big) \qquad G(t) = \max\big(0,\, L(t) - PV(t)\big)
```

```math
C(t) = G(t) \cdot c(t) \qquad E(t) = G(t) \cdot e(t)
```

Oznake: $B$ je osnovna potrošnja, $P_j$ snaga posla $j$, $s_j$ njegov početak, $d_j$ njegovo trajanje, $PV$ solarna proizvodnja, $S$ iskorišćena solarna energija, $G$ snaga iz mreže, $c$ cena u €/kWh, a $e$ faktor emisije u g/kWh. Višak solarne energije, $PV(t) - S(t)$, se gubi i ne smanjuje trošak. Sat je označen kao probijanje limita kada je $G(t)$ veće od maksimalne snage iz mreže.

### 4.1. Pokazatelji

Tabela 4 prikazuje pet pokazatelja i način njihovog proračuna.

*Tabela 4. Pokazatelji rasporeda*

| Pokazatelj | Proračun | Bolje je |
| --- | --- | --- |
| Ukupan trošak energije (€) | Σ C(t) | manje |
| Iskorišćenost solarne energije (%) | Σ S(t) / Σ PV(t) × 100; nije definisana kada je Σ PV = 0 | više |
| Emisija CO₂ (kg) | Σ E(t) / 1000 | manje |
| Vršna snaga iz mreže (kW) | max G(t) | manje |
| Nezavršeni poslovi | broj poslova bez termina | manje |

Uz pet pokazatelja simulacija beleži i broj sati sa probijanjem limita i najveće prekoračenje u kW. Poređenje (`simulation/metrics.py`) za svaki pokazatelj daje razliku Greedy − naivni, procentualnu promenu i oznaku da li je promena povoljna. Za iskorišćenost solara razlika je u procentnim poenima (pp). Emisija CO₂ se računa samo za energiju iz mreže, jer sopstvena solarna elektrana nije deo faktora emisije.

## 5. Algoritmi raspoređivanja

Aplikacija ima dva algoritma: naivni, koji služi kao osnova za poređenje, i Greedy, koji bira najjeftiniji izvodljiv termin za svaki posao. Oba algoritma su u `simulation/schedulers.py` i vraćaju samo raspored (početak i status svakog posla), a bilans i pokazatelje za oba računa isti kod iz poglavlja 4 (`simulation/balance.py` i `simulation/metrics.py`).

### 5.1. Postavka problema

Ulaz su satni nizovi osnovne potrošnje $B$, solarne proizvodnje $PV$, cene $c$ i faktora emisije $e$ za $T$ sati perioda, limit snage iz mreže $G_{\max}$ i skup poslova. Svaki posao $j$ ima snagu $P_j$, trajanje $d_j$, dolazak $a_j$ i rok $r_j$. Raspored svakom poslu dodeljuje početak $s_j$ ili ga ostavlja neraspoređenim. Cilj je pokrenuti što više poslova, a za pokrenute najmanji ukupan trošak energije iz mreže:

```math
\min \sum_{t=0}^{T-1} G(t)\, c(t) \quad \text{uz} \quad a_j \le s_j \le r_j - d_j \quad \text{i} \quad G(t) \le G_{\max},
```

gde je $G(t)$ snaga iz mreže iz poglavlja 4. Posao se ne prekida, a limit se ne odnosi na sate u kojima ga probija već sama osnovna potrošnja.

Aplikacija koristi heuristiku, pohlepni (Greedy) algoritam, kako traži i projektni zadatak, a za poređenje i naivni raspored.

### 5.2. Naivni raspored

Svaki posao počinje u svom najranijem vremenu pokretanja: $s_j = \text{dolazak}_j$. Limit mreže se ne proverava, pa se njegovo probijanje vidi u vršnoj snazi i u broju sati sa prekoračenjem. Naivni raspored uvek pokreće sve poslove.

### 5.3. Greedy raspored

Pohlepni (Greedy) algoritam rešava problem korak po korak: u svakom koraku donosi odluku koja u tom trenutku izgleda najbolja i kasnije je ne menja. Ne garantuje najbolje ukupno rešenje, ali je brz i jednostavan, pa se koristi kada bi provera svih mogućih rešenja trajala predugo.

Greedy raspoređuje poslove jedan po jedan i svakom daje termin sa najmanjim dodatnim troškom, uz poslove koji su već raspoređeni.

1. **Redosled (EDF, Earliest Deadline First).** Poslovi se sortiraju po roku, rastuće. Kod istog roka prvo ide posao sa većom energijom (snaga × trajanje), pa posao sa manjim ID-om, da bi rezultat bio deterministički.
2. **Kandidati.** Za posao se razmatraju svi počeci $s$ od dolaska do poslednjeg početka sa kojim se posao završava u roku: $\text{dolazak} \le s \le \text{rok} - \text{trajanje}$.
3. **Izvodljivost.** Početak je izvodljiv ako ni u jednom satu posla snaga iz mreže, uz već raspoređene poslove i ovaj posao, ne prelazi maksimalnu snagu iz mreže.
4. **Dodatni trošak.** Za svaki izvodljiv početak računa se koliko raste trošak energije iz mreže. Deo posla koji pokriva solarni višak ne košta ništa.
5. **Izbor.** Bira se početak sa najmanjim dodatnim troškom, a kod jednakog troška raniji početak.
6. **Ažuriranje.** Snaga posla se dodaje opterećenju u njegovim satima, pre obrade sledećeg posla.
7. **Nezavršen posao.** Ako izvodljivog početka nema, posao ostaje neraspoređen i broji se u nezavršene poslove.

**Zašto ovakva pravila.**

- **EDF redosled.** Posao sa ranim rokom ima najmanje mogućih termina. Kad bi se obrađivao kasnije, poslovi sa dužim rokom mogli bi već da zauzmu njegove jedine termine. Kod istog roka prvo idu poslovi sa većom energijom, jer teže nalaze termin ispod limita, a manji lakše stanu u preostali prostor.
- **Dodatni trošak, a ne cena sata.** Isti sat ne košta isto svaki posao. Dok postoji solarni višak, posao ga troši besplatno, a kad ga potroše ranije raspoređeni poslovi, isti sat postaje skup. Zato se računa koliko raste trošak mreže uz trenutno opterećenje (formula ispod).
- **Raniji početak kod jednakog troška.** Pravilo daje uvek isti rezultat za iste ulaze, a posao se završava ranije.
- **Bez vraćanja odluka.** Izabrani termin se kasnije ne menja. Zato je algoritam brz i predvidiv, ali ne garantuje najbolji raspored (poglavlje 5.5).

Dodatni trošak početka $s$ za posao $j$, gde je $L$ opterećenje pre dodavanja posla:

```math
\Delta C_j(s) = \sum_{t=s}^{s+d_j-1} \Big[\max\big(0,\, L(t) + P_j - PV(t)\big) - \max\big(0,\, L(t) - PV(t)\big)\Big] \cdot c(t)
```

### 5.4. Primer: izbor termina za jedan posao

Primer pokazuje kako Greedy bira termin za posao AI-001 „Trening modela #1“ u scenariju sa visokim solarnim prinosom (13. 6. 2023.). Posao ima snagu 230 kW, trajanje 1 h, dolazak 3 i rok 12. Po EDF redosledu obrađuje se treći, posle poslova AI-005 (rok 7) i AI-020 (isti rok, ali veća energija). Zato opterećenje $L$ već sadrži i ta dva posla: 80 kW od 01:00 do 04:00 i 160 kW od 08:00 do 12:00. Tabela 5 prikazuje sve moguće početke.

*Tabela 5. Dodatni trošak mogućih početaka posla AI-001 (13. 6. 2023.)*

| Početak $s$ | $L(s)$ (kW) | $PV(s)$ (kW) | Cena (€/kWh) | $\Delta C$ (€) |
| --- | --- | --- | --- | --- |
| 03:00 | 510 | 0 | 0,089 | 20,44 |
| 04:00 | 440 | 0 | 0,090 | 20,67 |
| 05:00 | 450 | 0 | 0,092 | 21,11 |
| 06:00 | 460 | 48 | 0,099 | 22,85 |
| 07:00 | 470 | 204 | 0,115 | 26,36 |
| 08:00 | 640 | 498 | 0,121 | 27,80 |
| 09:00 | 650 | 791 | 0,105 | 9,37 |
| 10:00 | 660 | 996 | 0,085 | **0,00** |
| 11:00 | 670 | 1.115 | 0,076 | 0,00 |

Svi počeci su izvodljivi, jer nijedan ne podiže snagu iz mreže iznad 1.000 kW. Do 08:00 nema solarnog viška, pa posao celu energiju plaća po ceni sata. Najjeftiniji takav početak je 03:00 (20,44 €), a to je i početak koji bira naivni raspored. U 09:00 višak je 141 kW (791 − 650), pa se iz mreže uzima samo 89 kW. U 10:00 i 11:00 višak (336 i 445 kW) pokriva ceo posao i dodatni trošak je 0. Kod jednakog troška bira se raniji početak, pa Greedy pokreće posao u 10:00, i to bez troška, umesto za 20,44 € u 03:00.

### 5.5. Složenost i osobine

Za $n$ poslova, prozor od najviše $W$ mogućih početaka i trajanje od najviše $D$ sati, Greedy radi $O(n \log n + n \cdot W \cdot D)$ koraka. Za jedan dan je $W \le 24$ i $D \le 4$, pa Greedy rasporedi 50 poslova za oko 0,17 ms, a ceo `run_simulation`, sa učitavanjem podataka i oba algoritma, traje oko 19 ms (Python 3.13, prosek više pokretanja na računaru autora).

- Greedy po konstrukciji nikada ne pokreće posao koji bi probio limit mreže: posao koji ne može da stane ostaje neraspoređen. Limit može biti probijen samo u satima u kojima ga probija već sama osnovna potrošnja (poglavlje 7).
- Greedy optimizuje samo trošak energije. Emisija CO₂ i iskorišćenost solara se menjaju kao posledica izabranih termina.
- Greedy je heuristika i ne garantuje najbolji mogući raspored. Posao obrađen ranije može da zauzme termin koji bi kasnijem poslu omogućio da stane u rok. Primer je scenario sa smanjenim solarnim prinosom (poglavlje 6), u kome 4 posla ostaju nepokrenuta, iako postoji raspored koji ispod limita pokreće svih 25. U scenariju sa više poslova Greedy pokreće 39 od 50 poslova, a potpuna pretraga pokazuje da ispod limita može da stane najviše 43. Obe provere radi skripta `scripts/greedy_vs_exact.py`.

## 6. Simulacioni scenariji i rezultati

Greedy poštuje limit mreže od 1.000 kW u sva tri scenarija, a naivni raspored ga probija u svakom. Samo u danu sa visokim solarnim prinosom Greedy završava sve poslove, pa je tamo manji trošak stvarna ušteda za isti obavljeni posao.

Sva tri scenarija koriste isti limit mreže (1.000 kW) i istu instalisanu solarnu snagu (1.500 kW). Dani su izabrani prema dnevnoj solarnoj proizvodnji po 1 kWp u letu 2023. Sva tri su radni dani u dve uzastopne nedelje juna, pa su uslovi uporedivi:

- **visok solarni prinos:** 13. 6. 2023., 6,03 kWh/kWp (najveća vrednost u letu je 6,04), 25 poslova (9.310 kWh);
- **smanjen solarni prinos:** 15. 6. 2023., 1,43 kWh/kWp (najmanja vrednost u letu), 25 poslova (9.310 kWh);
- **više poslova i kratki rokovi:** 9. 6. 2023., 5,20 kWh/kWp (tipičan dan), 50 poslova (18.260 kWh).

### 6.1. Rezultati (naivni → Greedy)

Tabela 6 prikazuje pokazatelje oba rasporeda za sva tri scenarija.

*Tabela 6. Rezultati po scenarijima (naivni → Greedy)*

| Pokazatelj | Visok solarni prinos | Smanjen solarni prinos | Više poslova, kratki rokovi |
| --- | --- | --- | --- |
| Ukupan trošak energije | 1.289,00 → 1.100,80 € (−14,6 %) | 2.036,38 → 1.970,46 € (−3,2 %) | 2.008,64 → 1.407,95 € (−29,9 %) |
| Iskorišćenost solarne energije | 90,0 → 100,0 % (+10,0 pp) | 100,0 → 100,0 % (0 pp) | 98,7 → 100,0 % (+1,3 pp) |
| Emisija CO₂ | 5.562,0 → 5.029,7 kg (−9,6 %) | 6.283,1 → 5.983,3 kg (−4,8 %) | 8.685,4 → 6.339,7 kg (−27,0 %) |
| Vršna snaga iz mreže | 1.142 → 990 kW (−13,2 %) | 1.140 → 980 kW (−14,1 %) | 1.865 → 983 kW (−47,3 %) |
| Nezavršeni poslovi | 0 → 0 | 0 → 4 | 0 → 11 |
| Sati sa probijanjem limita (naivni) | 5 h, najviše +142 kW | 7 h, najviše +140 kW | 12 h, najviše +865 kW |

### 6.2. Tumačenje

**Visok solarni prinos.** Greedy pomera poslove ka podnevu: 20 od 25 poslova počinje između 08:00 i 15:00, a kod naivnog rasporeda 9. Solarna proizvodnja je najveća od 10:00 do 14:00 (996–1.196 kW), a cena je tada najniža (0,070–0,085 €/kWh). Greedy iskoristi svu solarnu energiju i uštedi 188,20 € za isti obavljeni posao.

**Smanjen solarni prinos.** Solarna proizvodnja je najviše 392 kW, pa oba rasporeda troše svu solarnu energiju. Mreža je od 11:00 do 24:00 skoro puna (892–980 kW), pa za 4 posla sa rokom 24, koje EDF obrađuje poslednje, više nema termina ispod limita. Mesta u mreži ima: potpuna pretraga (`scripts/greedy_vs_exact.py`) nalazi raspored koji ispod limita pokreće svih 25 poslova. Greedy ga ne nalazi jer svakom poslu odmah dodeli termin i tu odluku kasnije ne menja, pa raniji poslovi zauzmu sate koji su trebali ovim poslovima. Bez ta 4 posla Greedy je skuplji od naivnog rasporeda (1.970,46 € prema 1.935,39 €), ali naivni raspored i tada probija limit.

**Više poslova, kratki rokovi.** Slobodan prozor je 0–2 h, pa Greedy ima malo izbora. Vršna snaga pada sa 1.865 na 983 kW, ali 11 poslova (6.030 kWh) ostaje bez termina, a potpuna pretraga pokazuje da ispod limita može da stane najviše 43 od 50. Za isti obavljeni posao ušteda je oko 2,3 % (1.441,74 € prema 1.407,95 €).

## 7. Korisnički interfejs i promena parametara

Korisnički interfejs je veb aplikacija u NiceGUI-ju sa pet stranica: Dashboard, Podešavanja, Rezultati, Izveštaj i O aplikaciji. Korisnik menja parametre na Dashboard-u ili Podešavanjima, pokreće simulaciju i odmah vidi novi rezultat: KPI kartice sa promenom u odnosu na naivni raspored, grafikone (energetski bilans, cena, poređenje algoritama i Gantov dijagram), zaključak i PDF izveštaj. To je what-if analiza iz projektnog zadatka.

Korisnik menja period simulacije (jedan ili više uzastopnih dana iz 2023., a dnevni skup poslova se ponavlja svakog dana), maksimalnu snagu iz mreže (> 0 kW), instalisanu solarnu snagu (≥ 0 kW), scenario i listu AI poslova. Za posao važi da su trajanje, dolazak i rok celi sati i da je dolazak + trajanje ≤ rok ≤ broj sati perioda. Profil solarne proizvodnje i cena, koje projektni zadatak (§3) takođe traži, menjaju se izborom perioda, jer svaki dan iz 2023. ima svoj realni profil i svoje satne cene. Ručni unos satnih vrednosti nije predviđen, ali se one mogu zameniti u fajlu `data/processed/simulation_data.csv` (poglavlje 8).

Neispravna vrednost se označava porukom ispod polja i ne upisuje se u parametre: dok je neko polje za snagu neispravno, dugme „Pokreni simulaciju“ je onemogućeno, a dijalog ne čuva posao koji ne prolazi proveru. Ista pravila proverava i `run_simulation`, pa neispravan ulaz, na primer od drugog programa (poglavlje 8), daje grešku sa porukom na srpskom, a ne pogrešan rezultat. Ako simulacija u aplikaciji ne uspe, poruka se prikazuje bez prekida rada, a prethodni rezultati ostaju. Ako je maksimalna snaga iz mreže podešena niže od snage koju osnovna potrošnja, umanjena za solarnu proizvodnju, mora da uzme iz mreže, aplikacija prikazuje upozorenje sa brojem takvih sati. U tim satima Greedy ne može da pokrene nijedan AI posao.

## 8. Mogućnosti integracije sa drugim aplikacijama

Integracije opisane ovde **nisu implementirane** i aplikacija ih ne prikazuje. Tačke povezivanja već postoje: funkciju `run_simulation` drugi Python program može pozvati direktno, a program u drugom jeziku preko REST servisa, a poslove i satne podatke drugi sistem može da upiše u CSV fajlove (`data/jobs/`, `data/processed/simulation_data.csv`) bez izmene koda simulacije. Aplikacija bi tako od raspoređivača poslova u klasteru (Slurm, Kubernetes) dobijala poslove iz reda čekanja i vraćala im vreme početka, sistemu za upravljanje mikromrežom i baterijskom skladištu davala planirano opterećenje i snagu iz mreže po satu, a umesto istorijskih podataka koristila bi day-ahead cene i prognozu solarne proizvodnje za sledeći dan. U stvarnom radu bi se raspored računao jednom dnevno, posle objave day-ahead cena za sledeći dan, i ponovo kada stigne novi posao. Greedy je dovoljno brz za to: dan sa 50 poslova rasporedi za manje od jedne milisekunde (poglavlje 5.5).

## 9. Zaključak

**Rešenje.** Deo potrošnje AI data centra ne mora da se izvrši odmah: trening modela, batch obrada i evaluacija mogu da sačekaju, sve dok se završe u roku. Aplikacija za svaki takav posao Greedy algoritmom bira najjeftiniji termin koji poštuje rok i limit mreže i poredi ga sa naivnim rasporedom, na realnim satnim podacima za Srbiju.

**Rezultati.** Sam izbor termina, bez ulaganja u nove kapacitete, smanjuje trošak i emisiju CO₂, bolje koristi solarnu elektranu i rasterećuje priključak na mrežu, najviše u sunčanim danima. Greedy nikada ne probija limit mreže, za razliku od naivnog rasporeda. Kada je mreža skoro puna ili su rokovi kratki, deo poslova ostaje bez termina, iako bi drugačiji raspored pokrenuo više njih.

**Ograničenja i proširenja.** Korak je jedan sat, podaci su iz 2023., višak solarne energije se gubi, poslovi se ne prekidaju, a potrošnja i poslovi su simulirani. Prirodna proširenja su baterija, poslovi koji mogu da se prekinu, celobrojno linearno programiranje za optimalan raspored i izbor termina po emisiji CO₂.

## 10. Izvori

1. European Commission, Joint Research Centre. *PVGIS – Photovoltaic Geographical Information System*, verzija 5.3, baza zračenja PVGIS-SARAH3. https://re.jrc.ec.europa.eu/pvg_tools/en/ (API: https://re.jrc.ec.europa.eu/api/v5_3/seriescalc). Preuzeto 30. 11. 2026. © PVGIS © European Communities.
2. Ember. *European wholesale electricity price data* (satne day-ahead cene, podaci ENTSO-E), licenca CC-BY-4.0. https://ember-energy.org/data/european-wholesale-electricity-price-data/. Preuzeto 30. 11. 2026.
3. Fraunhofer ISE. *Energy-Charts*. https://www.energy-charts.info/. Korišćeno za proveru cena za 13. 6. 2023. Pristupljeno 30. 11. 2026.
4. ENTSO-E. *Transparency Platform – Actual Generation per Production Type* [16.1.B&C], Srbija, 2023. https://transparency.entsoe.eu/. Preuzeto 30. 11. 2026. Uslovi korišćenja: https://eepublicdownloads.entsoe.eu/clean-documents/mc-documents/transparency-platform/ENTSOE_Transparency_Terms_Conditions.pdf.
5. Schlömer S. i dr. (2014). *Annex III: Technology-specific cost and performance parameters*, tabela A.III.2. U: *Climate Change 2014: Mitigation of Climate Change*. Doprinos Radne grupe III Petom izveštaju o proceni IPCC-a (AR5). Cambridge University Press. https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf.

