"""Tri scenarija iz projektnog zadatka (tasks/00_plan.md §1.6) kao obični podaci.

Datumi su iz data/README.md §6 (OP-3). Limit mreže i instalisana solarna snaga su isti
za sva tri scenarija (OP-6). Scenario samo predlaže period; korisnik ga može promeniti.
"""

from collections import Counter
from dataclasses import replace
from datetime import date

from simulation.data_loader import DATA_DIR, load_inputs, load_jobs
from simulation.models import Job

DEFAULT_MAX_GRID_KW = 1000.0  # kW (OP-6)
DEFAULT_PV_INSTALLED_KW = 1500.0  # kW (OP-6)

SCENARIOS = {
    "visok_solar": {
        "naziv": "Dan sa visokim solarnim prinosom",
        "opis": "Visoka dostupnost solarne energije, povoljan za optimizaciju troškova.",
        "datum_od": date(2023, 6, 13),
        "datum_do": date(2023, 6, 13),
        "poslovi": "osnovni.csv",
    },
    "nizak_solar": {
        "naziv": "Dan sa smanjenim solarnim prinosom",
        "opis": "Niži solarni prinos zbog oblačnosti, veći oslonac na mrežu.",
        "datum_od": date(2023, 6, 15),
        "datum_do": date(2023, 6, 15),
        "poslovi": "osnovni.csv",
    },
    "mnogo_poslova": {
        "naziv": "Povećan broj poslova i kratki rokovi",
        "opis": "Veće opterećenje i stroži rokovi, test performansi raspoređivanja.",
        "datum_od": date(2023, 6, 9),
        "datum_do": date(2023, 6, 9),
        "poslovi": "povecan_kratki_rokovi.csv",
    },
}


def get_scenario(scenario_id: str) -> dict:
    """Naziv, opis, predloženi period (datum_od, datum_do) i dnevni skup poslova scenarija.

    Predloženi period je jedan dan, pa je dnevni skup ujedno i lista poslova za taj period.
    Za drugi period listu pravi jobs_for_period.
    """
    if scenario_id not in SCENARIOS:
        raise ValueError(f"Nepoznat scenario: {scenario_id}. "
                         f"Dostupni scenariji: {', '.join(SCENARIOS)}.")
    scenario = SCENARIOS[scenario_id]
    return {
        "id": scenario_id,
        "naziv": scenario["naziv"],
        "opis": scenario["opis"],
        "datum_od": scenario["datum_od"],
        "datum_do": scenario["datum_do"],
        "jobs": load_jobs(DATA_DIR / "jobs" / scenario["poslovi"]),
    }


def jobs_for_period(daily_jobs: list[Job], datum_od: date, datum_do: date) -> list[Job]:
    """Ponavlja dnevni skup poslova za svaki dan perioda (OP-4, tasks/04 §4.2).

    Kopija za dan k ima dolazak i rok pomerene za broj sati (redova) svih prethodnih dana,
    pa dan sa 23 ili 25 sati pomera sledeće dane za toliko sati. Prvi dan zadržava originalni
    ID, a kopije za sledeće dane dobijaju sufiks dana (AI-001-2, AI-001-3 …). Rokovi se ne
    skraćuju; posao koji ne staje u period prijavljuje validacija u run_simulation.
    """
    timestamps = load_inputs(datum_od, datum_do, 0.0).timestamps
    hours_per_day = Counter(ts.date() for ts in timestamps)  # redosled dana kao u podacima
    jobs, offset = [], 0
    for day_number, hours in enumerate(hours_per_day.values(), start=1):
        for job in daily_jobs:
            jobs.append(replace(job,
                                id=job.id if day_number == 1 else f"{job.id}-{day_number}",
                                dolazak_h=job.dolazak_h + offset,
                                rok_h=job.rok_h + offset))
        offset += hours
    return jobs
