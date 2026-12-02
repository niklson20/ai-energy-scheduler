"""Stanje aplikacije (tasks/05_ui_osnova.md §5.6): običan Python modul, jedna instanca za celu aplikaciju.

Dashboard i Podešavanja dele iste parametre i menjaju ih samo funkcijama ovog modula, kako se
pravila izmene (scenario_id = None, nove kopije poslova za period) ne bi ponavljala po stranicama.
Svaka izmena se odmah upisuje u `params`; nema dugmeta „Sačuvaj“.
"""

import copy
import logging
from datetime import date

from nicegui import run as nicegui_run  # „run“ je ime funkcije ovog modula

from simulation.models import Job, SimulationParams, SimulationResult
from simulation.runner import run_simulation
from simulation.scenarios import (DEFAULT_MAX_GRID_KW, DEFAULT_PV_INSTALLED_KW, get_scenario,
                                  jobs_for_period)

# statusi simulacije, tekstovi iz UI specifikacije §7
STATUS_READY = "Spremna za simulaciju"
STATUS_RUNNING = "Simulacija u toku..."
STATUS_DONE = "Simulacija završena"
STATUS_ERROR = "Greška simulacije"

# scenario izabran pri pokretanju, kao na slikama Dashboard-a i Podešavanja
INITIAL_SCENARIO_ID = "visok_solar"

# Period, scenario i poslove postavlja select_scenario na dnu modula; limit mreže i instalisana
# solarna snaga su podrazumevane vrednosti iz OP-6.
params = SimulationParams(datum_od=None, datum_do=None, max_grid_kw=DEFAULT_MAX_GRID_KW,
                          pv_installed_kw=DEFAULT_PV_INSTALLED_KW, scenario_id=None, jobs=[])
daily_jobs: list[Job] = []  # dnevni skup poslova poslednjeg izabranog scenarija
jobs_modified = False  # poslovi ručno menjani posle poslednjeg pravljenja liste iz dnevnog skupa
last_result: SimulationResult | None = None
status = STATUS_READY
error: str | None = None  # poruka poslednje greške simulacije


def select_scenario(scenario_id: str) -> None:
    """Postavlja scenario, njegov predloženi period i poslove (dnevni skup ponovljen za period).

    Limit mreže i instalisana solarna snaga ostaju isti, jer ih scenario ne definiše (OP-6).
    Ako su poslovi ručno menjani, stranica pre poziva traži potvrdu (tasks/07 §7.3).
    """
    global daily_jobs, jobs_modified
    scenario = get_scenario(scenario_id)
    jobs = jobs_for_period(scenario["jobs"], scenario["datum_od"], scenario["datum_do"])
    daily_jobs = scenario["jobs"]
    params.scenario_id = scenario_id
    params.datum_od, params.datum_do = scenario["datum_od"], scenario["datum_do"]
    params.jobs = jobs
    jobs_modified = False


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


async def run() -> bool:
    """Pokreće simulaciju sa trenutnim `params` van UI petlje, da bi spinner radio.

    Vraća True ako je simulacija uspela. Dok simulacija traje, novi poziv se odbija (False).
    Kod greške prethodni rezultat ostaje, a poruka greške je u `error` (UI specifikacija §18).
    Upozorenja su u last_result.warnings.
    """
    global status, last_result, error
    if status == STATUS_RUNNING:
        return False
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
