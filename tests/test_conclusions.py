"""Tekstovi Detaljne analize i Zaključka (tasks/04_scenariji_i_runner.md §4.5).

Svaki primer ima 2–3 sata; očekivane vrednosti su izračunate u komentarima po 00_plan.md §1.3–1.5.
"""

from simulation.conclusions import CostChange, conclusion, cost_change, detailed_analysis
from tests.helpers import make_inputs, make_job, simulate


def povoljan_slucaj(max_grid_kw=1000):
    # PV = [0, 300, 0], osnovna 100 kW, cena [0,2; 0,1; 0,2] €/kWh, CO₂ 100 g/kWh
    # Posao A: 200 kW, 1 h, prozor 0–3.
    # Naivni (A u 0): opterećenje [300, 100, 100], mreža [300, 0, 100]
    #   trošak = 300·0,2 + 100·0,2 = 80 €, CO₂ = 400·100 g = 40 kg, vršna 300 kW,
    #   solar iskorišćen 100 od 300 → 33,3 %
    # Greedy (A u 1, solarni višak, dodatni trošak 0): mreža [100, 0, 100]
    #   trošak = 40 € (−50 %), CO₂ = 20 kg (−50 %), vršna 100 kW (−66,7 %), solar 100 % (+66,7 pp)
    inputs = make_inputs(pv=[0, 300, 0], price=[0.2, 0.1, 0.2], co2=[100] * 3, base=[100] * 3)
    return simulate(inputs, [make_job("A", 200, 1, 0, 3)], max_grid_kw)


def test_povoljan_slucaj():
    result = povoljan_slucaj()
    assert result.greedy.scheduled_jobs[0].start_h == 1
    assert detailed_analysis(result) == [
        ("ok", "Efikasno korišćenje viška solarne energije",
         "veći deo potrošnje je preusmeren na period najveće solarne proizvodnje."),
        ("ok", "Smanjenje vršne snage iz mreže",
         "vršna snaga je smanjena za 66,7 % (sa 300 kW na 100 kW)."),
        ("ok", "Svi poslovi završeni u roku",
         "0 nezavršenih poslova, uz poštovanje svih definisanih rokova."),
    ]
    assert conclusion(result) == (
        "Greedy raspored omogućava uštedu od 50,0 % u troškovima energije, smanjenje emisije "
        "CO₂ za 50,0 % i povećanje iskorišćenosti solarne energije za 66,7 pp.")


def test_nepovoljan_slucaj():
    # Bez PV; cena [0,2; 0,1], CO₂ [100; 200] g/kWh, osnovna 100 kW. Posao A: 100 kW, 1 h, prozor 0–2.
    # Naivni (A u 0): mreža [200, 100] → trošak 40 + 10 = 50 €, CO₂ 20 + 20 = 40 kg, vršna 200 kW
    # Greedy bira jeftiniji sat 1: mreža [100, 200] → trošak 20 + 20 = 40 € (−20 %),
    #   CO₂ 10 + 40 = 50 kg (+25 %), vršna 200 kW (bez promene)
    inputs = make_inputs(pv=[0, 0], price=[0.2, 0.1], co2=[100, 200], base=[100, 100])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 2)], 1000)
    assert result.greedy.scheduled_jobs[0].start_h == 1
    assert detailed_analysis(result) == [
        ("upozorenje", "Nema solarne proizvodnje",
         "u izabranom periodu solarna elektrana ne proizvodi energiju."),
        # jednaka vršna snaga je neutralna promena → status „ok“ (tasks/04 §4.5)
        ("ok", "Vršna snaga iz mreže nije smanjena",
         "200 kW kod naivnog i 200 kW kod Greedy rasporeda."),
        ("ok", "Svi poslovi završeni u roku",
         "0 nezavršenih poslova, uz poštovanje svih definisanih rokova."),
    ]
    assert conclusion(result) == ("Greedy raspored omogućava uštedu od 20,0 % u troškovima "
                                  "energije, ali dovodi do povećanja emisije CO₂ za 25,0 %.")


def test_jednake_vrednosti_imaju_status_ok():
    # PV = [100, 100], osnovna 200 kW troši svu solarnu proizvodnju u oba sata.
    # Cena [0,2; 0,1] €/kWh, CO₂ 100 g/kWh. Posao A: 100 kW, 1 h, prozor 0–2.
    # Naivni (A u 0): opterećenje [300, 200], mreža [200, 100], solar iskorišćen 200/200 = 100 %
    # Greedy (A u 1, dodatni trošak 10 € < 20 €): mreža [100, 200], solar 100 %
    # Iskorišćenost 100 % = 100 % i vršna snaga 200 kW = 200 kW → obe stavke „ok“ (tasks/04 §4.5)
    inputs = make_inputs(pv=[100, 100], price=[0.2, 0.1], co2=[100, 100], base=[200, 200])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 2)], 1000)
    assert result.greedy.scheduled_jobs[0].start_h == 1
    items = detailed_analysis(result)
    assert items[0] == ("ok", "Iskorišćenost solarne energije nije povećana",
                        "100,0 % u odnosu na 100,0 % kod naivnog rasporeda.")
    assert items[1] == ("ok", "Vršna snaga iz mreže nije smanjena",
                        "200 kW kod naivnog i 200 kW kod Greedy rasporeda.")


def test_samo_pogorsanje_i_solar_nije_povecan():
    # Isti ulazi kao u povoljnom slučaju, ali rezultati zamenjeni: „naivni“ je raspored sa A u 1,
    # a „Greedy“ sa A u 0. Tekst mora tačno reći da je sve gore, bez ulepšavanja:
    # trošak 40 → 80 € (+100 %), CO₂ 20 → 40 kg (+100 %), solar 100 → 33,3 % (−66,7 pp),
    # vršna 100 → 300 kW
    result = povoljan_slucaj()
    result.naive, result.greedy = result.greedy, result.naive
    items = detailed_analysis(result)
    assert items[0] == ("upozorenje", "Iskorišćenost solarne energije nije povećana",
                        "33,3 % u odnosu na 100,0 % kod naivnog rasporeda.")
    assert items[1] == ("upozorenje", "Vršna snaga iz mreže nije smanjena",
                        "100 kW kod naivnog i 300 kW kod Greedy rasporeda.")
    assert conclusion(result) == (
        "Greedy raspored dovodi do povećanja troškova energije za 100,0 %, povećanja emisije "
        "CO₂ za 100,0 % i smanjenja iskorišćenosti solarne energije za 66,7 pp.")


def test_bez_promene():
    # Jedan sat, PV 0, posao može samo u satu 0: oba rasporeda su ista
    inputs = make_inputs(pv=[0], price=[0.1], co2=[100], base=[100])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 1)], 1000)
    assert conclusion(result) == ("Greedy raspored daje iste troškove energije i emisiju CO₂ "
                                  "kao naivni raspored.")


def nezavrseni_posao():
    # Bez PV, cena 0,1 €/kWh, CO₂ 100 g/kWh, osnovna 100 kW, limit 250 kW.
    # A: 200 kW, 1 h, prozor 0–2 → 100 + 200 = 300 > 250 u oba sata → neraspoređen.
    # B: 100 kW, 1 h, prozor 0–2 → mreža 200 ≤ 250, isti trošak u oba sata → raniji, sat 0.
    # Naivni (A i B u 0): mreža [400, 100] → trošak 50 €, CO₂ 50 kg, vršna 400 kW,
    #   limit probijen u 1 satu za 400 − 250 = 150 kW
    # Greedy (B u 0): mreža [200, 100] → trošak 30 € (−40 %), CO₂ 30 kg (−40 %), vršna 200 kW (−50 %)
    # Nepokrenut je A: 200 kW × 1 h = 200 kWh
    inputs = make_inputs(pv=[0, 0], price=[0.1, 0.1], co2=[100, 100], base=[100, 100])
    jobs = [make_job("A", 200, 1, 0, 2), make_job("B", 100, 1, 0, 2)]
    return simulate(inputs, jobs, 250)


def test_nezavrseni_poslovi():
    result = nezavrseni_posao()
    assert result.greedy.metrics.unscheduled_count == 1
    assert detailed_analysis(result) == [
        ("upozorenje", "Nema solarne proizvodnje",
         "u izabranom periodu solarna elektrana ne proizvodi energiju."),
        ("ok", "Smanjenje vršne snage iz mreže",
         "vršna snaga je smanjena za 50,0 % (sa 400 kW na 200 kW)."),
        ("upozorenje", "Nezavršeni poslovi: 1",
         "za njih nije pronađen termin u roku ispod maksimalne snage iz mreže. Naivni raspored "
         "plaća i ove poslove (200,0 kWh), pa razlika u trošku i emisiji nije ušteda za isti "
         "obavljeni posao."),
        ("upozorenje", "Naivni raspored probija limit mreže",
         "tokom 1 sata perioda, najviše za 150 kW; Greedy raspored poštuje limit."),
    ]
    # OP-7: sa nepokrenutim poslovima nema reči „ušteda“ (tasks/04 §4.5)
    assert conclusion(result) == (
        "Greedy raspored ima 40,0 % manji trošak energije i 40,0 % manju emisiju CO₂, ali nije "
        "pokrenuo 1 posao (200,0 kWh), koji naivni raspored plaća. Zato ova razlika nije ušteda "
        "za isti obavljeni posao.")


def test_vise_nezavrsenih_poslova_i_kwh():
    # Bez PV, osnovna 100 kW, limit 150 kW: posao od 100 kW nigde ne staje (200 > 150).
    # Tri posla: 100 kW × 1 h, 100 kW × 2 h i 120 kW × 1 h → 100 + 200 + 120 = 420 kWh
    # Naivni: mreža [100 + 100 + 100 + 120, 100 + 100] = [420, 200] → 62 €, 62 kg
    # Greedy (ništa ne pokreće): mreža [100, 100] → 20 €, 20 kg → 1 − 20/62 = 67,7 % manje
    inputs = make_inputs(pv=[0, 0], price=[0.1, 0.1], co2=[100, 100], base=[100, 100])
    jobs = [make_job("A", 100, 1, 0, 2), make_job("B", 100, 2, 0, 2),
            make_job("C", 120, 1, 0, 2)]
    result = simulate(inputs, jobs, 150)
    assert conclusion(result) == (
        "Greedy raspored ima 67,7 % manji trošak energije i 67,7 % manju emisiju CO₂, ali nije "
        "pokrenuo 3 posla (420,0 kWh), koje naivni raspored plaća. Zato ova razlika nije ušteda "
        "za isti obavljeni posao.")


def test_nezavrseni_poslovi_manji_trosak_i_veca_emisija():
    # Bez PV, osnovna 100 kW, limit 250 kW, cena [0,2; 0,1] €/kWh, CO₂ [100; 400] g/kWh.
    # A: 200 kW, 1 h, prozor 0–2 → 300 > 250 u oba sata → neraspoređen (200 kWh).
    # B: 100 kW, 1 h, prozor 0–2 → Greedy bira jeftiniji sat 1.
    # Naivni (A i B u 0): mreža [400, 100] → 80 + 10 = 90 €, 40 + 40 = 80 kg
    # Greedy (B u 1): mreža [100, 200] → 20 + 20 = 40 € (55,6 % manje), 10 + 80 = 90 kg (12,5 % više)
    inputs = make_inputs(pv=[0, 0], price=[0.2, 0.1], co2=[100, 400], base=[100, 100])
    jobs = [make_job("A", 200, 1, 0, 2), make_job("B", 100, 1, 0, 2)]
    result = simulate(inputs, jobs, 250)
    assert result.greedy.scheduled_jobs[1].start_h == 1
    assert conclusion(result) == (
        "Greedy raspored ima 55,6 % manji trošak energije i 12,5 % veću emisiju CO₂, ali nije "
        "pokrenuo 1 posao (200,0 kWh), koji naivni raspored plaća. Zato ova razlika nije ušteda "
        "za isti obavljeni posao.")


def test_nezavrseni_poslovi_i_manja_iskoriscenost_solara():
    # PV = [300, 0], osnovna 100 kW, cena 0,1 €/kWh, CO₂ 100 g/kWh, limit 250 kW.
    # A: 300 kW, 2 h, prozor 0–2 → jedini početak je 0; u satu 1 mreža = 100 + 300 = 400 > 250
    #   → Greedy ga ne pokreće (300 × 2 = 600 kWh).
    # Naivni (A u 0): opterećenje [400, 400], mreža [100, 400] → 50 €, 50 kg,
    #   solar iskorišćen min(300, 400) = 300 od 300 → 100 %
    # Greedy (bez poslova): opterećenje [100, 100], mreža [0, 100] → 10 € (−80 %), 10 kg (−80 %),
    #   solar iskorišćen min(300, 100) = 100 od 300 → 33,3 % (−66,7 pp)
    inputs = make_inputs(pv=[300, 0], price=[0.1, 0.1], co2=[100, 100], base=[100, 100])
    result = simulate(inputs, [make_job("A", 300, 2, 0, 2)], 250)
    assert result.greedy.metrics.unscheduled_count == 1
    assert detailed_analysis(result)[0] == (
        "upozorenje", "Iskorišćenost solarne energije nije povećana",
        "33,3 % u odnosu na 100,0 % kod naivnog rasporeda.")
    assert conclusion(result) == (
        "Greedy raspored ima 80,0 % manji trošak energije, 80,0 % manju emisiju CO₂ i 66,7 pp "
        "manju iskorišćenost solarne energije, ali nije pokrenuo 1 posao (600,0 kWh), koji "
        "naivni raspored plaća. Zato ova razlika nije ušteda za isti obavljeni posao.")


def test_nezavrseni_poslovi_bez_promene():
    # Cena i CO₂ su 0, pa su trošak i emisija 0 kod oba rasporeda (bez PV).
    # A: 100 kW, 1 h; osnovna 100 kW, limit 150 kW → 200 > 150 → neraspoređen (100 kWh).
    inputs = make_inputs(pv=[0], price=[0], co2=[0], base=[100])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 1)], 150)
    assert conclusion(result) == (
        "Greedy raspored daje iste troškove energije i emisiju CO₂ kao naivni raspored, ali nije "
        "pokrenuo 1 posao (100,0 kWh), koji naivni raspored plaća.")


def test_stavka_o_limitu_samo_kada_naivni_probija_limit():
    # Povoljan slučaj: naivna vršna snaga je 300 kW. Sa limitom 1000 kW i tačno 300 kW
    # naivni ne probija limit (prekoračenje je tek grid > limit), pa stavke nema.
    for limit in (1000, 300):
        titles = [title for _, title, _ in detailed_analysis(povoljan_slucaj(limit))]
        assert "Naivni raspored probija limit mreže" not in titles
    # Sa limitom 250 kW naivni probija limit u 1 satu za 50 kW; Greedy (mreža [100, 0, 100])
    # ga poštuje
    items = detailed_analysis(povoljan_slucaj(250))
    assert ("upozorenje", "Naivni raspored probija limit mreže",
            "tokom 1 sata perioda, najviše za 50 kW; Greedy raspored poštuje limit.") in items


def test_osnovna_potrosnja_probija_limit():
    # PV = [0, 500, 0], osnovna 400 kW, limit 300 kW.
    # Osnovna − PV = [400, 0, 400] → limit probijen u 2 sata bez ijednog posla (upozorenje).
    # Posao A: 100 kW, 1 h, prozor 0–3 → izvodljiv samo sat 1 (400 + 100 − 500 = 0).
    # Naivni (A u 0): mreža [500, 0, 400] → 2 sata preko limita, najviše 500 − 300 = 200 kW.
    # Greedy (A u 1): mreža [400, 0, 400] → i Greedy ima 2 sata preko limita (osnovna potrošnja),
    #   pa se rečenica „Greedy raspored poštuje limit“ izostavlja.
    inputs = make_inputs(pv=[0, 500, 0], price=[0.1] * 3, co2=[100] * 3, base=[400] * 3)
    result = simulate(inputs, [make_job("A", 100, 1, 0, 3)], 300)
    assert result.warnings == ["Osnovna potrošnja sama probija limit mreže tokom 2 sata perioda."]
    items = detailed_analysis(result)
    assert ("upozorenje", "Naivni raspored probija limit mreže",
            "tokom 2 sata perioda, najviše za 200 kW.") in items
    assert items[-1] == ("upozorenje", "Upozorenje",
                         "Osnovna potrošnja sama probija limit mreže tokom 2 sata perioda.")


def test_bez_upozorenja_nema_stavke_upozorenje():
    result = povoljan_slucaj()
    assert result.warnings == []
    assert all(title != "Upozorenje" for _, title, _ in detailed_analysis(result))


# --- Kartica uštede na Izveštaju (tasks/09_izvestaj.md §9.3) ---

def test_kartica_ustede_povoljan_slucaj():
    # povoljan_slucaj: trošak 80 → 40 € (−50 %), svi poslovi pokrenuti
    assert cost_change(povoljan_slucaj()) == CostChange(
        "Ušteda u troškovima", "50,0 %", "40,00 €", "u odnosu na naivni raspored", True)


def test_kartica_ustede_nezavrseni_poslovi():
    # nezavrseni_posao: trošak 50 → 30 € (−40 %), ali Greedy nije pokrenuo posao A (OP-7):
    # bez reči „ušteda“
    assert cost_change(nezavrseni_posao()) == CostChange(
        "Promena troškova", "40,0 %", "20,00 €", "manje u odnosu na naivni raspored", True)


def test_kartica_ustede_greedy_skuplji():
    # povoljan_slucaj sa zamenjenim rasporedima: trošak 40 → 80 € (+100 %)
    result = povoljan_slucaj()
    result.naive, result.greedy = result.greedy, result.naive
    assert cost_change(result) == CostChange(
        "Promena troškova", "100,0 %", "40,00 €", "više u odnosu na naivni raspored", False)


def test_kartica_ustede_jednaki_troskovi():
    # test_bez_promene: oba rasporeda koštaju (100 + 100) kW × 1 h × 0,1 €/kWh = 20 €
    inputs = make_inputs(pv=[0], price=[0.1], co2=[100], base=[100])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 1)], 1000)
    assert cost_change(result) == CostChange(
        "Bez promene troškova", "0 %", "0,00 €", "u odnosu na naivni raspored", None)


def test_kartica_ustede_naivni_trosak_nula():
    # Osnovna 0 kW, PV = [0, 200], cena 0,1 €/kWh. Posao A: 100 kW, 1 h, prozor 0–2.
    # Raspored sa A u 0: mreža [100, 0] → 10 €; raspored sa A u 1 (solar): mreža [0, 0] → 0 €.
    # Zamenjeni rasporedi: naivni 0 €, Greedy 10 € → procenat se ne računa (00_plan.md §1.4)
    inputs = make_inputs(pv=[0, 200], price=[0.1, 0.1], co2=[100, 100], base=[0, 0])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 2)], 1000)
    result.naive, result.greedy = result.greedy, result.naive
    assert result.naive.metrics.total_cost_eur == 0
    assert cost_change(result) == CostChange(
        "Promena troškova", "—", "10,00 €", "više u odnosu na naivni raspored", False)


def test_kartica_ustede_oba_troska_nula():
    # test_nezavrseni_poslovi_bez_promene: cena 0, pa su oba troška 0 € → bez promene, „—“
    inputs = make_inputs(pv=[0], price=[0], co2=[0], base=[100])
    result = simulate(inputs, [make_job("A", 100, 1, 0, 1)], 150)
    assert cost_change(result) == CostChange(
        "Bez promene troškova", "—", "0,00 €", "u odnosu na naivni raspored", None)
