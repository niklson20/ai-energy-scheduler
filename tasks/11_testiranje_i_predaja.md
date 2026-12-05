# Faza 11 — Testiranje i predaja

**Cilj:** proveriti da aplikacija ispunjava projektni zadatak i UI specifikaciju i pripremiti projekat za predaju i odbranu.

**Izvor zahteva:** projektni zadatak §2 (tri scenarija, pokazatelji) i §3 (what-if), UI specifikacija §21.

---

## Zadaci

### 11.1. Automatski testovi

- `pytest` prolazi za ceo `simulation/` (faze 02–04).

### 11.2. Tri scenarija (projektni zadatak §2)

Za svaki scenario pokrenuti simulaciju iz UI-ja i zabeležiti pet pokazatelja za naivni i Greedy raspored:

| Scenario | Šta očekujemo da vidimo |
|---|---|
| Visoka solarna proizvodnja | poslovi se pomeraju u sate sa solarnim viškom, raste iskorišćenost solara |
| Smanjena solarna proizvodnja | manji efekat solara, poslovi prate jeftinije sate |
| Mnogo poslova, kratki rokovi | manje slobode, mogući neraspoređeni poslovi, vršna snaga blizu limita |

Rezultate sačuvati u `docs/rezultati/rezultati_scenarija.md` (tabele i kratko tumačenje) kao osnovu za izveštaj i odbranu. Ako je ponašanje drugačije od očekivanog, objasniti zašto, a ne menjati podatke.

### 11.3. What-if analiza (projektni zadatak §3)

- What-if analiza se radi kroz red parametara na Dashboard-u i ponovno pokretanje simulacije (`00_plan.md` §1.7). Posebne what-if kartice nema.
- Promeniti PV snagu (npr. manja i veća od podrazumevane) i limit mreže (strožiji i blaži) i proveriti da se pokazatelji i raspored menjaju logično.
- Strožiji limit ne sme da proizvede greedy raspored koji probija limit.
- Promena poslova na stranici Podešavanja utiče na rezultat.

### 11.4. UI provera

- Proći kroz sve stavke iz UI specifikacije §21 (vizuelno, funkcionalno, tehnički). Izuzetak su stavke koje menja `00_plan.md` §1.9: donji red Dashboard-a ima samo Zaključak (bez What-if i integracija), a what-if parametri se menjaju u redu parametara.
- Proveriti stanja: pre prve simulacije, tokom simulacije, greška (npr. neispravan posao, period van podataka) i uspeh, sa upozorenjima i bez njih. Dani sa 23 i 25 sati (26. 3. i 29. 10. 2023) uz poslove scenarija nisu greška, jer `jobs_for_period` prilagođava poslove danu (`04_scenariji_i_runner.md` §4.2).
- Proveriti srpski format brojeva na svim stranicama i u PDF-u.

### 11.5. Vizuelna provera prema slikama

Postupak je iz `00_plan.md` §3 („Kako se proverava izgled“):

- za svaku od pet stranica napraviti screenshot (prozor 1536 × 1024 px, scenario „Dan sa visokim solarnim prinosom“) i sačuvati ga u `docs/rezultati/screenshots/<stranica>.png`;
- proći kontrolnu listu iz faze te stranice (06–10);
- svako odstupanje od slike u `docs/zadatak/UI_slike/` ispraviti, ili ga potkrepiti odlukom iz `00_plan.md` §1.9;
- proveriti da su sve ilustracije iz `ilustracije_promptovi.md` postavljene i da se ispravno vide.

### 11.6. README i predaja

`README.md` u korenu, na srpskom, sa naslovom `ai-energy-scheduler`. Repozitorijum je javni portfolio, pa README mora jasno predstaviti projekat nekome ko ga vidi prvi put:

- kratak opis problema i rešenja (2–3 rečenice) i screenshot Dashboard-a iz `docs/rezultati/screenshots/` na vrhu;
- ključni rezultati tri scenarija (tabela iz `docs/rezultati/rezultati_scenarija.md`);
- tehnologije;
- instalacija (`pip install -r requirements.txt`), pokretanje (`python main.py`) i pokretanje testova;
- struktura projekta i kratak opis algoritma;
- izvori podataka (link na `data/README.md`) i ograničenja modela;
- način rada: plan i faze u `tasks/`, specifikacija u `docs/zadatak/`.

Pre predaje proveriti da u repozitorijumu nema ličnih podataka, `.env` fajla ni podataka čija licenca ne dozvoljava objavljivanje.

---

## Kriterijumi prihvatanja

- [ ] Sva tri scenarija rade i rezultati su dokumentovani.
- [ ] What-if analiza menja rezultate u skladu sa očekivanjima.
- [ ] Svi kriterijumi iz UI specifikacije §21 su ispunjeni.
- [ ] Screenshot-ovi svih pet stranica odgovaraju slikama iz `docs/zadatak/UI_slike/`, uz odstupanja samo iz `00_plan.md` §1.9.
- [ ] Svi testovi prolaze.
- [ ] Projekat se pokreće na čistom okruženju prema README-u.
