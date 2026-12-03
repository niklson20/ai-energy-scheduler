"""Stanje aplikacije (tasks/05_ui_osnova.md §5.6): običan Python modul, jedna instanca za celu aplikaciju.

Dashboard i Podešavanja dele iste parametre i menjaju ih samo funkcijama ovog modula, kako se
pravila izmene (scenario_id = None, nove kopije poslova za period) ne bi ponavljala po stranicama.
Svaka izmena se odmah upisuje u `params`; nema dugmeta „Sačuvaj“.
"""

import copy
import logging
import re
from dataclasses import replace
from datetime import date

from nicegui import run as nicegui_run  # „run“ je ime funkcije ovog modula

from simulation.models import Job, SimulationParams, SimulationResult
from simulation.runner import run_simulation
from simulation.scenarios import (DEFAULT_MAX_GRID_KW, DEFAULT_PV_INSTALLED_KW, SCENARIOS,
                                  get_scenario, jobs_for_period)

# statusi simulacije, tekstovi iz UI specifikacije §7
STATUS_READY = "Spremna za simulaciju"
STATUS_RUNNING = "Simulacija u toku..."
STATUS_DONE = "Simulacija završena"
STATUS_ERROR = "Greška simulacije"

# scenario izabran pri pokretanju, kao na slikama Dashboard-a i Podešavanja
INITIAL_SCENARIO_ID = "visok_solar"
# naziv kada scenario_id nije postavljen (posle bilo kakve izmene), na Dashboard-u i Izveštaju
CUSTOM_SCENARIO = "Prilagođeno"

# Period, scenario i poslove postavlja select_scenario na dnu modula; limit mreže i instalisana
# solarna snaga su podrazumevane vrednosti iz OP-6.
params = SimulationParams(datum_od=None, datum_do=None, max_grid_kw=DEFAULT_MAX_GRID_KW,
                          pv_installed_kw=DEFAULT_PV_INSTALLED_KW, scenario_id=None, jobs=[])
daily_jobs: list[Job] = []  # dnevni skup poslova poslednjeg izabranog scenarija
jobs_modified = False  # poslovi ručno menjani posle poslednjeg pravljenja liste iz dnevnog skupa
# najveći broj ID-a dodeljen od izbora scenarija (AI-025 → 25); novi posao dobija sledeći
last_job_number = 0
last_result: SimulationResult | None = None
status = STATUS_READY
error: str | None = None  # poruka poslednje greške simulacije
# upozorenja poslednje simulacije koja prikazuje sledeća učitana stranica (tasks/07 §7.5)
queued_warnings: list[str] = []

JOB_ID_PATTERN = re.compile(r"AI-(\d+)")  # format ID-a iz CSV-a; sufiks dana (AI-001-2) se ne računa


def scenario_name(scenario_id: str | None) -> str:
    """Naziv scenarija, ili „Prilagođeno“ ako je posle izbora scenarija nešto menjano (tasks/05 §5.6)."""
    return CUSTOM_SCENARIO if scenario_id is None else SCENARIOS[scenario_id]["naziv"]


def select_scenario(scenario_id: str) -> None:
    """Postavlja scenario, njegov predloženi period i poslove (dnevni skup ponovljen za period).

    Limit mreže i instalisana solarna snaga ostaju isti, jer ih scenario ne definiše (OP-6).
    Ako su poslovi ručno menjani, stranica pre poziva traži potvrdu (tasks/07 §7.3).
    """
    global daily_jobs, jobs_modified, last_job_number
    scenario = get_scenario(scenario_id)
    jobs = jobs_for_period(scenario["jobs"], scenario["datum_od"], scenario["datum_do"])
    daily_jobs = scenario["jobs"]
    params.scenario_id = scenario_id
    params.datum_od, params.datum_do = scenario["datum_od"], scenario["datum_do"]
    params.jobs = jobs
    jobs_modified = False
    # brojač ID-a se postavlja samo ovde, pa se ID obrisanog posla ne koristi ponovo (tasks/07 §7.4)
    numbers = [int(m.group(1)) for job in daily_jobs if (m := JOB_ID_PATTERN.match(job.id))]
    last_job_number = max(numbers, default=0)


def set_period(datum_od: date, datum_do: date) -> None:
    """Novi period i nova lista poslova iz dnevnog skupa za njega (OP-4, tasks/04 §4.2).

    Ručne izmene poslova se gube, pa stranica pre poziva traži potvrdu ako je jobs_modified
    (tasks/07 §7.2). Period van dostupnih podataka daje ValueError, a stanje ostaje nepromenjeno.
    """
    global jobs_modified
    if (datum_od, datum_do) == (params.datum_od, params.datum_do):
        return
    jobs = jobs_for_period(daily_jobs, datum_od, datum_do)
    params.datum_od, params.datum_do, params.jobs = datum_od, datum_do, jobs
    params.scenario_id = None
    jobs_modified = False


def set_max_grid_kw(value: float) -> None:
    """Maksimalna snaga iz mreže (kW)."""
    if value != params.max_grid_kw:
        params.max_grid_kw = value
        params.scenario_id = None


def set_pv_installed_kw(value: float) -> None:
    """Instalisana solarna snaga (kW)."""
    if value != params.pv_installed_kw:
        params.pv_installed_kw = value
        params.scenario_id = None


def set_jobs(jobs: list[Job]) -> None:
    """Ručna izmena liste poslova na Podešavanjima (dodavanje, izmena, brisanje)."""
    global jobs_modified
    params.jobs = jobs
    params.scenario_id = None
    jobs_modified = True


def add_job(job: Job) -> None:
    """Dodaje novi posao sa sledećim ID-om (AI-026 posle AI-025); ID iz `job` se ne koristi.

    Novi posao je jedan posao u periodu: ne ponavlja se po danima i ne ulazi u daily_jobs.
    """
    global last_job_number
    last_job_number += 1
    set_jobs(params.jobs + [replace(job, id=f"AI-{last_job_number:03d}")])


def update_job(job_id: str, job: Job) -> None:
    """Menja posao sa ID-om `job_id`; posao zadržava svoj ID."""
    set_jobs([replace(job, id=job_id) if j.id == job_id else j for j in params.jobs])


def delete_job(job_id: str) -> None:
    set_jobs([j for j in params.jobs if j.id != job_id])


def queue_warnings(warnings: list[str]) -> None:
    """Upozorenja za prikaz na sledećoj stranici: ui.notify se gubi pri prelasku na novu stranicu."""
    queued_warnings[:] = warnings


def take_queued_warnings() -> list[str]:
    """Vraća upozorenja koja čekaju prikaz i briše ih, da se ne bi ponavljala."""
    warnings = list(queued_warnings)
    queued_warnings.clear()
    return warnings


async def run() -> bool | None:
    """Pokreće simulaciju sa trenutnim `params` van UI petlje, da bi spinner radio.

    Vraća True ako je simulacija uspela, a False ako nije. Dok simulacija traje, novi poziv se
    odbija i vraća None, jer to nije greška (dvostruki klik).
    Kod greške prethodni rezultat ostaje, a poruka greške je u `error` (UI specifikacija §18).
    Upozorenja su u last_result.warnings.
    """
    global status, last_result, error
    if status == STATUS_RUNNING:
        return None
    status = STATUS_RUNNING
    # kopija: izmene polja tokom simulacije ne utiču na pokrenutu simulaciju
    snapshot = copy.deepcopy(params)
    try:
        result = await nicegui_run.io_bound(run_simulation, snapshot)
    except ValueError as e:  # neispravni parametri; poruka je na srpskom (simulation/runner.py)
        status, error = STATUS_ERROR, str(e)
        return False
    except Exception:  # greška u programu: detalji samo u konzoli, korisnik ne vidi traceback
        logging.exception("Neočekivana greška simulacije")
        status, error = STATUS_ERROR, "Simulacija nije uspela zbog neočekivane greške."
        return False
    last_result, status, error = result, STATUS_DONE, None
    return True


select_scenario(INITIAL_SCENARIO_ID)  # početno stanje (tasks/05 §5.6)
