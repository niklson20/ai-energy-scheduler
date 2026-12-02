import pytest

from simulation.balance import compute_balance
from simulation.metrics import compute_metrics
from simulation.models import STATUS_SCHEDULED, STATUS_UNSCHEDULED
from simulation.schedulers import greedy_schedule, naive_schedule
from tests.helpers import make_inputs, make_job


def starts(schedule):
    return {s.job.id: s.start_h for s in schedule}


def test_naivni_pocinje_po_dolasku():
    # svaki posao počinje u svom dolazak_h i ima status „raspoređen“
    jobs = [make_job("A", 100, 2, 3, 10), make_job("B", 50, 1, 0, 5)]
    schedule = naive_schedule(jobs)
    assert starts(schedule) == {"A": 3, "B": 0}
    assert all(s.status == STATUS_SCHEDULED for s in schedule)


def test_posao_ide_u_sat_sa_solarnim_viskom():
    # osnovna 100 kW, PV [0, 0, 300], cena [0,1; 0,1; 0,2] (sat 2 je najskuplji)
    # posao A: 150 kW × 1 h, dolazak 0, rok 3
    #   s = 0: iz_mreže 100 → 250, dodatni trošak 150 × 0,1 = 15 €
    #   s = 1: isto, 15 €
    #   s = 2: iz_mreže max(0, 100 − 300) = 0 → max(0, 250 − 300) = 0, dodatni trošak 0 €
    # → Greedy bira s = 2, iako je cena tog sata najveća
    # ukupni trošak: naivni 250 × 0,1 + 100 × 0,1 + 0 = 35 €
    #               Greedy 100 × 0,1 + 100 × 0,1 + 0 = 20 €
    inputs = make_inputs(pv=[0, 0, 300], price=[0.1, 0.1, 0.2], co2=[500] * 3, base=[100] * 3)
    jobs = [make_job("A", 150, 1, 0, 3)]

    greedy = greedy_schedule(jobs, inputs, max_grid_kw=1000)
    naive = naive_schedule(jobs)
    assert starts(greedy) == {"A": 2}

    greedy_cost = compute_metrics(compute_balance(inputs, greedy, 1000), greedy).total_cost_eur
    naive_cost = compute_metrics(compute_balance(inputs, naive, 1000), naive).total_cost_eur
    assert greedy_cost == pytest.approx(20)
    assert naive_cost == pytest.approx(35)


def test_jednak_trosak_bira_raniji_pocetak():
    # osnovna 100 kW, PV 0, cena [0,2; 0,1; 0,1; 0,1]
    # posao A: 50 kW × 2 h, dolazak 0, rok 4
    #   s = 0: 50 × 0,2 + 50 × 0,1 = 15 €
    #   s = 1: 50 × 0,1 + 50 × 0,1 = 10 €
    #   s = 2: 50 × 0,1 + 50 × 0,1 = 10 €
    # → s = 1 i s = 2 imaju isti trošak, bira se raniji: s = 1
    inputs = make_inputs(pv=[0] * 4, price=[0.2, 0.1, 0.1, 0.1], co2=[500] * 4, base=[100] * 4)
    assert starts(greedy_schedule([make_job("A", 50, 2, 0, 4)], inputs, 1000)) == {"A": 1}


def test_jednak_trosak_uz_gresku_zaokruzivanja():
    # osnovna 100 kW, PV 0, cena [0,1; 0,2; 0,3; 0]
    # posao A: 1 kW × 2 h, dolazak 0, rok 4
    #   s = 0: 1 × 0,1 + 1 × 0,2 = 0,3 € (u računaru 0,30000000000000004)
    #   s = 1: 1 × 0,2 + 1 × 0,3 = 0,5 €
    #   s = 2: 1 × 0,3 + 1 × 0   = 0,3 €
    # → s = 0 i s = 2 imaju isti trošak; zbog tolerancije zaokruživanje ne menja izbor: s = 0
    inputs = make_inputs(pv=[0] * 4, price=[0.1, 0.2, 0.3, 0.0], co2=[500] * 4, base=[100] * 4)
    assert starts(greedy_schedule([make_job("A", 1, 2, 0, 4)], inputs, 1000)) == {"A": 0}


def test_posao_koji_ne_staje_ispod_limita_je_nerasporedjen():
    # osnovna 500 kW, PV 0, cena 0,1, limit 600 kW
    # posao A: 200 kW × 1 h → u svakom satu iz_mreže 700 > 600 → nema izvodljivog početka
    # posao B: 100 kW × 1 h → iz_mreže 600, što nije > 600 → izvodljiv; isti trošak svuda → s = 0
    inputs = make_inputs(pv=[0] * 3, price=[0.1] * 3, co2=[500] * 3, base=[500] * 3)
    jobs = [make_job("A", 200, 1, 0, 3), make_job("B", 100, 1, 0, 3)]
    schedule = greedy_schedule(jobs, inputs, max_grid_kw=600)

    assert schedule[0].start_h is None
    assert schedule[0].status == STATUS_UNSCHEDULED
    assert schedule[1].start_h == 0
    assert schedule[1].status == STATUS_SCHEDULED
    balance = compute_balance(inputs, schedule, 600)
    assert compute_metrics(balance, schedule).unscheduled_count == 1


def test_osnovna_potrosnja_iznad_limita_zatvara_sat():
    # osnovna [900, 500], PV 0, cena [0; 0,5], limit 800 kW
    # posao A: 100 kW × 1 h, dolazak 0, rok 2
    #   s = 0: iz_mreže 1000 > 800 → neizvodljiv, iako je sat besplatan
    #   s = 1: iz_mreže 600 ≤ 800, trošak 100 × 0,5 = 50 € → s = 1
    inputs = make_inputs(pv=[0, 0], price=[0.0, 0.5], co2=[500] * 2, base=[900, 500])
    assert starts(greedy_schedule([make_job("A", 100, 1, 0, 2)], inputs, 800)) == {"A": 1}


def test_edf_raniji_rok_dobija_termin_prvi():
    # osnovna 100 kW, PV 0, cena [0,3; 0,1; 0,2], limit 300 kW → u satu radi najviše jedan posao
    # A: 150 kW × 1 h, dolazak 0, rok 3 (zadat prvi u ulazu)
    # B: 150 kW × 1 h, dolazak 0, rok 2 (raniji rok → obrađuje se prvi)
    #   B: s = 0: 150 × 0,3 = 45 €, s = 1: 150 × 0,1 = 15 € → s = 1
    #   A: s = 0: 45 €, s = 1: 100 + 150 + 150 = 400 > 300 neizvodljiv,
    #      s = 2: 150 × 0,2 = 30 € → s = 2
    # (da se poslovi obrađuju redom iz ulaza, A bi uzeo sat 1, a B sat 0)
    inputs = make_inputs(pv=[0] * 3, price=[0.3, 0.1, 0.2], co2=[500] * 3, base=[100] * 3)
    jobs = [make_job("A", 150, 1, 0, 3), make_job("B", 150, 1, 0, 2)]
    schedule = greedy_schedule(jobs, inputs, max_grid_kw=300)

    assert starts(schedule) == {"A": 2, "B": 1}
    assert [s.job.id for s in schedule] == ["A", "B"]  # originalni redosled


def test_isti_rok_veca_energija_prva():
    # osnovna 100 kW, PV 0, cena [0,3; 0,1], limit 300 kW, oba posla imaju rok 2
    # A: 100 kW × 1 h (100 kWh), B: 200 kW × 1 h (200 kWh) → B se obrađuje prvi
    #   B: s = 0: 200 × 0,3 = 60 €, s = 1: 200 × 0,1 = 20 € → s = 1
    #   A: s = 0: 100 × 0,3 = 30 €, s = 1: 100 + 200 + 100 = 400 > 300 neizvodljiv → s = 0
    inputs = make_inputs(pv=[0] * 2, price=[0.3, 0.1], co2=[500] * 2, base=[100] * 2)
    jobs = [make_job("A", 100, 1, 0, 2), make_job("B", 200, 1, 0, 2)]
    assert starts(greedy_schedule(jobs, inputs, 300)) == {"A": 0, "B": 1}


def test_isti_rok_i_energija_manji_id_prvi():
    # isti ulaz kao gore, oba posla 150 kW × 1 h, rok 2; B je zadat prvi
    #   A (manji id) se obrađuje prvi: s = 0: 45 €, s = 1: 15 € → s = 1
    #   B: s = 1: 100 + 150 + 150 = 400 > 300 neizvodljiv → s = 0
    inputs = make_inputs(pv=[0] * 2, price=[0.3, 0.1], co2=[500] * 2, base=[100] * 2)
    jobs = [make_job("B", 150, 1, 0, 2), make_job("A", 150, 1, 0, 2)]
    assert starts(greedy_schedule(jobs, inputs, 300)) == {"A": 1, "B": 0}


def test_greedy_ne_probija_limit_a_naivni_moze():
    # osnovna 400 kW, PV 0, cena [0,1; 0,1; 0,2; 0,2], limit 800 kW
    # A i B: 300 kW × 1 h, dolazak 0, rok 4 (isti rok i energija → A pa B)
    # naivni: oba u satu 0 → iz_mreže [1000, 400, 400, 400], prekoračenje 1 h, višak 200 kW
    # Greedy:
    #   A: s = 0 i s = 1 po 30 €, s = 2 i s = 3 po 60 € → raniji: s = 0
    #   B: s = 0: 400 + 300 + 300 = 1000 > 800 neizvodljiv, s = 1: 30 € → s = 1
    #   iz_mreže [700, 700, 400, 400], nijedan sat iznad 800 kW
    inputs = make_inputs(pv=[0] * 4, price=[0.1, 0.1, 0.2, 0.2], co2=[500] * 4, base=[400] * 4)
    jobs = [make_job("A", 300, 1, 0, 4), make_job("B", 300, 1, 0, 4)]

    naive = naive_schedule(jobs)
    naive_metrics = compute_metrics(compute_balance(inputs, naive, 800), naive)
    assert naive_metrics.limit_exceeded_hours == 1
    assert naive_metrics.max_limit_excess_kw == 200

    greedy = greedy_schedule(jobs, inputs, max_grid_kw=800)
    assert starts(greedy) == {"A": 0, "B": 1}
    balance = compute_balance(inputs, greedy, 800)
    assert balance.grid_kw == [700, 700, 400, 400]
    assert not any(balance.limit_exceeded)
    assert compute_metrics(balance, greedy).limit_exceeded_hours == 0


def test_limit_se_proverava_u_svakom_satu_izvrsavanja():
    # osnovna [100, 100, 500, 100], PV 0, cena [0,3; 0,1; 0,1; 0,2], limit 600 kW
    # posao A: 200 kW × 2 h, dolazak 0, rok 4 → dozvoljeni počeci 0, 1, 2
    #   s = 0: iz_mreže [300, 300] ≤ 600, trošak 200 × 0,3 + 200 × 0,1 = 80 €
    #   s = 1: prvi sat 300 ≤ 600, ali drugi sat 500 + 200 = 700 > 600 → neizvodljiv
    #          (bio bi najjeftiniji: 200 × 0,1 + 200 × 0,1 = 40 €)
    #   s = 2: prvi sat 700 > 600 → neizvodljiv
    # → s = 0; iz_mreže [300, 300, 500, 100], nijedan sat iznad 600 kW
    inputs = make_inputs(pv=[0] * 4, price=[0.3, 0.1, 0.1, 0.2], co2=[500] * 4,
                         base=[100, 100, 500, 100])
    schedule = greedy_schedule([make_job("A", 200, 2, 0, 4)], inputs, max_grid_kw=600)

    assert starts(schedule) == {"A": 0}
    balance = compute_balance(inputs, schedule, 600)
    assert balance.grid_kw == [300, 300, 500, 100]
    assert not any(balance.limit_exceeded)


def test_rasporedjeni_poslovi_su_u_prozoru():
    # osnovna 100 kW, PV 0, cena [0,01; 0,3; 0,2; 0,25; 0,3; 0,01] (sati 0 i 5 su najjeftiniji)
    # A: 100 kW × 2 h, dolazak 1, rok 5 → dozvoljeni počeci 1, 2, 3
    #   s = 1: 100 × (0,3 + 0,2) = 50 €, s = 2: 100 × (0,2 + 0,25) = 45 €,
    #   s = 3: 100 × (0,25 + 0,3) = 55 € → s = 2
    # B: 50 kW × 1 h, dolazak 3, rok 4 → jedini dozvoljen početak s = 3
    # C: 80 kW × 1 h, dolazak 0, rok 6 → s = 0 i s = 5 po 80 × 0,01 = 0,8 €, raniji: s = 0
    inputs = make_inputs(pv=[0] * 6, price=[0.01, 0.3, 0.2, 0.25, 0.3, 0.01], co2=[500] * 6,
                         base=[100] * 6)
    jobs = [make_job("A", 100, 2, 1, 5), make_job("B", 50, 1, 3, 4), make_job("C", 80, 1, 0, 6)]
    greedy = greedy_schedule(jobs, inputs, max_grid_kw=1000)
    assert starts(greedy) == {"A": 2, "B": 3, "C": 0}

    for schedule in (greedy, naive_schedule(jobs)):
        for s in schedule:
            assert s.job.dolazak_h <= s.start_h
            assert s.start_h + s.job.trajanje_h <= s.job.rok_h


def test_isti_ulaz_daje_isti_izlaz():
    # PV i cene sa više mogućih termina; dva pokretanja nad istim ulazom moraju dati isti raspored,
    # a ulazni podaci se ne smeju promeniti (Greedy radi nad kopijom opterećenja)
    inputs = make_inputs(pv=[0, 200, 400, 100, 0], price=[0.2, 0.1, 0.1, 0.15, 0.3],
                         co2=[500] * 5, base=[300] * 5)
    jobs = [make_job("A", 150, 2, 0, 5), make_job("B", 200, 1, 1, 4), make_job("C", 150, 2, 0, 5)]
    base_before = list(inputs.base_load_kw)

    first = greedy_schedule(jobs, inputs, max_grid_kw=500)
    second = greedy_schedule(jobs, inputs, max_grid_kw=500)
    assert first == second
    assert inputs.base_load_kw == base_before
    # redosled poslova u ulazu ne menja dodeljene termine (EDF ključ sa id-om je potpun redosled)
    assert starts(greedy_schedule(list(reversed(jobs)), inputs, 500)) == starts(first)
