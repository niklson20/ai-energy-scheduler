# Faza 08 — Rezultati

**Referentna slika:** `docs/zadatak/UI_slike/rezultati_simulacije.jpeg`
**Ruta:** `/rezultati`
**Izvor zahteva:** slika, projektni zadatak §2 („Očekivani rezultati“) i §3, `tasks/00_plan.md` §1.9.

Stranica koristi iste komponente kao Dashboard (`kpi_card`, `charts.*`, `gantt`). Grafikoni se ne pišu ponovo.

Pored onoga što je na slici, Rezultati imaju i tabelu „Raspored poslova“ (§8.6), koju Dashboard nema. Bez nje bi stranica samo ponavljala deo Dashboard-a, a projektni zadatak §3 traži da se rezultati prikažu „pomoću grafikona i tabela“, uz uporedni prikaz naivnog i optimizovanog rasporeda (odluka autora, `00_plan.md` §1.9).

---

## Raspored (odozgo nadole)

```
Zaglavlje: „Rezultati simulacije“                         [status]
KPI × 5 (bez poređenja)
Energetski bilans             │ Cena električne energije
Raspored AI poslova (Gantt)   │ Poređenje algoritama
Raspored poslova (tabela, preko cele širine)
```

---

## Sekcije

### 8.1. Zaglavlje

- Naslov: **„Rezultati simulacije“**, bez podnaslova (kao na slici).
- Desno: badge statusa (npr. „Simulacija završena“, zeleni). Nema zupčanika.

### 8.2. KPI kartice

- Pet kartica sa istim bojama, ikonama i nazivima kao na Dashboard-u (`05_ui_osnova.md` §5.8), sa vrednostima **Greedy** rasporeda.
- **Bez reda poređenja** sa naivnim rasporedom (kao na slici), samo naziv i vrednost.

### 8.3. Energetski bilans i cena

- Isti grafikoni kao na Dashboard-u (`06_dashboard.md` §6.4–6.5), na istom mestu u dve kolone.
- Osa X za jednodnevni period: 00:00–24:00, oznake svaka 4 sata (kao na slici i na Dashboard-u, `00_plan.md` §1.9).
- Solarna proizvodnja je žuta `#FFB82E`, a ne zelena kao na slici (`00_plan.md` §1.9).

### 8.4. Raspored AI poslova (Gantov dijagram)

- Isti Gantt kao na Dashboard-u (`06_dashboard.md` §6.6), Greedy raspored, osa 00:00–24:00.

### 8.5. Poređenje algoritama

- Isti grafikon kao na Dashboard-u (`06_dashboard.md` §6.7), legenda „Naivni“ / „Greedy“.

### 8.6. Raspored poslova (tabela)

Termin svakog posla u naivnom i u Greedy rasporedu, jedan red po poslu (odluka autora, nije na slici).

- Kartica „Raspored poslova“ ispod grafikona, preko cele širine.
- Tabela izgleda kao tabela poslova na Podešavanjima (`07_podesavanja.md` §7.4): iste klase, isti badge tipa posla, ista visina sa skrolom unutar kartice i zaglavlje koje ostaje vidljivo pri skrolovanju (`00_plan.md` §1.9, „Ista komponenta na svim stranicama“). Nema kolone „Akcije“.
- Kolone: Naziv posla, Tip, Snaga (kW), Najranije pokretanje, Rok, Naivni raspored, Greedy raspored, Status.
  - Najranije pokretanje i rok su u istom formatu kao na Podešavanjima (`fmt_datetime`, rok u ponoć je „14.06.2023 00:00“).
  - Termin je „početak – završetak“: „13.06.2023 08:00 – 12:00“, a ako se posao završava sledećeg dana, i završetak ima datum („13.06.2023 22:00 – 14.06.2023 00:00“). Isti format važi za jedan i za više dana.
  - Status je badge kao u Gantt-u: „Raspoređen“ (zelen) ili „Neraspoređen“ (crven, `#E55353`). Neraspoređen posao u koloni „Greedy raspored“ ima „—“. Naivni raspored uvek pokreće sve poslove (`00_plan.md` §1.5), pa njegova kolona uvek ima termin.
- Redosled redova je isti kao u Gantt-u: po početku u Greedy rasporedu, pa po ID-u, a neraspoređeni su na kraju.
- Bez dodatnih kolona i izračunavanja (npr. pomak termina). Sve vrednosti su iz `SimulationResult` (`result.naive`, `result.greedy`).
- Tabela je samo na Rezultatima: ne ide na Dashboard, Izveštaj ni u PDF.

### 8.7. Stanja

- Bez rezultata: zaglavlje i `empty_state()` umesto KPI kartica, grafikona i tabele.
- Tokom simulacije: badge „Simulacija u toku...“. Prikazani su prethodni rezultati, ako postoje.
- Rezultati nemaju dugme za pokretanje, pa se simulacija pokreće na Dashboard-u ili Podešavanjima (npr. korisnik tokom simulacije otvori Rezultate, ili ih ima otvorene u drugoj kartici pregledača). Stranica zato sama prati stanje: mali `ui.timer` (npr. svakih 0,5 s) poredi `state.status` i `state.last_result` sa prikazanim i, samo kada se promene, osveži ono što se promenilo: promena statusa osvežava samo badge, a promena rezultata KPI kartice, grafikone i tabelu (da grafikoni ne trepnu na početku simulacije, kada se menja samo status). Rezultat se poredi identitetom (`is`), ne sa `==`, jer bi poređenje celog `SimulationResult` svakih 0,5 s bilo sporo, a nov rezultat jednak starom ne bi osvežio prikaz. Po završetku simulacije badge pređe u „Simulacija završena“ (ili „Greška simulacije“) i prikažu se novi rezultati, bez ponovnog učitavanja stranice. Bez promene stanja ništa se ne pravi ponovo (odluka autora).
- Greška: badge „Greška simulacije“ i prethodni rezultati (ili `empty_state()` ako ih nema), bez nove poruke, jer je poruka već prikazana na stranici sa koje je simulacija pokrenuta (odluka autora, UI specifikacija §18).

---

## Kontrolna lista za vizuelnu proveru (screenshot vs. `rezultati_simulacije.jpeg`)

- [ ] Zaglavlje sa badge-om desno, bez podnaslova i zupčanika.
- [ ] 5 KPI kartica bez reda poređenja.
- [ ] 2 × 2 raspored grafikona kao na slici.
- [ ] Ispod grafikona tabela „Raspored poslova“ preko cele širine, istog izgleda kao tabela na Podešavanjima (§8.6).
- [ ] Boje po UI specifikaciji (solar žuta).
- [ ] Svi brojevi u srpskom formatu i iz `SimulationResult` (isti rezultat kao na Dashboard-u).
