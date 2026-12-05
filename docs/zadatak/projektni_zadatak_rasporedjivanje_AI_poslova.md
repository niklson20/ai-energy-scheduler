# **Projektni zadatak – Energetski svesno raspoređivanje AI poslova u mikromreži data centra**

## **1. Opis zadatka**

AI data centri predstavljaju velike potrošače električne energije, pri čemu se deo njihove potrošnje odnosi na poslove koji ne zahtevaju trenutno izvršavanje, kao što su treniranje modela, batch obrada i evaluacija. Pokretanje ovih poslova u periodima visoke cene električne energije ili smanjene solarne proizvodnje može dovesti do povećanja troškova i opterećenja elektroenergetske mreže. Cilj projekta je razvoj aplikacije koja omogućava energetski efikasno raspoređivanje odloživih AI poslova na osnovu raspoložive solarne proizvodnje, cene električne energije i definisanih rokova izvršavanja. Aplikacija treba da pronađe povoljne termine za izvršavanje poslova, uz poštovanje njihovih vremenskih ograničenja i maksimalne dozvoljene snage preuzimanja iz mreže. Poseban akcenat biće na poređenju predloženog raspoređivanja sa pristupom u kojem se poslovi izvršavaju odmah po dolasku.

## **2. Opis sistema**

Sistem će biti realizovan kao simulaciona aplikacija, pri čemu će se koristiti simulirani ulazni podaci za vremenski period od jednog ili više dana.

**Ulazni podaci:**

* Profil solarne proizvodnje (PV) po satu.
* Cena električne energije iz mreže po satu.
* Faktor emisije CO₂ električne energije.
* Osnovno neodloživo opterećenje data centra.
* Lista AI poslova, za koje se definišu potrebna snaga, trajanje, najranije vreme početka i krajnji rok izvršavanja.
* Maksimalna dozvoljena snaga preuzimanja električne energije iz mreže.

**Komponente sistema:**

* Simulirani solarni izvor električne energije.
* Priključak na elektroenergetsku mrežu sa definisanim ograničenjem snage.
* Data centar sa osnovnim neodloživim opterećenjem i odloživim AI poslovima.
* Modul za raspoređivanje poslova.
* Modul za proračun energetskog bilansa i analizu rezultata.

**Način obrade:**

Na osnovu ulaznih podataka, aplikacija će primenom pohlepne heuristike (Greedy Algorithm) određivati najpovoljnije termine za izvršavanje pojedinačnih AI poslova. Algoritam će razmatrati dozvoljene termine u okviru definisanih rokova i birati one koji omogućavaju smanjenje troškova električne energije, uz proveru maksimalne dozvoljene snage preuzimanja iz mreže. Za svaki vremenski interval vršiće se proračun energetskog bilansa, uzimajući u obzir osnovnu potrošnju, potrošnju AI poslova i raspoloživu solarnu proizvodnju. Rezultati optimizovanog rasporeda biće upoređeni sa naivnim rasporedom, u kojem se svaki posao pokreće odmah po dolasku.

**Očekivani rezultati:**

Efikasnost raspoređivanja biće analizirana na osnovu sledećih pokazatelja:

* Ukupan trošak električne energije.
* Iskorišćenost raspoložive solarne energije.
* Ukupna emisija CO₂.
* Maksimalna snaga preuzeta iz elektroenergetske mreže.
* Broj poslova koji nisu mogli biti raspoređeni u zadatim rokovima.

Predviđeno je testiranje sistema kroz najmanje tri scenarija: dan sa visokom solarnom proizvodnjom, dan sa smanjenom solarnom proizvodnjom i scenario sa povećanim brojem poslova i kratkim rokovima izvršavanja.

## **3. Vizualizacija i korisnički prikaz**

Aplikacija će imati jednostavan grafički korisnički interfejs koji omogućava pregled ulaznih parametara, rezultata raspoređivanja i poređenje različitih načina izvršavanja AI poslova. Korisniku će biti omogućeno menjanje osnovnih parametara simulacije, uključujući maksimalnu snagu preuzimanja iz mreže, instalisanu snagu solarne elektrane, profil solarne proizvodnje, cenu električne energije i karakteristike AI poslova.

Rezultati će biti prikazani pomoću grafikona i tabela, koji će obuhvatiti:

* Solarno proizvedenu energiju, ukupno opterećenje data centra i snagu preuzetu iz mreže.
* Cenu električne energije po vremenskim intervalima.
* Gantov dijagram sa vremenima izvršavanja pojedinačnih poslova.
* Uporedni prikaz troškova, emisije CO₂, iskorišćenosti solarne energije i vršne snage za naivni i optimizovani raspored.

Korisniku će biti omogućeno menjanje parametara i ponovno pokretanje simulacije radi sprovođenja tzv. what-if analize (analize uticaja promene parametara na energetske pokazatelje i raspored poslova).

## **Napomena – Integracije, proširenja i praktična primena**

U praktičnoj primeni, predloženi sistem mogao bi da se poveže sa sistemima za upravljanje mikromrežom (GMS), sistemima za upravljanje baterijskim skladištima energije (BESS) i sistemima za upravljanje poslovima u računarskim klasterima, kao što su Slurm i Kubernetes. Informacije o planiranom opterećenju mogle bi se koristiti za unapređenje upravljanja potrošnjom i raspoloživim energetskim resursima. Moguća proširenja sistema obuhvataju uvođenje baterijskog skladišta energije, primenu naprednijih optimizacionih metoda, kao i razmatranje poslova čije izvršavanje može biti privremeno prekinuto i nastavljeno kasnije. Praktična primena ovakvog sistema ogleda se u smanjenju troškova električne energije, boljem iskorišćenju obnovljivih izvora i smanjenju opterećenja elektroenergetske mreže u AI data centrima.