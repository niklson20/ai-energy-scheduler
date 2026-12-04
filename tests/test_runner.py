"""run_simulation, scenariji i kopije poslova za više dana (tasks/04_scenariji_i_runner.md)."""

import copy
from dataclasses import replace
from datetime import date

import pytest

import simulation.runner as runner
from simulation.conclusions import detailed_analysis
from simulation.data_loader import validate_job
from simulation.models import Job, SimulationParams
from simulation.runner import base_load_warnings, format_report, run_simulation
from simulation.scenarios import (DEFAULT_MAX_GRID_KW, DEFAULT_PV_INSTALLED_KW, SCENARIOS,
                                  get_scenario, jobs_for_period)
from tests.helpers import make_inputs


def scenario_params(scenario_id, **changes):
    scenario = get_scenario(scenario_id)
    params = SimulationParams(scenario["datum_od"], scenario["datum_do"], DEFAULT_MAX_GRID_KW,
                              DEFAULT_PV_INSTALLED_KW, scenario_id, scenario["jobs"])
    return replace(params, **changes)


# --- Scenariji ---

def test_scenariji_iz_plana():
    # 00_plan.md §1.6 (nazivi i opisi), data/README.md §6 (datumi), §5 (broj poslova)
    expected = {
        "visok_solar": ("Dan sa visokim solarnim prinosom",
                        "Visoka dostupnost solarne energije, povoljan za optimizaciju troškova.",
                        date(2023, 6, 13), 25),
        "nizak_solar": ("Dan sa smanjenim solarnim prinosom",
                        "Niži solarni prinos zbog oblačnosti, veći oslonac na mrežu.",
                        date(2023, 6, 15), 25),
        "mnogo_poslova": ("Povećan broj poslova i kratki rokovi",
                          "Veće opterećenje i stroži rokovi, test performansi raspoređivanja.",
                          date(2023, 6, 9), 50),
    }
    assert list(SCENARIOS) == list(expected)
    for scenario_id, (naziv, opis, day, job_count) in expected.items():
        scenario = get_scenario(scenario_id)
        assert (scenario["naziv"], scenario["opis"]) == (naziv, opis)
        assert scenario["datum_od"] == scenario["datum_do"] == day
        assert len(scenario["jobs"]) == job_count
    # OP-6: isti limit mreže i PV snaga za sva tri scenarija
    assert (DEFAULT_MAX_GRID_KW, DEFAULT_PV_INSTALLED_KW) == (1000, 1500)


def test_nepoznat_scenario():
    with pytest.raises(ValueError, match="Nepoznat scenario: nema"):
        get_scenario("nema")


@pytest.mark.parametrize("scenario_id", list(SCENARIOS))
def test_svaki_scenario_se_izvrsava(scenario_id):
    params = scenario_params(scenario_id)
    result = run_simulation(params)
    assert len(result.inputs.timestamps) == 24
    for schedule in (result.naive, result.greedy):
        assert [s.job for s in schedule.scheduled_jobs] == params.jobs
    # Greedy nikada ne probija limit (osnovna potrošnja 400–580 kW je ispod 1000 kW)
    assert result.greedy.metrics.limit_exceeded_hours == 0
    assert result.warnings == []
    # CLI ispis sadrži sve delove (tasks/04 §4.4)
    report = format_report(result)
    for part in ("POKAZATELJI", "POSLOVI", "DETALJNA ANALIZA", "ZAKLJUČAK", "UPOZORENJA"):
        assert part in report
    # naivni uvek ima 0 nezavršenih poslova → promena se ne računa, „—“ (00_plan.md §1.4)
    unfinished_row = next(line for line in report.splitlines()
                          if line.startswith("Nezavršeni poslovi"))
    assert unfinished_row.endswith("—")


# --- run_simulation ---

def test_naivni_i_greedy_koriste_iste_ulaze(monkeypatch):
    # compute_balance se poziva za oba rasporeda; beleže se ulazi koje dobija
    seen = []
    original = runner.compute_balance

    def spy(inputs, scheduled_jobs, max_grid_kw):
        seen.append(inputs)
        return original(inputs, scheduled_jobs, max_grid_kw)

    monkeypatch.setattr(runner, "compute_balance", spy)
    result = run_simulation(scenario_params("visok_solar"))
    assert len(seen) == 2
    assert seen[0] is seen[1] is result.inputs
    assert result.naive.balance.pv_kw == result.greedy.balance.pv_kw == result.inputs.pv_kw


def test_ne_menja_ulazne_parametre():
    params = scenario_params("visok_solar")
    before = copy.deepcopy(params)
    result = run_simulation(params)
    assert params == before
    # rezultat ima svoju kopiju, pa kasnija izmena parametara u UI-ju ne menja rezultat
    assert result.params == params and result.params is not params
    params.jobs.clear()
    assert len(result.params.jobs) == 25


def test_negativna_snaga_posla():
    params = scenario_params("visok_solar")
    params.jobs[0] = replace(params.jobs[0], snaga_kw=-50)
    with pytest.raises(ValueError, match="AI-001: snaga mora biti > 0"):
        run_simulation(params)


def test_prazan_naziv_posla():
    # naziv je obavezan (tasks/07 §7.4): važi i za run_simulation, ne samo za load_jobs
    params = scenario_params("visok_solar")
    params.jobs[0] = replace(params.jobs[0], naziv="")
    with pytest.raises(ValueError, match="AI-001: naziv ne sme biti prazan"):
        run_simulation(params)


@pytest.mark.parametrize("field, value, message", [
    # Polje za broj u UI-ju vraća float; sati moraju biti celi brojevi (korak je 1 sat),
    # a snaga konačan broj. Greška je ValueError na srpskom, a ne TypeError iz algoritma.
    ("rok_h", 24.0, "AI-001: rok mora biti ceo broj (dobijeno '24,0')"),
    ("trajanje_h", 1.5, "AI-001: trajanje mora biti ceo broj (dobijeno '1,5')"),
    ("dolazak_h", 0.5, "AI-001: dolazak mora biti ceo broj (dobijeno '0,5')"),
    ("snaga_kw", float("inf"), "AI-001: snaga mora biti broj (dobijeno 'inf')"),
    ("snaga_kw", float("nan"), "AI-001: snaga mora biti broj (dobijeno 'nan')"),
])
def test_neispravan_broj_u_poslu(field, value, message):
    params = scenario_params("visok_solar")
    params.jobs[0] = replace(params.jobs[0], **{field: value})
    with pytest.raises(ValueError) as error:
        run_simulation(params)
    assert f"- {message}" in str(error.value).splitlines()


def test_neispravan_limit_mreze():
    for limit in (0, -100, float("nan")):
        with pytest.raises(ValueError, match="Maksimalna snaga iz mreže mora biti broj > 0 kW"):
            run_simulation(scenario_params("visok_solar", max_grid_kw=limit))


def test_negativna_pv_snaga():
    with pytest.raises(ValueError, match="Instalisana solarna snaga"):
        run_simulation(scenario_params("visok_solar", pv_installed_kw=-1.0))


def test_ponovljen_id():
    params = scenario_params("visok_solar")
    params.jobs.append(params.jobs[0])
    with pytest.raises(ValueError, match=r"id poslova nisu jedinstveni \(AI-001\)"):
        run_simulation(params)


def test_period_van_podataka_datumi_dd_mm_gggg():
    # Podaci postoje samo za 2023; 1. 1. 2023. je pre prvog dana podataka
    params = scenario_params("visok_solar", datum_od=date(2023, 1, 1), datum_do=date(2023, 1, 1))
    with pytest.raises(ValueError) as error:
        run_simulation(params)
    message = str(error.value)
    assert "Period 01.01.2023 – 01.01.2023 je van dostupnih podataka" in message
    assert ". 1. 2023." not in message  # stari format „2. 1. 2023.“ više se ne koristi


def test_period_obrnut_datumi_dd_mm_gggg():
    params = scenario_params("visok_solar", datum_od=date(2023, 6, 14), datum_do=date(2023, 6, 13))
    with pytest.raises(ValueError, match=r"Početni datum \(14\.06\.2023\) je posle krajnjeg "
                                         r"datuma \(13\.06\.2023\)"):
        run_simulation(params)


def test_rok_posle_kraja_perioda_od_23_sata():
    # run_simulation radi sa rednim brojevima sati: rok 24 u periodu od 23 sata (26. 3. 2023) je
    # posle kraja perioda i daje grešku, a posao se ne menja. Poslove scenarija za takav dan
    # prilagođava jobs_for_period (test_scenariji_rade_na_danima_promene_vremena).
    params = scenario_params("visok_solar", datum_od=date(2023, 3, 26), datum_do=date(2023, 3, 26))
    with pytest.raises(ValueError) as error:
        run_simulation(params)
    message = str(error.value)
    assert "26.03.2023 – 26.03.2023 (23 sata)" in message
    assert "- AI-003: rok mora biti ≤ 23" in message
    assert "AI-001:" not in message  # AI-001 (rok 12) je ispravan
    assert params.jobs[2].rok_h == 24  # posao nije izmenjen


def test_limit_nizi_od_osnovne_potrosnje_daje_upozorenje():
    # Osnovna potrošnja je 400–580 kW; noću nema PV, pa sa limitom 300 kW osnovna potrošnja
    # sama probija limit (upozorenje, ne greška)
    result = run_simulation(scenario_params("visok_solar", max_grid_kw=300))
    assert len(result.warnings) == 1
    assert result.warnings[0].startswith("Osnovna potrošnja sama probija limit mreže tokom ")
    assert ("upozorenje", "Upozorenje", result.warnings[0]) in detailed_analysis(result)


def test_upozorenje_o_osnovnoj_potrosnji_na_granici_limita():
    # Prekoračenje je tek grid > limit (faza 02). Osnovna − PV = [300, 300]:
    # sa limitom 300 kW nema upozorenja, sa 299 kW limit je probijen u oba sata.
    inputs = make_inputs(pv=[0, 100], price=[0.1, 0.1], co2=[100, 100], base=[300, 400])
    assert base_load_warnings(inputs, 300) == []
    assert base_load_warnings(inputs, 299) == ["Osnovna potrošnja sama probija limit mreže tokom 2 sata perioda."]


def test_dva_dana_osnovni_skup():
    # OP-4: 13.06.–14.06.2023 sa osnovnim skupom → 2 × 25 = 50 poslova, 48 sati
    daily = get_scenario("visok_solar")["jobs"]
    jobs = jobs_for_period(daily, date(2023, 6, 13), date(2023, 6, 14))
    result = run_simulation(scenario_params("visok_solar", datum_do=date(2023, 6, 14), jobs=jobs))
    assert len(result.inputs.timestamps) == 48
    assert len(result.naive.scheduled_jobs) == len(result.greedy.scheduled_jobs) == 50


# --- Kopije poslova za više dana (OP-4) ---

def test_kopije_za_dva_dana():
    # AI-001 (dolazak 3, rok 12) → 13.06. sati 3–12 i 14.06. sati 24 + 3 = 27 do 24 + 12 = 36
    daily = get_scenario("visok_solar")["jobs"]
    jobs = jobs_for_period(daily, date(2023, 6, 13), date(2023, 6, 14))
    assert len(jobs) == 50
    assert jobs[0] == daily[0]
    assert jobs[25] == replace(daily[0], id="AI-001-2", dolazak_h=27, rok_h=36)
    assert len({job.id for job in jobs}) == 50
    assert daily[0].id == "AI-001" and daily[0].dolazak_h == 3  # dnevni skup nije izmenjen


@pytest.mark.parametrize("od, do, first, second", [
    # dolazak 03:00 i rok 12:00 su vreme na satu; drugi dan počinje posle svih sati prvog dana
    (date(2023, 3, 26), date(2023, 3, 27), (2, 11), (23 + 3, 23 + 12)),   # 26. 3.: nema 02:00
    (date(2023, 10, 29), date(2023, 10, 30), (4, 13), (25 + 3, 25 + 12)),  # 29. 10.: 02:00 dvaput
])
def test_kopije_preko_promene_vremena(od, do, first, second):
    daily = [Job("A", "Posao A", "batch", 100, 1, 3, 12)]
    jobs = jobs_for_period(daily, od, do)
    assert [(j.id, j.dolazak_h, j.rok_h) for j in jobs] == [("A", *first), ("A-2", *second)]


def test_kopije_kada_je_dan_od_23_sata_poslednji():
    # 25.–26. 3. 2023: 24 + 23 = 47 sati. Rok 24 (ponoć) kopije za 26. 3. je kraj perioda (47).
    daily = [Job("A", "Posao A", "batch", 100, 1, 20, 24)]
    jobs = jobs_for_period(daily, date(2023, 3, 25), date(2023, 3, 26))
    assert (jobs[1].dolazak_h, jobs[1].rok_h) == (24 + 19, 47)  # 26. 3. 20:00 – 27. 3. 00:00
    assert validate_job(jobs[1], 47) == []


@pytest.mark.parametrize("day, expected", [
    # (dolazak, rok) za vreme na satu 02:00, 03:00 i ponoć (24)
    (date(2023, 6, 13), [(2, 3), (3, 24)]),    # običan dan: bez promene
    (date(2023, 3, 26), [(2, 3), (2, 23)]),    # 02:00 ne postoji → 03:00; ponoć je 23
    (date(2023, 10, 29), [(2, 4), (4, 25)]),   # prvo 02:00; 03:00 je 4; ponoć je 25
])
def test_vreme_na_satu_u_dan_promene_vremena(day, expected):
    daily = [Job("A", "Posao A", "batch", 100, 1, 2, 3), Job("B", "Posao B", "batch", 100, 1, 3, 24)]
    jobs = jobs_for_period(daily, day, day)
    assert [(j.dolazak_h, j.rok_h) for j in jobs] == expected


def test_posao_bez_dovoljno_vremena_se_uklapa_u_dan_od_23_sata():
    # mnogo_poslova na 26. 3. 2023 (nema 02:00): AI-024 (02:00–03:00, 1 h) i AI-032 (02:00–06:00,
    # 4 h) imaju prozor kraći od trajanja, pa se rok produžava za nestali sat: 03:00–04:00 i
    # 03:00–07:00 (redni brojevi 2–3 i 2–6). Posao koji bi prešao ponoć pomera dolazak ranije.
    daily = get_scenario("mnogo_poslova")["jobs"]
    jobs = {j.id: j for j in jobs_for_period(daily, date(2023, 3, 26), date(2023, 3, 26))}
    assert (jobs["AI-024"].dolazak_h, jobs["AI-024"].rok_h) == (2, 3)
    assert (jobs["AI-032"].dolazak_h, jobs["AI-032"].rok_h) == (2, 6)
    # C: 02:00–03:00, 2 h → 03:00–05:00; D: 02:00–24:00, 22 h → rok ostaje ponoć (23), dolazak 1
    late = [Job("C", "Posao C", "batch", 100, 2, 2, 3), Job("D", "Posao D", "batch", 100, 22, 2, 24)]
    assert [(j.dolazak_h, j.rok_h) for j in jobs_for_period(late, date(2023, 3, 26),
                                                             date(2023, 3, 26))] == [(2, 4), (1, 23)]


@pytest.mark.parametrize("od, do", [
    (date(2023, 3, 26), date(2023, 3, 26)), (date(2023, 10, 29), date(2023, 10, 29)),
    (date(2023, 3, 25), date(2023, 3, 27)), (date(2023, 10, 28), date(2023, 10, 30)),
])
@pytest.mark.parametrize("scenario_id", list(SCENARIOS))
def test_scenariji_rade_na_danima_promene_vremena(scenario_id, od, do):
    jobs = jobs_for_period(get_scenario(scenario_id)["jobs"], od, do)
    result = run_simulation(scenario_params(scenario_id, datum_od=od, datum_do=do, jobs=jobs))
    assert len(result.greedy.scheduled_jobs) == len(jobs)


# --- validate_job ---

def test_validate_job_ispravan_posao():
    assert validate_job(Job("A", "Posao A", "batch", 100, 2, 0, 24), 24) == []


def test_validate_job_iste_poruke_kao_load_jobs():
    # Iste poruke kao u tests/test_data_loader.py::test_neispravni_poslovi
    job = Job("X", "Posao X", "obuka", 0, 0, -1, 30)
    assert validate_job(job, 24) == [
        "X: tip nije trening/batch/evaluacija",
        "X: snaga mora biti > 0",
        "X: trajanje mora biti ≥ 1",
        "X: dolazak mora biti ≥ 0",
        "X: rok mora biti ≤ 24",
    ]
    assert validate_job(Job("C", "Posao C", "batch", 100, 3, 4, 6), 24) == [
        "C: mora važiti dolazak + trajanje ≤ rok"]


def test_validate_job_brojevi_pogresne_vrste():
    # Kao load_jobs: kada brojevi nisu ispravni, ostale provere se preskaču
    # (poruka „snaga mora biti broj (dobijeno 'abc')“ iz test_data_loader.py ima isti oblik)
    job = Job("X", "Posao X", "batch", float("inf"), 2.0, 0, 24.5)
    assert validate_job(job, 24) == [
        "X: snaga mora biti broj (dobijeno 'inf')",
        "X: trajanje mora biti ceo broj (dobijeno '2,0')",
        "X: rok mora biti ceo broj (dobijeno '24,5')",
    ]
