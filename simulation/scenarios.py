"""Tri scenarija iz projektnog zadatka (tasks/00_plan.md §1.6) kao obični podaci.

Datumi su iz data/README.md §6 (OP-3). Limit mreže i instalisana solarna snaga su isti
za sva tri scenarija (OP-6). Scenario samo predlaže period; korisnik ga može promeniti.
"""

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


def _clock_to_index(day_hours: list[int], clock_hour: int) -> int:
    """Redni broj sata u danu za vreme na satu `clock_hour` (0 … 24): broj sati tog dana pre njega.

    Običan dan: 3 → 3, 24 → 24. Dan sa 23 sata (26. 3. 2023, nema 02:00): 2 → 2 (03:00),
    3 → 2, 24 → 23. Dan sa 25 sati (29. 10. 2023, 02:00 dvaput): 2 → 2 (prvo 02:00), 3 → 4, 24 → 25.
    """
    return sum(1 for hour in day_hours if hour < clock_hour)


def _fit_to_day(job: Job, day_length: int) -> Job:
    """Uklapa posao u dan kome je nestao sat (prelazak na letnje vreme, tasks/04 §4.2).

    Ako prozor dolazak–rok postane kraći od trajanja, rok se produžava za nedostajući sat; ako bi
    tako prešao kraj dana, rok je kraj dana, a dolazak se pomera ranije. Ostali poslovi se ne menjaju.
    """
    if job.dolazak_h + job.trajanje_h <= job.rok_h:
        return job
    rok = min(job.dolazak_h + job.trajanje_h, day_length)
    return replace(job, dolazak_h=max(0, rok - job.trajanje_h), rok_h=rok)


def jobs_for_period(daily_jobs: list[Job], datum_od: date, datum_do: date) -> list[Job]:
    """Ponavlja dnevni skup poslova za svaki dan perioda (OP-4, tasks/04 §4.2).

    Sati dnevnog skupa su vreme na satu tog dana (dolazak 3 = 03:00, rok 24 = ponoć), pa se za
    svaki dan pretvaraju u redne brojeve sati u periodu. Tako se poslovi sami prilagođavaju
    danima sa 23 i 25 sati, a na običnim danima ostaju isti. Prvi dan zadržava originalni ID,
    a kopije za sledeće dane dobijaju sufiks dana (AI-001-2, AI-001-3 …).
    """
    timestamps = load_inputs(datum_od, datum_do, 0.0).timestamps
    clock_hours: dict[date, list[int]] = {}  # sati na satu po danu, redosled kao u podacima
    for ts in timestamps:
        clock_hours.setdefault(ts.date(), []).append(ts.hour)
    jobs, offset = [], 0
    for day_number, day_hours in enumerate(clock_hours.values(), start=1):
        for job in daily_jobs:
            day_job = _fit_to_day(replace(job, dolazak_h=_clock_to_index(day_hours, job.dolazak_h),
                                          rok_h=_clock_to_index(day_hours, job.rok_h)),
                                  len(day_hours))
            jobs.append(replace(day_job,
                                id=job.id if day_number == 1 else f"{job.id}-{day_number}",
                                dolazak_h=day_job.dolazak_h + offset,
                                rok_h=day_job.rok_h + offset))
        offset += len(day_hours)
    return jobs
