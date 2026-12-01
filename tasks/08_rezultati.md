# Faza 08 — Rezultati

**Referentna slika:** `docs/UI_slike/rezultati_simulacije.jpeg`
**Ruta:** `/rezultati`
**Izvor zahteva:** slika, projektni zadatak §2 („Očekivani rezultati“) i §3, `tasks/00_plan.md` §1.9.

Stranica koristi iste komponente kao Dashboard (`kpi_card`, `charts.*`, `gantt`). Grafikoni se ne pišu ponovo.

---

## Raspored (odozgo nadole)

```
Zaglavlje: „Rezultati simulacije“                         [status]
KPI × 5 (bez poređenja)
Energetski bilans             │ Cena električne energije
Raspored AI poslova (Gantt)   │ Poređenje algoritama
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

### 8.6. Stanja

- Bez rezultata: zaglavlje i `empty_state()` umesto KPI kartica i grafikona.
- Tokom simulacije: badge „Simulacija u toku...“. Prikazani su prethodni rezultati, ako postoje.

---

## Kontrolna lista za vizuelnu proveru (screenshot vs. `rezultati_simulacije.jpeg`)

- [ ] Zaglavlje sa badge-om desno, bez podnaslova i zupčanika.
- [ ] 5 KPI kartica bez reda poređenja.
- [ ] 2 × 2 raspored grafikona kao na slici.
- [ ] Boje po UI specifikaciji (solar žuta).
- [ ] Svi brojevi u srpskom formatu i iz `SimulationResult` (isti rezultat kao na Dashboard-u).
