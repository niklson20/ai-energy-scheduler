"""Srpski format brojeva, datuma i vremena (UI specifikacija §19, tasks/09_izvestaj.md §9.5)."""

from datetime import date, datetime, timedelta, timezone

import pytest

from simulation.formatting import (fmt_date, fmt_datetime, fmt_day, fmt_eur, fmt_kg, fmt_kw,
                                   fmt_kwh, fmt_pct, fmt_period, fmt_pp, fmt_price, fmt_time,
                                   plural)


def test_primeri_iz_ui_specifikacije():
    # UI specifikacija §19 (cena sa 3 decimale po odluci autora)
    assert fmt_eur(412.5) == "412,50 €"
    assert fmt_kwh(1250.5) == "1.250,5 kWh"
    assert fmt_kw(930) == "930 kW"
    assert fmt_kw(1500) == "1.500 kW"  # instalisana solarna snaga, uvek u kW
    assert fmt_kg(842.3) == "842,3 kg"
    assert fmt_pct(87.6) == "87,6 %"
    assert fmt_price(0.132) == "0,132 €/kWh"


def test_hiljade_i_zaokruzivanje():
    assert fmt_eur(1234567.891) == "1.234.567,89 €"
    assert fmt_kw(1141.6) == "1.142 kW"  # bez decimala, zaokruženo
    assert fmt_kg(1054.66) == "1.054,7 kg"
    assert fmt_price(0.07) == "0,070 €/kWh"
    assert fmt_eur(0) == "0,00 €"


def test_negativne_vrednosti_bez_minus_nule():
    assert fmt_eur(-5.5) == "−5,50 €"
    assert fmt_kw(-0.4) == "0 kW"  # zaokruženo na 0, bez „−0“


def test_promene_sa_znakom():
    # tasks/09_izvestaj.md §9.5: „↓ −18,7 %“, „↑ +5,5 pp“, bez promene „0 %“ / „0 pp“
    assert fmt_pct(-18.7, signed=True) == "−18,7 %"
    assert fmt_pct(3.24, signed=True) == "+3,2 %"
    assert fmt_pp(5.5) == "+5,5 pp"
    assert fmt_pp(-2.04) == "−2,0 pp"
    assert fmt_pct(0, signed=True) == "0 %"
    assert fmt_pp(0.01) == "0 pp"  # posle zaokruživanja na 1 decimalu nema promene
    assert fmt_pp(5.5, signed=False) == "5,5 pp"


def test_nedostajuca_vrednost():
    # 00_plan.md §1.4: iskorišćenost bez solarne proizvodnje i % promena od 0 prikazuju se kao „—“
    assert fmt_pct(None) == "—"
    assert fmt_pct(None, signed=True) == "—"
    assert fmt_pp(None) == "—"


def test_datum_i_vreme():
    ts = datetime(2023, 1, 2, 14, 0, tzinfo=timezone(timedelta(hours=1)))
    assert fmt_date(date(2023, 1, 2)) == "02.01.2023"
    assert fmt_day(date(2023, 6, 3)) == "03.06."  # oznaka dana na osi za period od više dana
    assert fmt_time(ts) == "14:00"
    assert fmt_datetime(ts) == "02.01.2023 14:00"
    assert fmt_period(date(2023, 6, 13), date(2023, 6, 14)) == "13.06.2023 – 14.06.2023"
    assert fmt_period(date(2023, 6, 13), date(2023, 6, 13)) == "13.06.2023 – 13.06.2023"


@pytest.mark.parametrize("n, expected", [
    (1, "sat"), (2, "sata"), (4, "sata"), (5, "sati"), (11, "sati"), (12, "sati"),
    (14, "sati"), (21, "sat"), (22, "sata"), (25, "sati"), (0, "sati"),
])
def test_oblik_imenice_uz_broj(n, expected):
    assert plural(n, "sat", "sata", "sati") == expected
