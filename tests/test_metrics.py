import pytest

from simulation.balance import compute_balance
from simulation.metrics import compare, compute_metrics
from simulation.models import Metrics
from tests.helpers import make_inputs, scheduled


def metrics(cost=100.0, solar=50.0, co2=200.0, peak=800.0, unscheduled=0):
    return Metrics(cost, solar, co2, peak, unscheduled, limit_exceeded_hours=0,
                   max_limit_excess_kw=0.0)


def test_bez_pv_iskoriscenost_je_none():
    # Σ PV = 0 + 0 + 0 = 0 → iskorišćenost se ne može izračunati (prikaz „—“)
    inputs = make_inputs(pv=[0, 0, 0], price=[0.1] * 3, co2=[500] * 3, base=[100] * 3)
    balance = compute_balance(inputs, [], max_grid_kw=1000)
    assert compute_metrics(balance, []).solar_utilization_pct is None


def test_ceo_pv_iskoriscen():
    # osnovna 400 kW, PV [100, 300, 200] < opterećenje → solar_iskorišćen = PV
    #   iskorišćenost = 600 / 600 × 100 = 100 %
    #   iz_mreže = [300, 100, 200] → vršna snaga 300 kW
    inputs = make_inputs(pv=[100, 300, 200], price=[0.1] * 3, co2=[500] * 3, base=[400] * 3)
    balance = compute_balance(inputs, [], max_grid_kw=1000)
    m = compute_metrics(balance, [])
    assert m.solar_utilization_pct == pytest.approx(100)
    assert m.peak_grid_kw == 300


def test_nerasporedjeni_se_broje_po_statusu():
    # 3 posla, od kojih 2 nemaju termin → 2 nezavršena
    inputs = make_inputs(pv=[0] * 3, price=[0.1] * 3, co2=[500] * 3, base=[100] * 3)
    jobs = [scheduled("A", 50, 1, 0), scheduled("B", 50, 1, None), scheduled("C", 50, 1, None)]
    balance = compute_balance(inputs, jobs, max_grid_kw=1000)
    assert compute_metrics(balance, jobs).unscheduled_count == 2


def test_compare_vece_iskoriscenje_solara_je_povoljno():
    # naivni 60 %, greedy 80 % → razlika +20 pp, bez procentualne razlike, povoljno
    result = compare(metrics(solar=60.0), metrics(solar=80.0))["solar_utilization_pct"]
    assert result.difference == pytest.approx(20)
    assert result.difference_pct is None
    assert result.favorable is True


def test_compare_manje_iskoriscenje_solara_je_nepovoljno():
    # naivni 80 %, greedy 60 % → razlika −20 pp, nepovoljno (manje nije uvek bolje)
    result = compare(metrics(solar=80.0), metrics(solar=60.0))["solar_utilization_pct"]
    assert result.difference == pytest.approx(-20)
    assert result.favorable is False


def test_compare_manji_trosak_je_povoljan():
    # trošak 100 € → 80 €: razlika −20 €, (80 − 100) / 100 × 100 = −20 %, povoljno
    # vršna snaga 800 → 900 kW: +100 kW, +12,5 %, nepovoljno
    result = compare(metrics(cost=100.0, peak=800.0), metrics(cost=80.0, peak=900.0))
    assert result["total_cost_eur"].difference == pytest.approx(-20)
    assert result["total_cost_eur"].difference_pct == pytest.approx(-20)
    assert result["total_cost_eur"].favorable is True
    assert result["peak_grid_kw"].difference == pytest.approx(100)
    assert result["peak_grid_kw"].difference_pct == pytest.approx(12.5)
    assert result["peak_grid_kw"].favorable is False


def test_compare_manja_emisija_je_povoljna():
    # CO₂ 200 kg → 150 kg: razlika −50 kg, (150 − 200) / 200 × 100 = −25 %, povoljno
    result = compare(metrics(co2=200.0), metrics(co2=150.0))["total_co2_kg"]
    assert result.difference == pytest.approx(-50)
    assert result.difference_pct == pytest.approx(-25)
    assert result.favorable is True


def test_compare_bez_promene():
    # sve vrednosti iste → razlika 0, promena nije ni povoljna ni nepovoljna
    result = compare(metrics(), metrics())
    for name in ("total_cost_eur", "solar_utilization_pct", "total_co2_kg", "peak_grid_kw",
                 "unscheduled_count"):
        assert result[name].difference == 0
        assert result[name].favorable is None


def test_compare_nulta_osnovica_nema_procenta():
    # naivni trošak 0 € (npr. sve cene 0), greedy 5 € → +5 €, procenat se ne računa, nepovoljno
    # nezavršeni 0 → 2: +2, procenat se ne računa, nepovoljno
    result = compare(metrics(cost=0.0, unscheduled=0), metrics(cost=5.0, unscheduled=2))
    assert result["total_cost_eur"].difference == pytest.approx(5)
    assert result["total_cost_eur"].difference_pct is None
    assert result["total_cost_eur"].favorable is False
    assert result["unscheduled_count"].difference == 2
    assert result["unscheduled_count"].difference_pct is None
    assert result["unscheduled_count"].favorable is False


def test_compare_iskoriscenost_none():
    # bez PV kod oba rasporeda → nema razlike ni oznake
    result = compare(metrics(solar=None), metrics(solar=None))["solar_utilization_pct"]
    assert result.difference is None
    assert result.difference_pct is None
    assert result.favorable is None


def test_compare_obuhvata_samo_pet_pokazatelja():
    assert set(compare(metrics(), metrics())) == {
        "total_cost_eur", "solar_utilization_pct", "total_co2_kg", "peak_grid_kw",
        "unscheduled_count"}
