"""Učitavanje realnih podataka iz faze 01 (data/README.md) i validacija poslova."""

from datetime import date

import pytest

from simulation.data_loader import (DATA_DIR, JOB_COLUMNS, available_period, job_field_errors,
                                    load_inputs, load_jobs, validate_job, validate_max_grid_kw,
                                    validate_pv_installed_kw)
from simulation.models import Job

# base_load_profile.csv (data/README.md §4): 400 → 580 kW za 00–18 h (+10 kW/h),
# zatim 550, 520, 490, 460, 430 kW za 19–23 h
BASE_PROFILE = [400 + 10 * h for h in range(19)] + [550, 520, 490, 460, 430]


def test_jedan_dan():
    inputs = load_inputs(date(2023, 6, 13), date(2023, 6, 13), 1000.0)
    assert len(inputs.timestamps) == 24
    assert inputs.timestamps[0].isoformat() == "2023-06-13T00:00:00+02:00"
    assert inputs.timestamps[-1].isoformat() == "2023-06-13T23:00:00+02:00"
    assert inputs.base_load_kw == BASE_PROFILE
    # data/README.md §6: 13. 6. 2023. ima 6,03 kWh/kWp → za 1000 kW (kWp) ≈ 6030 kWh
    assert sum(inputs.pv_kw) == pytest.approx(6030, abs=5)
    # data/README.md §6: cena 0,070 – 0,132 €/kWh
    assert min(inputs.price_eur_per_kwh) == pytest.approx(0.070, abs=0.0005)
    assert max(inputs.price_eur_per_kwh) == pytest.approx(0.132, abs=0.0005)


def test_pv_se_skalira_instalisanom_snagom():
    # PV(t) = profil_po_kWp(t) × snaga [kWp]: 2000 kW daje dvostruko više od 1000 kW, 0 kW daje 0
    one = load_inputs(date(2023, 6, 13), date(2023, 6, 13), 1000.0)
    two = load_inputs(date(2023, 6, 13), date(2023, 6, 13), 2000.0)
    zero = load_inputs(date(2023, 6, 13), date(2023, 6, 13), 0.0)
    assert two.pv_kw == pytest.approx([2 * pv for pv in one.pv_kw])
    assert zero.pv_kw == [0] * 24


def test_vise_dana():
    # 13. i 14. 6. 2023: 2 × 24 = 48 neprekidnih sati, profil osnovne potrošnje se ponavlja
    inputs = load_inputs(date(2023, 6, 13), date(2023, 6, 14), 1000.0)
    assert len(inputs.timestamps) == 48
    assert inputs.timestamps[24].isoformat() == "2023-06-14T00:00:00+02:00"
    assert inputs.base_load_kw == BASE_PROFILE * 2
    assert all(len(a) == 48 for a in (inputs.pv_kw, inputs.price_eur_per_kwh,
                                      inputs.co2_g_per_kwh))


def test_dan_sa_23_sata():
    # 26. 3. 2023: sat 02:00 ne postoji → 23 sata, bez osnovne potrošnje za sat 2 (420 kW)
    inputs = load_inputs(date(2023, 3, 26), date(2023, 3, 26), 1000.0)
    assert len(inputs.timestamps) == 23
    assert [ts.hour for ts in inputs.timestamps] == [0, 1] + list(range(3, 24))
    assert inputs.base_load_kw == BASE_PROFILE[:2] + BASE_PROFILE[3:]


def test_dan_sa_25_sati():
    # 29. 10. 2023: sat 02:00 se ponavlja (+02:00 pa +01:00) → 25 sati, 420 kW dva puta
    inputs = load_inputs(date(2023, 10, 29), date(2023, 10, 29), 1000.0)
    assert len(inputs.timestamps) == 25
    assert inputs.timestamps[2].isoformat() == "2023-10-29T02:00:00+02:00"
    assert inputs.timestamps[3].isoformat() == "2023-10-29T02:00:00+01:00"
    assert inputs.base_load_kw == BASE_PROFILE[:3] + BASE_PROFILE[2:]


def test_period_preko_prelaska_na_letnje_vreme():
    # 25–27. 3. 2023: 24 + 23 + 24 = 71 sat
    inputs = load_inputs(date(2023, 3, 25), date(2023, 3, 27), 1000.0)
    assert len(inputs.timestamps) == 71


def test_cena_nula_ostaje_nula():
    # 28. 5. 2023. u 13–16 h cena je 0 €/kWh (realni podatak, ne nedostajuća vrednost)
    inputs = load_inputs(date(2023, 5, 28), date(2023, 5, 28), 1000.0)
    assert len(inputs.timestamps) == 24
    assert inputs.price_eur_per_kwh[13:17] == [0.0, 0.0, 0.0, 0.0]


@pytest.mark.parametrize("od, do, message", [
    (date(2023, 6, 14), date(2023, 6, 13), "je posle krajnjeg datuma"),
    (date(2023, 1, 1), date(2023, 1, 2), "van dostupnih podataka"),
    (date(2023, 12, 31), date(2024, 1, 1), "van dostupnih podataka"),
])
def test_neispravan_period(od, do, message):
    with pytest.raises(ValueError, match=message):
        load_inputs(od, do, 1000.0)


def test_negativna_pv_snaga():
    with pytest.raises(ValueError, match="Instalisana solarna snaga"):
        load_inputs(date(2023, 6, 13), date(2023, 6, 13), -1.0)
    # broj u poruci je u srpskom formatu (decimalni zarez)
    with pytest.raises(ValueError, match=r"\(dobijeno -1,5\)"):
        load_inputs(date(2023, 6, 13), date(2023, 6, 13), -1.5)


def test_dostupni_period():
    # data/README.md: realni podaci od 02.01.2023 do 31.12.2023
    assert available_period() == (date(2023, 1, 2), date(2023, 12, 31))
    # load_inputs prihvata krajnje dane tog opsega
    first, last = available_period()
    assert load_inputs(first, first, 0.0).timestamps[0].date() == first
    assert load_inputs(last, last, 0.0).timestamps[-1].date() == last


@pytest.mark.parametrize("value, message", [
    (1000, None),
    (0.5, None),
    (0, "Maksimalna snaga iz mreže mora biti broj > 0 kW (dobijeno 0)."),
    (0.0, "Maksimalna snaga iz mreže mora biti broj > 0 kW (dobijeno 0)."),  # polje u UI-ju daje float
    (-5, "Maksimalna snaga iz mreže mora biti broj > 0 kW (dobijeno -5)."),
    (float("nan"), "Maksimalna snaga iz mreže mora biti broj > 0 kW (dobijeno nan)."),
    (float("inf"), "Maksimalna snaga iz mreže mora biti broj > 0 kW (dobijeno inf)."),
    # prazno polje ili tekst koji nije broj (polje za broj u UI-ju tada daje None)
    (None, "Maksimalna snaga iz mreže mora biti broj > 0 kW."),
])
def test_provera_limita_mreze(value, message):
    assert validate_max_grid_kw(value) == message


@pytest.mark.parametrize("value, message", [
    (1000, None),
    (0, None),  # bez solarne elektrane
    (-5, "Instalisana solarna snaga mora biti broj ≥ 0 kW (dobijeno -5)."),
    (-5.0, "Instalisana solarna snaga mora biti broj ≥ 0 kW (dobijeno -5)."),
    (-1.5, "Instalisana solarna snaga mora biti broj ≥ 0 kW (dobijeno -1,5)."),
    (float("nan"), "Instalisana solarna snaga mora biti broj ≥ 0 kW (dobijeno nan)."),
    (None, "Instalisana solarna snaga mora biti broj ≥ 0 kW."),
])
def test_provera_instalisane_solarne_snage(value, message):
    assert validate_pv_installed_kw(value) == message


def test_ucitavanje_postojecih_skupova_poslova():
    # data/README.md §5: osnovni skup 25 poslova, povećan skup 50 poslova
    assert len(load_jobs(DATA_DIR / "jobs" / "osnovni.csv")) == 25
    jobs = load_jobs(DATA_DIR / "jobs" / "povecan_kratki_rokovi.csv")
    assert len(jobs) == 50
    # prvi red fajla: AI-001,Trening modela #1,trening,70,1,5,7
    assert jobs[0] == Job("AI-001", "Trening modela #1", "trening", 70.0, 1, 5, 7)


def write_jobs(path, rows):
    path.write_text(",".join(JOB_COLUMNS) + "\n" + "\n".join(rows) + "\n", encoding="utf-8")
    return path


def test_neispravni_poslovi(tmp_path):
    path = write_jobs(tmp_path / "poslovi.csv", [
        "A,Posao A,trening,0,2,0,5",      # snaga 0
        "B,Posao B,obuka,100,2,0,5",      # nepoznat tip
        "C,Posao C,batch,100,3,4,6",      # 4 + 3 = 7 > rok 6
        "D,Posao D,batch,100,2,20,25",    # rok 25 > 24
        "E,Posao E,batch,abc,2,0,5",      # snaga nije broj
        "A,Posao A2,batch,100,1,0,5",     # ponovljen id
        "F,Posao F,batch,100,0,0,5",      # trajanje 0 (0 + 0 ≤ rok 5)
        "G,Posao G,batch,100,1,-1,5",     # dolazak −1 (−1 + 1 ≤ rok 5)
    ])
    with pytest.raises(ValueError) as error:
        load_jobs(path)
    message = str(error.value)
    for expected in ("A: snaga mora biti > 0", "B: tip nije", "C: mora važiti",
                     "D: rok mora biti ≤ 24", "E: snaga mora biti broj (dobijeno 'abc')",
                     "F: trajanje mora biti ≥ 1", "G: dolazak mora biti ≥ 0",
                     "id poslova nisu jedinstveni"):
        assert expected in message


def test_rok_prema_duzini_perioda(tmp_path):
    # na danu sa 23 sata posao sa rokom 24 nije ispravan
    path = write_jobs(tmp_path / "poslovi.csv", ["A,Posao A,batch,100,1,20,24"])
    assert len(load_jobs(path)) == 1
    with pytest.raises(ValueError, match="rok mora biti ≤ 23"):
        load_jobs(path, period_hours=23)


def test_pogresne_kolone_i_nepostojeci_fajl(tmp_path):
    path = tmp_path / "poslovi.csv"
    path.write_text("id,naziv\nA,Posao A\n", encoding="utf-8")
    with pytest.raises(ValueError, match="ima kolone"):
        load_jobs(path)
    with pytest.raises(ValueError, match="ne postoji"):
        load_jobs(tmp_path / "nema.csv")


# --- greške po polju posla (dijalog za posao na Podešavanjima, tasks/07 §7.4) ---

def valid_job(**changes):
    values = dict(id="AI-026", naziv="Novi posao", tip="batch", snaga_kw=100.0, trajanje_h=2,
                  dolazak_h=3, rok_h=10)
    values.update(changes)
    return Job(**values)


def test_greske_po_polju_ispravan_posao():
    assert job_field_errors(valid_job(), 24) == {}
    assert job_field_errors(valid_job(rok_h=24), 24) == {}  # rok na kraju perioda


@pytest.mark.parametrize("changes, field, message", [
    ({"naziv": ""}, "naziv", "naziv ne sme biti prazan"),
    ({"naziv": "   "}, "naziv", "naziv ne sme biti prazan"),
    ({"tip": None}, "tip", "tip nije trening/batch/evaluacija"),
    ({"snaga_kw": 0.0}, "snaga_kw", "snaga mora biti > 0"),
    ({"trajanje_h": 0}, "trajanje_h", "trajanje mora biti ≥ 1"),
    ({"dolazak_h": -1}, "dolazak_h", "dolazak mora biti ≥ 0"),
    # pravilo „dolazak + trajanje ≤ rok“ pripada polju roka
    ({"rok_h": 4}, "rok_h", "mora važiti dolazak + trajanje ≤ rok"),
    ({"dolazak_h": 20, "rok_h": 25}, "rok_h", "rok mora biti ≤ 24"),
    ({"trajanje_h": 1.5}, "trajanje_h", "trajanje mora biti ceo broj (dobijeno '1,5')"),
    # prazno polje u UI-ju (None): poruka bez „None“
    ({"snaga_kw": None}, "snaga_kw", "snaga mora biti broj"),
    ({"trajanje_h": None}, "trajanje_h", "trajanje mora biti ceo broj"),
    ({"dolazak_h": None}, "dolazak_h", "dolazak mora biti ceo broj"),
    ({"rok_h": None}, "rok_h", "rok mora biti ceo broj"),
])
def test_greska_na_pravom_polju(changes, field, message):
    assert job_field_errors(valid_job(**changes), 24) == {field: message}


def test_greske_vise_polja_odjednom():
    # dijalog prikazuje sve greške odjednom; rok ne staje ni posle dolaska + trajanja ni u period
    job = valid_job(naziv="", snaga_kw=0, dolazak_h=20, trajanje_h=10, rok_h=25)
    assert job_field_errors(job, 24) == {
        "naziv": "naziv ne sme biti prazan",
        "snaga_kw": "snaga mora biti > 0",
        "rok_h": "mora važiti dolazak + trajanje ≤ rok; rok mora biti ≤ 24",
    }
    # validate_job daje iste provere kao listu poruka sa ID-om posla, redom polja
    assert validate_job(job, 24) == [
        "AI-026: naziv ne sme biti prazan",
        "AI-026: snaga mora biti > 0",
        "AI-026: mora važiti dolazak + trajanje ≤ rok",
        "AI-026: rok mora biti ≤ 24",
    ]


def test_nazivi_polja_u_porukama():
    # dijalog daje svoje nazive polja (tasks/07 §7.4); pravila su ista, menja se samo tekst
    names = {"snaga_kw": "snaga", "trajanje_h": "trajanje", "dolazak_h": "najranije pokretanje",
             "rok_h": "rok"}
    job = valid_job(dolazak_h=None, trajanje_h=0, rok_h=1)
    assert job_field_errors(job, 24, names) == {
        "trajanje_h": "trajanje mora biti ≥ 1",
        "dolazak_h": "najranije pokretanje mora biti ceo broj",
    }
    job = valid_job(dolazak_h=-1, rok_h=0)  # −1 + 2 > 0
    assert job_field_errors(job, 24, names) == {
        "dolazak_h": "najranije pokretanje mora biti ≥ 0",
        "rok_h": "mora važiti najranije pokretanje + trajanje ≤ rok",
    }
    # bez names: poruke za CSV i komandnu liniju ostaju iste
    assert job_field_errors(job, 24)["rok_h"] == "mora važiti dolazak + trajanje ≤ rok"


def test_prazan_naziv_u_validate_job_i_load_jobs(tmp_path):
    assert validate_job(valid_job(naziv=" "), 24) == ["AI-026: naziv ne sme biti prazan"]
    path = write_jobs(tmp_path / "poslovi.csv", ["A,,batch,100,1,0,5"])
    with pytest.raises(ValueError, match="A: naziv ne sme biti prazan"):
        load_jobs(path)
