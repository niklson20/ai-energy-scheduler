# Energetski svesno raspoređivanje AI poslova u mikromreži data centra


## 1. Uvod

Data centri specijalizovani za veštačku inteligenciju troše mnogo električne energije. Deo tog opterećenja čine računarski zahtevni, ali vremenski fleksibilni (odloživi) poslovi, kao što su treniranje modela, batch obrada podataka i evaluacija. Ako se ovi poslovi pokreću bez obzira na stanje u elektroenergetskom sistemu, u satima visoke cene ili niske proizvodnje iz obnovljivih izvora, rastu trošak, emisija CO₂ i opterećenje priključka na mrežu.

Cilj projekta je simulaciona aplikacija za raspoređivanje odloživih AI poslova u data centru koji ima sopstvenu solarnu elektranu. Aplikacija:

- za svaki posao bira najjeftiniji izvodljiv termin početka u okviru njegovog roka, na osnovu satnih podataka o solarnoj proizvodnji i ceni električne energije;
- poštuje zadatu maksimalnu snagu preuzimanja iz mreže;
- poredi dobijeni raspored sa naivnim, u kome svaki posao počinje odmah po dolasku.

Rasporedi se porede po pet pokazatelja: ukupan trošak električne energije, iskorišćenost solarne energije, ukupna emisija CO₂, vršna snaga preuzeta iz mreže i broj nezavršenih poslova. Aplikacija koristi realne istorijske satne podatke za Srbiju iz 2023. godine i simulirano opterećenje data centra, a korisnik kroz grafički interfejs menja parametre i ponovo pokreće simulaciju.

## 2. Opis sistema i ulazni podaci

Mikromreža ima tri dela: solarnu elektranu, priključak na elektroenergetsku mrežu sa ograničenom snagom i data centar. Data centar ima osnovno neodloživo opterećenje i listu odloživih AI poslova. Vremenski korak simulacije je 1 sat, pa je energija u kWh tokom jednog sata brojčano jednaka snazi u kW.

### 2.1. Komponente

- **Solarna elektrana** (Novi Sad): proizvodnja po satu je `PV(t) = pv_kw_per_kwp(t) × instalisana snaga`. Instalisana snaga je parametar (podrazumevano 1.500 kW). Izražava se u kWp (vršna snaga panela), a 1 kWp odgovara 1 kW instalisane snage.
- **Priključak na mrežu**: daje energiju koja nedostaje, po satnoj ceni i sa satnim faktorom emisije CO₂. Maksimalna snaga iz mreže je parametar (podrazumevano 1.000 kW).
- **Data centar**: osnovna potrošnja (upiti korisnika, hlađenje, mrežna oprema) ne može da se pomeri. Odloživi su samo AI poslovi: trening modela, batch obrada i evaluacija.
- **Modul za raspoređivanje** bira početak svakog posla, a **modul za bilans i analizu** računa energetski bilans po satu i pokazatelje.

Višak solarne energije se gubi, jer model nema bateriju ni predaju u mrežu.

**Podrazumevane vrednosti.** Osnovna potrošnja od 400–580 kW, zajedno sa AI poslovima, odgovara manjem data centru, za koji je priključak na mrežu reda 1.000 kW uobičajen. Limit od 1.000 kW je postavljen malo ispod vršne potrošnje naivnog rasporeda, da bi ograničenje mreže uticalo na raspored. Solarna elektrana od 1.500 kW proizvodi u Novom Sadu oko 1.290 kWh po instalisanom kW godišnje, što pokriva oko četvrtine godišnje potrošnje modela, a u sunčanom junskom danu i više od trećine. To je više nego što data centri obično dobijaju od panela na sopstvenom objektu, a elektrana ove snage zahteva nekoliko hektara zemljišta. Vrednost odgovara mikromreži u kojoj je elektrana na zemljištu pored data centra. Izabrana je i zato da solarna proizvodnja bude dovoljno velika da izbor termina poslova ima vidljiv efekat. Obe vrednosti korisnik može da promeni.

### 2.2. Ulazni podaci

| Podatak | Jedinica | Izvor | Vrsta |
| --- | --- | --- | --- |
| Solarna proizvodnja po 1 kWp, Novi Sad, 2023 | kW | PVGIS (EU JRC), baza SARAH3 [1] | realni podaci |
| Cena električne energije za Srbiju, day-ahead | €/kWh | Ember (podaci ENTSO-E), CC-BY-4.0 [2] | realni podaci |
| Faktor emisije CO₂ | g/kWh | izračunat iz ENTSO-E proizvodnje po vrsti elektrane [4] i faktora IPCC AR5 [5] | realni podaci + faktori |
| Osnovna potrošnja data centra | kW | sopstveni model, 400–580 kW, 11.760 kWh dnevno | simulirano |
| AI poslovi | kW, h | sopstveni model, fiksni seed | simulirano |
| Maksimalna snaga iz mreže, instalisana solarna snaga | kW | korisnik | parametar |

Za ulazne podatke izabrani su javni izvori evropskih institucija i organizacija: Evropske komisije (PVGIS), udruženja evropskih operatora prenosnih sistema (ENTSO-E) i Međuvladinog panela za klimatske promene (IPCC). Gde god je bilo moguće, korišćeni su realni satni podaci za Srbiju. Simulirani su samo potrošnja data centra i AI poslovi, za koje javnih podataka nema.

**Period.** Realni podaci pokrivaju period od 2. 1. do 31. 12. 2023, ukupno 364 dana, odnosno 8.736 sati. Svi izvori moraju da pokrivaju iste sate, a PVGIS nema satne podatke posle 2023. PVGIS počinje 1. 1. 2023. u 00:00 UTC, što je 01:00 po lokalnom vremenu, pa prvi dan nije potpun i izostavljen je. Svi izvori daju vreme u UTC i svedeni su na lokalno vreme `Europe/Belgrade`, sa tačnim brojem sati u danima promene vremena. Dan prelaska na letnje računanje vremena, kada se sat pomera jedan sat unapred, ima 23 sata (26. 3. 2023), a dan prelaska na zimsko, kada se sat vraća jedan sat unazad, ima 25 sati (29. 10. 2023).

**Solarna proizvodnja.** PVGIS [1] je alat Zajedničkog istraživačkog centra Evropske komisije (JRC). Satnu proizvodnju PV sistema računa iz satelitskih merenja sunčevog zračenja (baza SARAH3) i meteoroloških podataka ERA5. Besplatan je, ne traži registraciju i nema ograničenja korišćenja rezultata. Profil je izračunat za Novi Sad (45,25° N, 19,84° E). Sistem ima 1 kWp, module od kristalnog silicijuma, gubitke od 14 % (podrazumevana vrednost PVGIS-a) i optimalan nagib 39° i azimut −3°, koje je izračunao PVGIS. Aplikacija ovaj profil množi instalisanom snagom.

**Cena električne energije.** Korišćene su day-ahead cene za Srbiju koje objavljuje ENTSO-E, preuzete od organizacije Ember [2]. Ember ih objavljuje kao besplatnu arhivu pod licencom CC-BY-4.0. Podaci za 2023. imaju svih 8.760 sati, bez rupa, duplikata i negativnih cena. Cene za 13. 6. 2023. su proverene i iste su kao na platformi Energy-Charts instituta Fraunhofer ISE [3].

**Faktor emisije CO₂.** Satni faktor emisije izračunat je iz dva izvora:

- stvarne proizvodnje po vrsti elektrane za Srbiju u 2023, sa ENTSO-E Transparency Platform [4] (serija „Actual Generation per Production Type“);
- emisionih faktora po vrsti elektrane iz izveštaja IPCC AR5 [5], Annex III, tabela A.III.2. To su medijane emisije za ceo životni ciklus elektrane: sagorevanje goriva, vađenje i transport goriva i izgradnju. Zato i obnovljivi izvori imaju malu vrednost veću od nule.

Faktor emisije za svaki sat je prosek emisionih faktora vrsta elektrana, ponderisan njihovom proizvodnjom. Lignit ima 820 g/kWh (IPCC nema poseban red za lignit, pa se koristi vrednost za ugalj), gas 490, biomasa 230, hidroelektrane 24, a vetar 11 g/kWh. Kategorija „ostalo“ (0,65 % proizvodnje) nema emisioni faktor i izostavljena je. U 2023. godini lignit daje 59,2 % proizvodnje u Srbiji, pa je prosečan faktor 514 g/kWh, u opsegu od 233 do 763 g/kWh. Faktor opisuje proizvodnju u Srbiji, bez uvoza i izvoza električne energije.

**Osnovna potrošnja data centra.** Javni podaci o potrošnji konkretnog AI data centra po satu nisu dostupni, pa je napravljen sopstveni model. Profil prati oblik primera iz materijala za projekat, na nivou koji odgovara veličini sistema: 400, 460, 520, 580 i 430 kW u 00, 06, 12, 18 i 23 h. Od 00 do 18 h potrošnja raste za 10 kW po satu, od 400 do 580 kW, a od 19 do 23 h pada za 30 kW po satu, do 430 kW. Isti profil važi za svaki dan.

**AI poslovi.** Iz istog razloga i AI poslovi su simulirani. Generiše ih skripta sa fiksnim seed-om, pa svako pokretanje daje iste poslove (poglavlje 2.3).

### 2.3. AI poslovi

Svaki posao ima snagu (kW), trajanje (h), najranije vreme početka (dolazak) i rok do kog mora da se završi. Posao se izvršava u jednom neprekidnom bloku i važi `dolazak ≤ početak` i `početak + trajanje ≤ rok`.

| Skup poslova | Broj poslova | Slobodan prozor (rok − dolazak − trajanje) | Ukupna energija |
| --- | --- | --- | --- |
| `osnovni.csv` | 25 | 4–12 h | 9.310 kWh |
| `povecan_kratki_rokovi.csv` | 50 | 0–2 h | 18.260 kWh |

Snaga posla je 50–250 kW, a trajanje 1–4 h. Korisnik može da doda, izmeni ili obriše posao na stranici Podešavanja.

## 3. Arhitektura aplikacije

Aplikacija ima tri sloja: podatke (`data/`), simulaciju (`simulation/`) i korisnički interfejs (`app/`). Ključno pravilo je da interfejs poziva samo `run_simulation` i prikazuje rezultat, a proračun se nikada ne ponavlja u UI-ju. Zato se simulacija može testirati i pokretati bez interfejsa.

![Arhitektura aplikacije: tri sloja i tok jedne simulacije](arhitektura.png)

Pune strelice su pozivi, od pozivaoca ka pozvanom delu. Moduli u isprekidanim okvirima su pomoćni i koriste ih i simulacija i interfejs.

### 3.1. Tok jedne simulacije

1. Korisnik menja parametre na stranici, a `state.py` ih odmah upisuje u `SimulationParams`.
2. Dugme „Pokreni simulaciju“ poziva `state.run()`. On kopira parametre i poziva `run_simulation` u pozadinskoj niti, da interfejs ne bi stao.
3. `run_simulation` učitava satne podatke za period, proverava parametre i poslove i pokreće oba algoritma nad istim podacima.
4. Za svaki raspored računa bilans i pokazatelje i vraća `SimulationResult`: parametre, ulazne podatke, oba rasporeda i upozorenja.
5. `state.py` čuva rezultat, a stranice iz njega prikazuju KPI kartice, grafikone, zaključak i PDF.

### 3.2. Model podataka i tehnologije

Strukture podataka su Python dataclass klase u `simulation/models.py`: `Job`, `SimulationParams`, `HourlyInputs`, `ScheduledJob`, `HourlyBalance`, `Metrics`, `ScheduleResult` i `SimulationResult`. Satni nizovi su liste iste dužine, a indeks je redni broj sata od početka perioda.

| Deo | Tehnologija |
| --- | --- |
| Jezik | Python 3.13 |
| Korisnički interfejs | NiceGUI, sa Tailwind klasama i jednim CSS fajlom teme |
| Grafikoni | ECharts (kroz NiceGUI) |
| PDF izveštaj | fpdf2, font DejaVu Sans |
| Preuzimanje i priprema podataka | requests, pandas |
| Testovi | pytest |

## 4. Model i energetski bilans po satu

Za svaki sat t simulacija računa opterećenje, iskorišćenu solarnu energiju, snagu iz mreže, trošak i emisiju. Solarna energija se troši prva, a ostatak se uzima iz mreže. Isti proračun (`simulation/balance.py`) koriste oba algoritma, pa su rezultati uporedivi.

Opterećenje je zbir osnovne potrošnje i snage poslova koji rade u satu t. Posao sa početkom s i trajanjem d radi u satima s, s + 1, …, s + d − 1, a neraspoređen posao ne troši energiju.

```math
L(t) = B(t) + \sum_{j:\; s_j \le t < s_j + d_j} P_j
```

```math
S(t) = \min\big(PV(t),\, L(t)\big) \qquad G(t) = \max\big(0,\, L(t) - PV(t)\big)
```

```math
C(t) = G(t) \cdot c(t) \qquad E(t) = G(t) \cdot e(t)
```

Oznake: B je osnovna potrošnja, P_j snaga posla j, PV solarna proizvodnja, S iskorišćena solarna energija, G snaga iz mreže, c cena u €/kWh, a e faktor emisije u g/kWh. Višak solarne energije, PV(t) − S(t), se gubi i ne smanjuje trošak. Sat je označen kao probijanje limita kada je G(t) veće od maksimalne snage iz mreže.

### 4.1. Pokazatelji

| Pokazatelj | Proračun | Bolje je |
| --- | --- | --- |
| Ukupan trošak energije (€) | Σ C(t) | manje |
| Iskorišćenost solarne energije (%) | Σ S(t) / Σ PV(t) × 100; nije definisana kada je Σ PV = 0 | više |
| Emisija CO₂ (kg) | Σ E(t) / 1000 | manje |
| Vršna snaga iz mreže (kW) | max G(t) | manje |
| Nezavršeni poslovi | broj poslova bez termina | manje |

Uz pet pokazatelja simulacija beleži i broj sati sa probijanjem limita i najveće prekoračenje u kW. Poređenje (`simulation/metrics.py`) za svaki pokazatelj daje razliku Greedy − naivni, procentualnu promenu i oznaku da li je promena povoljna. Za iskorišćenost solara razlika je u procentnim poenima (pp). Emisija CO₂ se računa samo za energiju iz mreže, jer sopstvena solarna elektrana nije deo faktora emisije.

## 5. Algoritmi raspoređivanja

Aplikacija ima dva algoritma: naivni, koji služi kao osnova za poređenje, i Greedy, koji bira najjeftiniji izvodljiv termin za svaki posao. Oba vraćaju samo raspored (početak i status svakog posla), a bilans i pokazatelje za oba računa isti kod iz poglavlja 4 (`simulation/schedulers.py`).

### 5.1. Naivni raspored

Svaki posao počinje u svom najranijem vremenu pokretanja: s_j = dolazak_j. Limit mreže se ne proverava, pa se njegovo probijanje vidi u vršnoj snazi i u broju sati sa prekoračenjem. Naivni raspored uvek pokreće sve poslove.

### 5.2. Greedy raspored

Greedy raspoređuje poslove jedan po jedan i svakom daje termin sa najmanjim dodatnim troškom, uz poslove koji su već raspoređeni.

1. **Redosled (EDF, Earliest Deadline First).** Poslovi se sortiraju po roku, rastuće. Kod istog roka prvo ide posao sa većom energijom (snaga × trajanje), pa posao sa manjim ID-om, da bi rezultat bio deterministički.
2. **Kandidati.** Za posao se razmatraju svi počeci s od dolaska do poslednjeg početka sa kojim se posao završava u roku: dolazak ≤ s ≤ rok − trajanje.
3. **Izvodljivost.** Početak je izvodljiv ako ni u jednom satu posla snaga iz mreže, uz već raspoređene poslove i ovaj posao, ne prelazi maksimalnu snagu iz mreže.
4. **Dodatni trošak.** Za svaki izvodljiv početak računa se koliko raste trošak energije iz mreže. Deo posla koji pokriva solarni višak ne košta ništa.
5. **Izbor.** Bira se početak sa najmanjim dodatnim troškom, a kod jednakog troška raniji početak.
6. **Ažuriranje.** Snaga posla se dodaje opterećenju u njegovim satima, pre obrade sledećeg posla.
7. **Nezavršen posao.** Ako izvodljivog početka nema, posao ostaje neraspoređen i broji se u nezavršene poslove.

Dodatni trošak početka s za posao j, gde je L opterećenje pre dodavanja posla:

```math
\Delta C_j(s) = \sum_{t=s}^{s+d_j-1} \Big[\max\big(0,\, L(t) + P_j - PV(t)\big) - \max\big(0,\, L(t) - PV(t)\big)\Big] \cdot c(t)
```

Pseudokod:

```text
L ← osnovna potrošnja po satu
za svaki posao j po redosledu (rok ↑, energija ↓, id ↑):
    najbolji ← nema
    za s od dolazak_j do rok_j − trajanje_j:
        ako za neki sat t u [s, s + trajanje_j): max(0, L(t) + P_j − PV(t)) > limit:
            preskoči s
        ΔC ← dodatni trošak početka s
        ako je najbolji „nema“ ili ΔC < trošak najboljeg:
            najbolji ← s
    ako najbolji postoji:
        početak_j ← najbolji;  L(t) ← L(t) + P_j za sate posla
    inače:
        posao j je neraspoređen
```

### 5.3. Složenost i osobine

Za n poslova, prozor od najviše W mogućih početaka i trajanje od najviše D sati, Greedy radi O(n log n + n · W · D) koraka. Za jedan dan je W ≤ 24 i D ≤ 4, pa se 50 poslova rasporedi trenutno.

- Greedy po konstrukciji nikada ne probija limit mreže: posao koji ne može da stane ostaje neraspoređen.
- Greedy optimizuje samo trošak energije. Emisija CO₂ i iskorišćenost solara se menjaju kao posledica izabranih termina.
- Greedy je heuristika i ne garantuje najbolji mogući raspored. Posao obrađen ranije može da zauzme termin koji bi kasnijem poslu omogućio da stane u rok. Primer je scenario sa smanjenim solarnim prinosom (poglavlje 6), u kome 4 posla ostaju nepokrenuta.

## 6. Simulacioni scenariji i rezultati

Greedy poštuje limit mreže od 1.000 kW u sva tri scenarija, a naivni raspored ga probija u svakom. Samo u danu sa visokim solarnim prinosom Greedy završava sve poslove, pa je tamo manji trošak stvarna ušteda za isti obavljeni posao.

Sva tri scenarija koriste isti limit mreže (1.000 kW) i istu instalisanu solarnu snagu (1.500 kW). Datumi su radni dani u junu 2023, pa su uslovi uporedivi.

| Scenario | Datum | Poslovi | Dnevna PV energija po 1 kWp | Cena |
| --- | --- | --- | --- | --- |
| Dan sa visokim solarnim prinosom | 13. 6. 2023. | 25 (9.310 kWh) | 6,03 kWh | 0,070–0,132 €/kWh |
| Dan sa smanjenim solarnim prinosom | 15. 6. 2023. | 25 (9.310 kWh) | 1,43 kWh | 0,091–0,156 €/kWh |
| Povećan broj poslova i kratki rokovi | 9. 6. 2023. | 50 (18.260 kWh) | 5,20 kWh | 0,060–0,108 €/kWh |

### 6.1. Rezultati (naivni → Greedy)

| Pokazatelj | Visok solarni prinos | Smanjen solarni prinos | Više poslova, kratki rokovi |
| --- | --- | --- | --- |
| Ukupan trošak energije | 1.289,00 → 1.100,80 € (−14,6 %) | 2.036,38 → 1.970,46 € (−3,2 %) | 2.008,64 → 1.407,95 € (−29,9 %) |
| Iskorišćenost solarne energije | 90,0 → 100,0 % (+10,0 pp) | 100,0 → 100,0 % (0 pp) | 98,7 → 100,0 % (+1,3 pp) |
| Emisija CO₂ | 5.562,0 → 5.029,7 kg (−9,6 %) | 6.283,1 → 5.983,3 kg (−4,8 %) | 8.685,4 → 6.339,7 kg (−27,0 %) |
| Vršna snaga iz mreže | 1.142 → 990 kW (−13,2 %) | 1.140 → 980 kW (−14,1 %) | 1.865 → 983 kW (−47,3 %) |
| Nezavršeni poslovi | 0 → 0 | 0 → 4 | 0 → 11 |
| Sati sa probijanjem limita (naivni) | 5 h, najviše +142 kW | 7 h, najviše +140 kW | 12 h, najviše +865 kW |

### 6.2. Tumačenje

**Visok solarni prinos.** Greedy pomera poslove ka podnevu: 20 od 25 poslova počinje između 08:00 i 15:00, a kod naivnog rasporeda 9. Tada je solarna proizvodnja najveća (996–1.196 kW), a cena najniža (0,070–0,085 €/kWh). Greedy iskoristi svu solarnu energiju i uštedi 188,20 € za isti obavljeni posao.

**Smanjen solarni prinos.** Solarna proizvodnja je najviše 392 kW, a osnovna potrošnja 400–580 kW, pa oba rasporeda troše svu solarnu energiju. Greedy pomera poslove u jeftinije sate, ali je mreža od 11:00 do 24:00 skoro puna (892–980 kW). Zato 4 posla sa rokom 24, koje EDF obrađuje poslednje, ostaju bez termina (980 kWh). Bez ta 4 posla naivni raspored košta 1.935,39 €, a Greedy 1.970,46 €. Za isti obavljeni posao Greedy je ovde skuplji, što pokazuje da je heuristika.

**Više poslova, kratki rokovi.** Slobodan prozor je 0–2 h, pa Greedy ima malo izbora. Naivni raspored uzima do 1.865 kW iz mreže, a Greedy ostaje na 983 kW, blizu limita. 11 poslova (6.030 kWh) ne staje ispod limita. Bez njih naivni raspored košta 1.441,74 €, a Greedy 1.407,95 €, pa je stvarna ušteda za isti posao oko 2,3 %.

Aplikacija u Zaključku ne koristi reč „ušteda“ kada ima nezavršenih poslova. Umesto toga navodi broj nepokrenutih poslova i njihovu energiju i kaže da razlika nije ušteda za isti obavljeni posao.

## 7. Korisnički interfejs i promena parametara

Korisnički interfejs je veb aplikacija u NiceGUI-ju sa pet stranica. Korisnik menja parametre na Dashboard-u ili Podešavanjima, pokreće simulaciju i odmah vidi novi rezultat, što je what-if analiza iz projektnog zadatka.

| Stranica | Sadržaj |
| --- | --- |
| Dashboard | parametri (period, limit mreže, instalisana solarna snaga, scenario), dugme „Pokreni simulaciju“, pet KPI kartica sa promenom u odnosu na naivni raspored, grafikoni i Zaključak |
| Podešavanja | isti parametri i lista AI poslova: dodavanje, izmena i brisanje posla, sa proverom svakog polja |
| Rezultati | KPI kartice, četiri grafikona i tabela „Raspored poslova“ sa terminom svakog posla u oba rasporeda |
| Izveštaj | sažetak, poređenje algoritama, detaljna analiza po pokazatelju, zaključak i izvoz u PDF |
| O aplikaciji | cilj projekta, opis pristupa i korišćene tehnologije |

### 7.1. Grafikoni

- **Energetski bilans:** solarna proizvodnja, ukupno opterećenje data centra i snaga iz mreže po satu, za Greedy raspored.
- **Cena električne energije** po satu.
- **Poređenje algoritama:** trošak, emisija CO₂, iskorišćenost solara i vršna snaga za naivni i Greedy raspored.
- **Gantov dijagram:** termin svakog posla u Greedy rasporedu, sa bojom po tipu posla; neraspoređeni poslovi su na kraju.

### 7.2. Parametri koje korisnik menja

| Parametar | Pravilo | Uticaj |
| --- | --- | --- |
| Period simulacije | jedan ili više dana u 2023. godini | menja profil solarne proizvodnje, cene i emisije; dnevni skup poslova se ponavlja svakog dana |
| Maksimalna snaga iz mreže | broj > 0 kW | limit koji Greedy ne sme da probije |
| Instalisana solarna snaga | broj ≥ 0 kW | skalira solarnu proizvodnju |
| Scenario | jedan od tri | postavlja period i skup poslova |
| AI poslovi | naziv, tip, snaga > 0, trajanje ≥ 1 h, dolazak + trajanje ≤ rok | ulaz za oba algoritma |

Neispravan parametar se označava ispod polja, a simulacija tada javlja grešku na srpskom, bez prekida aplikacije. Ako je maksimalna snaga iz mreže podešena niže od snage koju osnovna potrošnja, umanjena za solarnu proizvodnju, mora da uzme iz mreže, aplikacija prikazuje upozorenje sa brojem takvih sati. U tim satima Greedy ne može da pokrene nijedan AI posao.

Simulacija može da se pokrene i bez interfejsa, iz komandne linije: `python -m simulation.runner --scenario visok_solar`. Ispis sadrži tabelu pokazatelja, raspored poslova i zaključak.

## 8. Mogućnosti integracije sa drugim aplikacijama

Aplikacija se može povezati sa drugim sistemima preko funkcije `run_simulation` i CSV formata ulaznih podataka. Integracije opisane ovde **nisu implementirane** i aplikacija ih ne prikazuje. Ovo poglavlje objašnjava gde bi se sistem povezao i šta bi razmenjivao.

### 8.1. Tačke povezivanja koje već postoje

- **Python funkcija.** `simulation.runner.run_simulation(SimulationParams) → SimulationResult` ne zavisi od korisničkog interfejsa i ne menja globalno stanje. Drugi Python program može da je pozove direktno. Program pisan u drugom jeziku mogao bi da joj pristupi preko REST servisa, koji bi primao zahteve preko HTTP-a i pozivao ovu funkciju.
- **Ulazni fajlovi.** Poslovi su CSV sa kolonama `id, naziv, tip, snaga_kw, trajanje_h, dolazak_h, rok_h`. Satni podaci su CSV sa kolonama `timestamp, pv_kw_per_kwp, price_eur_per_kwh, co2_g_per_kwh`. Drugi sistem može da ih pravi bez izmene koda simulacije, ako ih upiše na istu putanju (`data/jobs/`, `data/processed/simulation_data.csv`).
- **Izlaz.** Rezultat sadrži početak i status svakog posla, satni bilans (opterećenje, solar, mreža, trošak, CO₂) i pokazatelje za oba rasporeda. Postoje i PDF izveštaj i tekstualni ispis iz komandne linije.
- **Izvori podataka.** Skripte u `scripts/` već preuzimaju podatke preko PVGIS i ENTSO-E API-ja i od Embera.

### 8.2. Moguće integracije

| Sistem | Šta daje aplikaciji | Šta dobija od aplikacije |
| --- | --- | --- |
| Raspoređivač poslova u klasteru (Slurm, Kubernetes) | poslove iz reda čekanja: snaga, trajanje, dolazak, rok | vreme početka svakog posla; u Slurm-u, na primer, opcija `--begin` naredbe `sbatch`, a u Kubernetes-u odloženo pokretanje Job objekta |
| Sistem za upravljanje mikromrežom (GMS) | trenutni limit priključka, stanje solarne elektrane | planirano opterećenje i snagu iz mreže po satu, za plan potrošnje |
| Baterijsko skladište (BESS) | kapacitet i stanje napunjenosti | sate sa viškom solara i sate sa vršnom snagom, za plan punjenja i pražnjenja |
| Prognoze cene i solarne proizvodnje | day-ahead cene i prognozu proizvodnje za sledeći dan | — (zamenjuju istorijske podatke iz 2023) |

U stvarnom radu bi se raspored računao jednom dnevno, posle objave day-ahead cena za sledeći dan, i ponovo kada stigne novi posao. Greedy je dovoljno brz za to: dan sa 50 poslova računa trenutno.

## 9. Zaključak

**Rešenje.** Projekat rešava pitanje kako AI data centar sa sopstvenom solarnom elektranom i ograničenim priključkom na mrežu može da troši energiju pametnije, bez smanjenja obima posla. Ključna ideja je da deo potrošnje ne mora da se izvrši odmah: trening modela, batch obrada i evaluacija mogu da sačekaju nekoliko sati, sve dok se završe u roku. Aplikacija zato za svaki takav posao bira termin u kome ima više solarne energije i kada je struja jeftinija, a pri tome poštuje rok svakog posla i maksimalnu snagu iz mreže. Za to koristi Greedy algoritam, koji obrađuje poslove redom, od onog sa najranijim rokom, i svakom daje najjeftiniji termin koji ne probija limit. Taj raspored se poredi sa naivnim, u kome svaki posao počinje odmah po dolasku, na realnim satnim podacima za Srbiju o solarnoj proizvodnji, ceni električne energije i emisiji CO₂.

**Šta rezultati pokazuju.** Simulacije pokazuju da sam izbor termina, bez ulaganja u nove kapacitete, može da smanji trošak energije i emisiju CO₂, bolje iskoristi postojeću solarnu elektranu i rastereti priključak na mrežu. Efekat je najveći u danima sa mnogo sunca, kada se poslovi mogu pomeriti ka podnevu. Greedy po konstrukciji nikada ne probija limit mreže, dok naivni raspored to čini kada se više poslova poklopi u istim satima. Rezultati pokazuju i granice pohlepnog pristupa: kada je mreža skoro puna ili su rokovi kratki, deo poslova ostaje bez termina, a za isti obavljeni posao Greedy ponekad nije jeftiniji od naivnog rasporeda. Aplikacija to tada jasno navodi i takvu razliku ne prikazuje kao uštedu.

**Primena.** Korisnik menja period, limit mreže, instalisanu solarnu snagu i listu poslova i odmah vidi novi raspored i pokazatelje. Aplikacija tako nije samo jedan proračun, nego alat za what-if analizu. Može da pokaže, na primer, kako veća solarna elektrana ili strožiji limit priključka utiču na trošak i na broj poslova koji mogu da se završe.

**Ograničenja.** Model je namerno pojednostavljen. Vremenski korak je jedan sat, a realni podaci postoje samo za 2023. godinu. Višak solarne energije se gubi, jer sistem nema bateriju ni predaju energije u mrežu. Posao se izvršava u jednom neprekidnom bloku i ne može da se prekine. Faktor emisije opisuje proizvodnju električne energije u Srbiji, bez uvoza i izvoza. Osnovna potrošnja data centra i AI poslovi su simulirani, a ne izmereni, a za period od više dana isti dnevni skup poslova ponavlja se svakog dana. Na kraju, Greedy je heuristika i ne garantuje najbolji mogući raspored (poglavlje 5.3).

**Moguća proširenja.** Baterijsko skladište bi čuvalo višak solarne energije za kasnije sate i dodatno smanjilo vršnu snagu iz mreže. Poslovi koji mogu da se prekinu i nastave kasnije bolje bi popunili sate sa viškom solara. Celobrojno linearno programiranje moglo bi da nađe optimalan raspored i pokaže koliko Greedy zaostaje za njim. Termin bi mogao da se bira i po emisiji CO₂ ili po kombinaciji troška i emisije, a ne samo po trošku. Uz prognoze cena i solarne proizvodnje i povezivanje sa raspoređivačem poslova u klasteru (poglavlje 8), aplikacija bi od simulacije postala alat za svakodnevno planiranje rada data centra.

## 10. Izvori

1. European Commission, Joint Research Centre. *PVGIS – Photovoltaic Geographical Information System*, verzija 5.3, baza zračenja PVGIS-SARAH3. https://re.jrc.ec.europa.eu/pvg_tools/en/ (API: https://re.jrc.ec.europa.eu/api/v5_3/seriescalc). Preuzeto 30. 11. 2026. © PVGIS © European Communities.
2. Ember. *European wholesale electricity price data* (satne day-ahead cene, podaci ENTSO-E), licenca CC-BY-4.0. https://ember-energy.org/data/european-wholesale-electricity-price-data/. Preuzeto 30. 11. 2026.
3. Fraunhofer ISE. *Energy-Charts*. https://www.energy-charts.info/. Korišćeno za proveru cena.
4. ENTSO-E. *Transparency Platform – Actual Generation per Production Type* [16.1.B&C], Srbija, 2023. https://transparency.entsoe.eu/. Preuzeto 30. 11. 2026. Uslovi korišćenja: https://eepublicdownloads.entsoe.eu/clean-documents/mc-documents/transparency-platform/ENTSOE_Transparency_Terms_Conditions.pdf.
5. Schlömer S. i dr. (2014). *Annex III: Technology-specific cost and performance parameters*, tabela A.III.2. U: *Climate Change 2014: Mitigation of Climate Change*. Doprinos Radne grupe III Petom izveštaju o proceni IPCC-a (AR5). Cambridge University Press. https://www.ipcc.ch/site/assets/uploads/2018/02/ipcc_wg3_ar5_annex-iii.pdf.
