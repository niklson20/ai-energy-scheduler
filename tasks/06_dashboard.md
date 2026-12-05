# Faza 06 — Dashboard

**Referentna slika:** `docs/zadatak/UI_slike/dashboard.png`
**Ruta:** `/`
**Izvor zahteva:** slika, UI specifikacija §5.2, §7–13, §15, §18, `tasks/00_plan.md` §1.9 (boje, format, nazivi).

Stranica mora izgledati kao na slici. Razlike su dozvoljene samo tamo gde ih propisuje `00_plan.md` §1.9 i ovaj fajl.

---

## Raspored (odozgo nadole)

```
┌ Zaglavlje ───────────────────────────────────────────────────────────────┐
│ Naslov + podnaslov                                  [status] [zupčanik]  │
├ Red parametara: 5 zasebnih kartica u jednom redu ───────────────────────┤
│ Period │ Maks. snaga iz mreže │ Instalisana solarna snaga │ Scenario │ ▶ │
├ 5 KPI kartica ───────────────────────────────────────────────────────────┤
├ Energetski bilans                 │ Cena električne energije             ┤
├ Raspored AI poslova (Gantt)       │ Poređenje algoritama                 ┤
├ Zaključak (cela širina) ──────────────────────────────────────────────────┤
└──────────────────────────────────────────────────────────────────────────┘
```

**Izmene u odnosu na sliku** (`00_plan.md` §1.7, §1.9): kartice „What-if analiza“ i „Moguće integracije“ se **ne prave**. What-if analiza se radi kroz red parametara i dugme „Pokreni simulaciju“. Donji red ima samo karticu „Zaključak“ preko cele širine.

---

## Sekcije

### 6.1. Zaglavlje

- Naslov: **„Energetski svesno raspoređivanje AI poslova“**.
- Podnaslov: „Optimizacija rasporeda za niže troškove, manju emisiju i efikasnije korišćenje solarne energije“.
- Desno: badge statusa (`00_plan.md` §1.9, tekst iz UI specifikacije §7) i kvadratno dugme sa ikonom zupčanika (`settings`), belo sa ivicom, koje vodi na `/podesavanja`.

### 6.2. Red parametara

Pet **zasebnih** belih kartica iste visine u jednom redu. Svaka ima ikonu i labelu gore, a kontrolu ispod:

| # | Ikona | Labela | Kontrola |
|---|---|---|---|
| 1 | `calendar_month` | Period simulacije | izbor opsega datuma (prikaz „24.06.2025 – 25.06.2025“ sa ikonom kalendara levo i strelicom desno); dozvoljeni samo datumi iz dostupnih podataka, a opseg daje mala funkcija u `simulation/data_loader.py` (npr. `available_period()`), koju koristi i `load_inputs`; UI ne čita podatke sam i ne upisuje datume kao konstante (odluka autora); ispod kontrole mali sivi natpis „Dostupni podaci: 2023.“ (`00_plan.md` §1.9); promena perioda pravi novu listu poslova iz dnevnog skupa scenarija, isto kao na Podešavanjima (`07_podesavanja.md` §7.2, OP-4, uključujući potvrdu ako su poslovi ručno menjani) |
| 2 | `bolt` | Maks. snaga iz mreže | numeričko polje sa sufiksom „kW“ u sivom delu desno |
| 3 | `solar_power` | Instalisana solarna snaga | numeričko polje sa sufiksom „kW“ (`00_plan.md` §1.9) |
| 4 | `science` | Scenario | padajuća lista sa tri scenarija (`00_plan.md` §1.6); izbor postavlja predloženi period i skup poslova scenarija, isto kao na Podešavanjima (`07_podesavanja.md` §7.3, uključujući potvrdu ako su poslovi ručno menjani); kada je `params.scenario_id` `None` (posle izmene perioda, limita, PV snage ili poslova, `05_ui_osnova.md` §5.6), u listi piše „Prilagođeno“, isti naziv kao na Izveštaju (`09_izvestaj.md` §9.2); „Prilagođeno“ nije opcija koja se može izabrati, a izbor bilo kog scenarija (i istog kao poslednji) ponovo postavlja scenario (odluka autora) |
| 5 | — | — | kartica sa svetloplavom pozadinom (`--primary-soft`) i velikim primarnim dugmetom „▶ Pokreni simulaciju“ preko cele kartice |

Dugme tokom simulacije: disabled, spinner i tekst „Simulacija u toku...“ (UI specifikacija §8). Neispravan unos: crvena ivica i kratka poruka ispod polja.

Validacija polja (odluka autora):

- Pravila za „Maks. snaga iz mreže“ (> 0 kW) i „Instalisana solarna snaga“ (≥ 0 kW) izdvajaju se iz `runner.validate` i `load_inputs` u male funkcije u `simulation/` (npr. u `data_loader.py`, pored `validate_job`), sa istim porukama i sa testovima. Koriste ih `runner.validate`, `load_inputs` i `form_controls.py`, koji prikazuje poruku ispod polja. Pravila se ne kopiraju u UI.
- Prazno polje ili tekst koji nije broj je takođe neispravan unos.
- Neispravna vrednost se ne upisuje u `state.params`. Dok je bilo koje polje u redu parametara neispravno, dugme „Pokreni simulaciju“ je disabled (stil disabled iz UI specifikacije §8).

### 6.3. KPI kartice (Greedy raspored, poređenje sa naivnim)

Pet kartica u jednom redu, sa bojama i ikonama iz `05_ui_osnova.md` §5.8. Sadržaj kao na slici:

| Kartica | Vrednost | Red pored vrednosti | Red ispod |
|---|---|---|---|
| Ukupan trošak energije | `412,50 €` | strelica + % promene | „(vs. naivni raspored: 507,20 €)“ |
| Emisija CO₂ | `842,3 kg` | strelica + % | „(vs. naivni: 1.054,7 kg)“ |
| Iskorišćenost solarne energije | `87,6 %` | strelica + promena u pp | — |
| Vršna snaga iz mreže | `930 kW` | strelica + % | — |
| Nezavršeni poslovi | `0` | — | „✓ Svi u rokovima“ (ako je 0) / „N posla van roka“ u `--danger` (ako je > 0) |

Strelica i boja promene dolaze iz `metrics.compare`: zelena ako je promena povoljna, crvena ako je nepovoljna, bez obzira na smer. Ako promene nema (`favorable is None`), prikaz je neutralan: siv tekst (`--text-muted`), bez strelice, npr. „0 %“ (`00_plan.md` §1.4).

### 6.4. Energetski bilans

- Kartica sa ikonom `show_chart` i naslovom „Energetski bilans“. Legenda je u istom redu desno od naslova: tačke + „Solarna proizvodnja“, „Ukupno opterećenje DC“, „Snaga iz mreže“.
- Serije i boje: solar `#FFB82E`, opterećenje `#2787F5`, mreža `#9147D5`. Linije sa tačkama i blago popunjenom površinom ispod.
- Osa X za jednodnevni period: 00:00–24:00, oznake svaka 4 sata (`00_plan.md` §1.9; slika ide do 23:00). Tačke su na početku sata (00:00 … 23:00). Osa Y: „Snaga (kW)“. Tooltip sa vremenom i sve tri vrednosti.
- Osa Y ide od 0 do vrha sa okruglim korakom (odluka autora). Korak je najmanji broj iz niza 100, 200, 250, 500, 1.000, 2.000, 2.500, 5.000 … kW sa kojim osa ima najviše 5 koraka, a vrh je prvi umnožak koraka koji nije manji od najveće vrednosti (najmanje 500 kW). Tako osa ima 4–6 oznaka, brojevi su bez decimala, a svaka oznaka je tačna vrednost svoje linije mreže (npr. najveća vrednost 2.040 kW → 0 · 500 · 1.000 · 1.500 · 2.000 · 2.500). Naziv i brojevi ose Y su posebna kolona levo od grafikona, van skrola, pa ostaju vidljivi dok se grafikon skroluje.
- Period od više dana (odluka autora, `00_plan.md` §1.9): grafikon je širok `broj dana × 100 %` širine kartice i skroluje se vodoravno; širine dana prate broj sati (`day_hours`), pa su i dani od 23 i 25 sati na pravom mestu. Oznake ose ostaju na 4 sata, a ponoć svakog dana je isprekidana vertikalna linija (`--border-strong`). Za 2 dana datum piše na osi u ponoć („14.06. 00:00“). Za više od 2 dana iznad grafikona je red datuma („13.06.2023“ …), po jedan iznad svakog dana.

### 6.5. Cena električne energije

- Ikona `schedule` / `paid`, naslov „Cena električne energije“, bez legende.
- Linija `#9147D5` sa tačkama, osa Y „Cena (€/kWh)“, osa X ista kao kod bilansa.
- Osa Y kao kod bilansa (okrugao korak, 4–6 oznaka, kolona van skrola), sa korakom iz niza 0,01, 0,02, 0,05, 0,10, 0,20, 0,50 … €/kWh i vrhom najmanje 0,05 €/kWh. Brojevi imaju dve decimale (npr. najveća cena 0,132 €/kWh → 0,00 · 0,05 · 0,10 · 0,15). Period od više dana isto kao kod bilansa (§6.4).

### 6.6. Raspored AI poslova (Gantov dijagram)

- Ikona `calendar_month`, naslov „Raspored AI poslova (Gantov dijagram)“.
- Legenda u istom redu desno od naslova, kao kod bilansa (§6.4): tačke u boji tipa posla + „Trening modela“, „Batch obrada“, „Evaluacija“ (odluka autora; na slici je nema, `00_plan.md` §1.9). Neraspoređen posao nije u legendi, jer ima tekst „Neraspoređen“.
- Vremenska osa **gore** (00:00, 04:00, … 24:00, `00_plan.md` §1.9), vertikalne linije mreže.
- Levo nazivi poslova, desno trake u boji tipa posla (`00_plan.md` §1.9), sa tekstom „HH:MM – HH:MM“ unutar trake. Ako tekst ne staje u traku (kratak posao), prikazuje se ceo, sivom bojom, odmah desno od trake, a kod trake pri kraju ose levo od nje, kako ne bi izašao iz kartice (odluka autora).
- Neraspoređen posao: red sa crvenom oznakom i tekstom „Neraspoređen“ umesto trake.
- Tooltip po UI specifikaciji §12. Pozicije traka isključivo iz `SimulationResult` (Greedy).
- Ako ima više poslova nego što staje u visinu kartice, kartica ima unutrašnji vertikalni skrol.
- Period od više dana (odluka autora, `00_plan.md` §1.9): vremenska osa ima po jednu oznaku na početku svakog dana („13.06.“ …), a širina je 24 px po satu (najmanje 576 px), sa vodoravnim skrolom. Kolona sa nazivima poslova ostaje na mestu pri vodoravnom skrolu, a pri vertikalnom skrolu se pomera zajedno sa trakama. Za jedan dan Gantt je širok kao kartica, bez vodoravnog skrola.

### 6.7. Poređenje algoritama

- Ikona `balance`, naslov „Poređenje algoritama“. Legenda gore desno: „Naivni“ `#3485E8`, „Greedy“ `#20B66A`.
- Četiri grupe: „Trošak (€)“, „CO₂ (kg)“, „Solarna energija (%)“, „Vršna snaga (kW)“, sa vrednošću iznad svakog stubića u srpskom formatu.
- Metrike imaju različite jedinice. Zato se svaka grupa skalira na svoju najveću vrednost, kao na slici (stubići različitih grupa nisu na istoj skali), a stvarne vrednosti se prikazuju iznad stubića i u tooltip-u.

### 6.8. Zaključak

- Kartica preko cele širine, sa svetlozelenom pozadinom `--optimized-soft`, zelenom ikonom `check_circle` i naslovom „Zaključak“.
- Tekst iz `conclusions.conclusion(result)` (faza 04), 13–15 px.
- Desno ilustracija `app/assets/images/zakljucak_kartica.png` (vetrenjače i solarni paneli na zelenom brežuljku), poravnata dole desno.

### 6.9. Stanja (UI specifikacija §18)

- Pre prve simulacije: vidljivi su zaglavlje i red parametara. Na mestu KPI kartica, grafikona i Zaključka je `empty_state()`. Ne prikazuju se izmišljene vrednosti.
- Greška: badge „Greška simulacije“ i jasna poruka (npr. `ui.notify` tipa `negative`), prethodni rezultati ostaju, bez traceback-a.
- Uspeh sa upozorenjima: rezultat se prikazuje normalno, a za svako upozorenje iz `result.warnings` (faza 04, 4.3) prikazuje se `ui.notify` tipa `warning`. Trajno se upozorenja vide u Detaljnoj analizi na Izveštaju (`09_izvestaj.md` §9.6).

---

## Kontrolna lista za vizuelnu proveru (screenshot vs. `dashboard.png`)

- [ ] Redosled i raspored sekcija kao na slici (5 + 5 + 2 + 2 kolone), a donji red samo Zaključak preko cele širine; nema kartica What-if i „Moguće integracije“.
- [ ] Svi naslovi i tekstovi kao na slici, uz ujednačene nazive iz `00_plan.md` §1.9.
- [ ] Ikone na istim mestima.
- [ ] Boje po UI specifikaciji; KPI kartice sa obojenim pozadinama kao na slici.
- [ ] Gantt sa vremenskom osom gore i tekstom vremena unutar traka.
- [ ] Ilustracija u kartici Zaključak na mestu kao na slici.
- [ ] Svi brojevi u srpskom formatu i iz stvarne simulacije.
