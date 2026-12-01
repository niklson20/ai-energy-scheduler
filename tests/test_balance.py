import pytest

from simulation.balance import compute_balance
from simulation.metrics import compute_metrics
from tests.helpers import make_inputs, scheduled


def test_pv_veci_od_opterecenja_visak_se_gubi():
    # osnovna [100, 100, 100], posao 150 kW × 2 h od sata 0
    #   opterećenje = [250, 250, 100]
    # PV = [300, 50, 0]
    #   solar_iskorišćen = min(PV, opt.) = [250, 50, 0]   (u satu 0 višak 50 kW se gubi)
    #   iz_mreže = max(0, opt. − PV)     = [0, 200, 100]
    #   trošak = [0 × 0,1; 200 × 0,2; 100 × 0,3] = [0, 40, 30]  → Σ 70 €
    #   CO₂    = [0 × 500; 200 × 400; 100 × 300] = [0, 80.000, 30.000] g → 110 kg
    #   iskorišćenost = (250 + 50 + 0) / (300 + 50 + 0) × 100 = 300 / 350 × 100 = 85,714… %
    inputs = make_inputs(pv=[300, 50, 0], price=[0.1, 0.2, 0.3], co2=[500, 400, 300],
                         base=[100, 100, 100])
    jobs = [scheduled("A", 150, 2, 0)]
    balance = compute_balance(inputs, jobs, max_grid_kw=1000)

    assert balance.load_kw == [250, 250, 100]
    assert balance.solar_used_kw == [250, 50, 0]
    assert balance.grid_kw == [0, 200, 100]
    assert balance.cost_eur == pytest.approx([0, 40, 30])
    assert balance.co2_g == pytest.approx([0, 80_000, 30_000])

    metrics = compute_metrics(balance, jobs)
    assert metrics.total_cost_eur == pytest.approx(70)
    assert metrics.total_co2_kg == pytest.approx(110)
    assert metrics.solar_utilization_pct == pytest.approx(300 / 350 * 100)
    assert metrics.solar_utilization_pct < 100


def test_bez_pv_mreza_jednaka_opterecenju():
    # osnovna [200, 300, 400], posao 100 kW × 1 h u satu 1 → opterećenje [200, 400, 400]
    # PV = 0 → iz_mreže = opterećenje = [200, 400, 400]
    #   trošak = [200 × 0,1; 400 × 0,05; 400 × 0,2] = [20, 20, 80] → Σ 120 €
    #   CO₂    = [200 × 500; 400 × 600; 400 × 400] = [100.000, 240.000, 160.000] g → 500 kg
    #   vršna snaga iz mreže = 400 kW
    inputs = make_inputs(pv=[0, 0, 0], price=[0.1, 0.05, 0.2], co2=[500, 600, 400],
                         base=[200, 300, 400])
    jobs = [scheduled("A", 100, 1, 1)]
    balance = compute_balance(inputs, jobs, max_grid_kw=1000)

    assert balance.grid_kw == balance.load_kw == [200, 400, 400]
    assert balance.solar_used_kw == [0, 0, 0]
    assert balance.cost_eur == pytest.approx([20, 20, 80])
    assert balance.co2_g == pytest.approx([100_000, 240_000, 160_000])

    metrics = compute_metrics(balance, jobs)
    assert metrics.total_cost_eur == pytest.approx(120)
    assert metrics.total_co2_kg == pytest.approx(500)
    assert metrics.peak_grid_kw == 400


def test_prekoracenje_limita():
    # osnovna 500 kW u sva 4 sata, PV = 0, posao 300 kW × 2 h od sata 1
    #   iz_mreže = [500, 800, 800, 500]
    # limit 700 kW → prekoračenje u satima 1 i 2 (800 > 700), najveći višak 800 − 700 = 100 kW
    inputs = make_inputs(pv=[0] * 4, price=[0.1] * 4, co2=[500] * 4, base=[500] * 4)
    jobs = [scheduled("A", 300, 2, 1)]
    balance = compute_balance(inputs, jobs, max_grid_kw=700)

    assert balance.grid_kw == [500, 800, 800, 500]
    assert balance.limit_exceeded == [False, True, True, False]
    metrics = compute_metrics(balance, jobs)
    assert metrics.peak_grid_kw == 800
    assert metrics.limit_exceeded_hours == 2
    assert metrics.max_limit_excess_kw == 100


def test_mreza_tacno_na_limitu_nije_prekoracenje():
    # iste vrednosti kao gore, limit 800 kW: 800 > 800 nije tačno → nema prekoračenja
    inputs = make_inputs(pv=[0] * 4, price=[0.1] * 4, co2=[500] * 4, base=[500] * 4)
    jobs = [scheduled("A", 300, 2, 1)]
    balance = compute_balance(inputs, jobs, max_grid_kw=800)

    assert balance.limit_exceeded == [False, False, False, False]
    metrics = compute_metrics(balance, jobs)
    assert metrics.limit_exceeded_hours == 0
    assert metrics.max_limit_excess_kw == 0


def test_poslovi_se_sabiraju_a_nerasporedjen_ne_trosi():
    # osnovna 100 kW; A 50 kW × 2 h od sata 0, B 30 kW × 2 h od sata 1, C nije raspoređen
    #   opterećenje = [100 + 50, 100 + 50 + 30, 100 + 30] = [150, 180, 130]
    inputs = make_inputs(pv=[0] * 3, price=[0.1] * 3, co2=[500] * 3, base=[100] * 3)
    jobs = [scheduled("A", 50, 2, 0), scheduled("B", 30, 2, 1), scheduled("C", 999, 1, None)]
    balance = compute_balance(inputs, jobs, max_grid_kw=1000)

    assert balance.load_kw == [150, 180, 130]
    assert compute_metrics(balance, jobs).unscheduled_count == 1


def test_sat_sa_cenom_nula():
    # PV = 0, osnovna [300, 300, 300], cena [0, 0,1, 0]
    #   trošak = [300 × 0; 300 × 0,1; 300 × 0] = [0, 30, 0] → Σ 30 €
    #   cena 0 ne utiče na CO₂: [300 × 400] × 3 = 360.000 g → 360 kg
    inputs = make_inputs(pv=[0] * 3, price=[0.0, 0.1, 0.0], co2=[400] * 3, base=[300] * 3)
    balance = compute_balance(inputs, [], max_grid_kw=1000)

    assert balance.cost_eur == pytest.approx([0, 30, 0])
    metrics = compute_metrics(balance, [])
    assert metrics.total_cost_eur == pytest.approx(30)
    assert metrics.total_co2_kg == pytest.approx(360)


def test_posao_van_perioda_javlja_gresku():
    # period od 3 sata, posao 2 h od sata 2 radio bi u satima 2 i 3 → sat 3 ne postoji
    inputs = make_inputs(pv=[0] * 3, price=[0.1] * 3, co2=[500] * 3, base=[100] * 3)
    with pytest.raises(ValueError, match="izlazi van perioda od 3 sati"):
        compute_balance(inputs, [scheduled("A", 50, 2, 2)], max_grid_kw=1000)
