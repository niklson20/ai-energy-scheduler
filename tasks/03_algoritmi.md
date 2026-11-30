# Faza 03 — Naivni i Greedy raspored

**Cilj:** implementirati dva algoritma raspoređivanja koja vraćaju raspored poslova. Bilans i pokazatelje računa faza 02.

**Izvor zahteva:** projektni zadatak §1 i §2 („Način obrade“), `tasks/00_plan.md` §1.2 i §1.5.

---

## Zadaci

### 3.1. `naive_schedule(jobs) -> list[ScheduledJob]`

- Svaki posao: `start_h = dolazak_h`, status `rasporeden`.
- Limit mreže se **ne proverava**. Prekoračenja se vide kroz bilans (`limit_exceeded_hours`, `max_limit_excess_kw`).

### 3.2. `greedy_schedule(jobs, inputs, max_grid_kw) -> list[ScheduledJob]`

Tačno po `00_plan.md` §1.5:

```
opterećenje[t] = base_load_kw[t]
poslovi = sortiraj po (rok_h ↑, energija ↓, id ↑)     # energija = snaga × trajanje

za svaki posao J:
    najbolji = None
    za s od J.dolazak_h do J.rok_h − J.trajanje_h:
        sati = s … s + J.trajanje_h − 1
        ako za neki t u sati: max(0, opterećenje[t] + J.snaga − pv[t]) > max_grid_kw:
            preskoči s
        dodatni_trošak = Σ_t (grid_novo[t] − grid_staro[t]) × cena[t]
        ako dodatni_trošak < najbolji.trošak (strogo manje → kod jednakosti ostaje raniji s):
            najbolji = (s, dodatni_trošak)
    ako najbolji postoji: upiši J, opterećenje[t] += J.snaga za sate izvršavanja
    inače: J je neraspoređen
```

Napomene:

- Poređenje troškova raditi sa malom tolerancijom (npr. `1e-9`), da greške zaokruživanja ne poremete pravilo „raniji početak kod jednakog troška“.
- Ako osnovna potrošnja sama probija limit u nekom satu, nijedan posao ne može da radi u tom satu. To nije greška algoritma, ali faza 04 treba da upozori na to.
- Rezultat vratiti u originalnom redosledu poslova (radi prikaza), bez obzira na redosled obrade.

### 3.3. Testovi (`tests/test_schedulers.py`)

Mali ručno proverljivi primeri:

- Posao se pomera u sat sa solarnim viškom (dodatni trošak 0) umesto u skup sat.
- Kod jednakog troška bira se raniji početak.
- Posao koji ne staje ispod limita ni u jednom terminu dobija status neraspoređen.
- EDF redosled: posao sa ranijim rokom dobija termin pre posla sa kasnijim.
- Greedy nikada ne probija limit; naivni ga može probiti.
- Svi raspoređeni poslovi su u prozoru `[dolazak, rok]`.
- Deterministički rezultat: isti ulaz daje isti izlaz.

---

## Kriterijumi prihvatanja

- [ ] Implementacija odgovara pseudokodu i pravilima iz `00_plan.md` §1.5, bez dodatnih kriterijuma.
- [ ] Greedy raspored nema nijedan sat sa `grid_kw > max_grid_kw`.
- [ ] Svi testovi prolaze.
- [ ] Kod je kratak i čitljiv, sa komentarima koji objašnjavaju korake algoritma (koristi se za odbranu projekta).
