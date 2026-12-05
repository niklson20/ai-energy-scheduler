# Gde pronaći podatke za projekat

## Energetski svesno raspoređivanje AI poslova u mikromreži data centra

Za ovaj projekat nije potrebno pronaći sve podatke u jednom izvoru.
Preporučuje se kombinacija stvarnih istorijskih podataka za solarnu
proizvodnju i cenu električne energije sa sopstveno generisanim podacima
za AI poslove i potrošnju data centra. Takav pristup je prikladan za
simulacionu aplikaciju.

## 1. Solarni podaci (PV)

### PVGIS – Evropska komisija

https://re.jrc.ec.europa.eu/pvg_tools/en/

PVGIS omogućava izbor lokacije, instalisane snage, nagiba i orijentacije
panela, kao i vremenskog perioda. Može se koristiti za dobijanje satnih
podataka o proizvodnji električne energije. Za projekat se može izabrati
Novi Sad i preuzeti satni profil za nekoliko dana ili celu godinu.

## 2. Cena električne energije

### SEEPEX – Srpska berza električne energije

https://seepex-spot.rs/

Relevantan izvor za istorijske cene električne energije u Srbiji.
Potražiti day-ahead tržišne cene i satne cene za izabrane dane. Pristup
dužoj istoriji podataka može biti komercijalan.

### ENTSO-E Transparency Platform

https://transparency.entsoe.eu/

Alternativni izvor koji sadrži podatke o proizvodnji, potrošnji,
prekograničnim tokovima i tržišnim cenama električne energije. Za Srbiju
treba proveriti dostupnost konkretnih serija i njihovu vremensku
rezoluciju.

## 3. Faktor emisije CO₂

### Electricity Maps

https://app.electricitymaps.com/

Platforma prikazuje ugljenični intenzitet električne energije. Može se
koristiti odgovarajući podatak o emisiji po kWh, ako je dostupan za
traženu lokaciju i period. Za jednostavniju verziju projekta faktor
emisije može biti i simulirani ulazni podatak.

Primer ilustrativnih vrednosti (nisu izmereni podaci za Srbiju):

| Vreme | Faktor emisije (g CO₂/kWh) |
|-------|----------------------------|
| 00:00 | 450                        |
| 06:00 | 420                        |
| 12:00 | 300                        |
| 18:00 | 480                        |

## 4. Podaci o potrošnji data centra

Preporuka je da se za osnovnu potrošnju data centra napravi sopstveni
simulacioni model. Javno dostupni podaci koji tačno odgovaraju
konkretnom AI data centru mogu biti teško dostupni. Može se koristiti
promenljiv profil tokom dana ili konstantna osnovna potrošnja, na primer
40 kW.

| Vreme | Osnovna potrošnja (kW) |
|-------|------------------------|
| 00:00 | 35                     |
| 06:00 | 40                     |
| 12:00 | 45                     |
| 18:00 | 50                     |
| 23:00 | 38                     |

## 5. Podaci o AI poslovima

I za AI poslove je preporučljivo koristiti simulirane podatke. Za svaki
posao definišu se potrebna snaga, trajanje, vreme dolaska i krajnji rok
izvršavanja. Kasnije se može automatski generisati 10, 20 ili 50 poslova
sa različitim karakteristikama.

| Posao  | Snaga | Trajanje | Dolazak | Rok   |
|--------|-------|----------|---------|-------|
| AI-001 | 15 kW | 3 h      | 02:00   | 12:00 |
| AI-002 | 20 kW | 2 h      | 06:00   | 15:00 |
| AI-003 | 10 kW | 4 h      | 08:00   | 20:00 |
| AI-004 | 25 kW | 3 h      | 12:00   | 23:00 |
| AI-005 | 12 kW | 2 h      | 15:00   | 22:00 |

Ako želiš realističniji izvor, mogu se istražiti javni HPC workload
tragovi, ali to nije neophodno za ovaj projekat.

## 6. Pregled izvora i načina korišćenja

| Podatak                  | Izvor                | Način korišćenja                       |
|--------------------------|----------------------|----------------------------------------|
| Solarni profil           | PVGIS                | Stvarni istorijski / simulirani podaci |
| Cena električne energije | SEEPEX               | Istorijski podaci                      |
| Cena – alternativa       | ENTSO-E              | Istorijski podaci                      |
| Faktor emisije CO2       | Electricity Maps     | Istorijski podaci ili simulacija       |
| Osnovna potrošnja DC     | Sopstveni model      | Simulacija                             |
| AI poslovi               | Sopstveni model      | Simulacija                             |
| Maksimalna snaga mreže   | Korisnički parametar | Unos u aplikaciji                      |

## 7. Predložena organizacija CSV podataka

Naziv primera fajla: `simulation_data.csv`.

Jedan red predstavlja jedan sat simulacije. U stvarnom fajlu treba da
postoje svi sati iz izabranog perioda.

| Sat   | PV (kW) | Cena (€/kWh) | CO₂ (g/kWh) | Osnovna potrošnja (kW) |
|-------|---------|--------------|-------------|------------------------|
| 00:00 | 0       | 0,10         | 450         | 40                     |
| 01:00 | 0       | 0,09         | 440         | 40                     |
| 02:00 | 0       | 0,08         | 430         | 38                     |
| 03:00 | 0       | 0,07         | 420         | 38                     |
| 04:00 | 0       | 0,08         | 410         | 38                     |
| 12:00 | 75      | 0,12         | 300         | 45                     |
| 13:00 | 85      | 0,13         | 290         | 45                     |
| 18:00 | 10      | 0,18         | 470         | 50                     |

Sve vrednosti u ovoj tabeli su ilustrativne, a ne stvarni istorijski
podaci.

## 8. Preporučeni plan prikupljanja podataka

1.  U PVGIS-u izabrati lokaciju Novi Sad i preuzeti satne podatke o
    solarnoj proizvodnji.
2.  Pokušati preuzimanje satnih cena sa SEEPEX-a. Ako istorijski podaci
    nisu besplatno dostupni, koristiti simulirane cene.
3.  Za CO₂ koristiti Electricity Maps ako je dostupan odgovarajući
    pristup; u suprotnom napraviti simulirani faktor emisije.
4.  Napraviti sopstvenu tabelu sa 20–30 AI poslova.
5.  Definisati osnovnu potrošnju data centra i maksimalnu snagu mreže.

**Važan savet:** koristi isti vremenski period za sve podatke. Ako
solarna proizvodnja pokriva jedan dan, cene i faktori emisije treba da
odgovaraju istim satima. Obrati pažnju na vremensku zonu i prelazak na
letnje/zimsko računanje vremena.

## 9. Minimalni skup podataka za uspešan projekat

Za početnu verziju dovoljno je obezbediti 24 ili 48 sati solarnih
podataka, odgovarajuće cene električne energije, profil emisije CO₂,
20–30 simuliranih AI poslova i osnovnu potrošnju data centra. Na tom
skupu mogu se testirati najmanje tri scenarija i pokazati kako Greedy
algoritam reaguje na različite energetske uslove.

## Direktni linkovi

- [PVGIS – Evropska komisija](https://re.jrc.ec.europa.eu/pvg_tools/en/)
- [SEEPEX – Srpska berza električne energije](https://seepex-spot.rs/)
- [ENTSO-E Transparency Platform](https://transparency.entsoe.eu/)
- [Electricity Maps](https://app.electricitymaps.com/)
