"""Učitavanje i validacija ulaznih podataka (tasks/02_model_i_bilans.md, 2.2).

Greške se javljaju kao ValueError sa porukom na srpskom, koju UI prikazuje bez traceback-a.
"""

import csv
import functools
import math
from datetime import date, datetime
from pathlib import Path

from simulation.formatting import fmt_date, fmt_period
from simulation.models import HourlyInputs, Job

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SIMULATION_DATA_PATH = DATA_DIR / "processed" / "simulation_data.csv"
BASE_LOAD_PATH = DATA_DIR / "processed" / "base_load_profile.csv"

JOB_COLUMNS = ["id", "naziv", "tip", "snaga_kw", "trajanje_h", "dolazak_h", "rok_h"]
JOB_TYPES = ("trening", "batch", "evaluacija")
# kolona → naziv polja u porukama o greškama, koje UI prikazuje korisniku
JOB_FIELD_NAMES = {"snaga_kw": "snaga", "trajanje_h": "trajanje", "dolazak_h": "dolazak",
                   "rok_h": "rok"}


def _read_csv(path: Path) -> tuple[list[str] | None, list[dict]]:
    try:
        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            return reader.fieldnames, list(reader)
    except FileNotFoundError:
        raise ValueError(f"Fajl sa podacima ne postoji: {path}") from None


@functools.cache  # fajl se ne menja dok aplikacija radi, a UI ga pita pri svakom prikazu
def available_period() -> tuple[date, date]:
    """Prvi i poslednji dan za koji postoje satni podaci (simulation_data.csv).

    Koriste je load_inputs za proveru perioda i izbor perioda u UI-ju, koji zato ne čita
    podatke sam i ne upisuje datume kao konstante (tasks/06_dashboard.md §6.2).
    """
    _, rows = _read_csv(SIMULATION_DATA_PATH)
    return (datetime.fromisoformat(rows[0]["timestamp"]).date(),
            datetime.fromisoformat(rows[-1]["timestamp"]).date())


def _is_number(value) -> bool:
    """Konačan broj (int ili float, ali ne bool); None je prazno polje ili tekst koji nije broj."""
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def _limit_message(name: str, rule: str, value) -> str:
    if value is None:  # prazno polje u UI-ju: nema vrednosti koja bi se navela
        return f"{name} mora biti broj {rule}."
    if _is_number(value) and float(value).is_integer():
        value = int(value)  # polje u UI-ju daje float: −5.0 se prikazuje kao „-5“, ne „-5,0“
    return f"{name} mora biti broj {rule} (dobijeno {str(value).replace('.', ',')})."


def validate_max_grid_kw(value: float | None) -> str | None:
    """Maksimalna snaga iz mreže mora biti broj > 0 kW; vraća poruku greške ili None.

    Koriste je runner.validate i polje na Dashboard-u i Podešavanjima (form_controls.py),
    pa se pravilo nigde ne kopira.
    """
    if _is_number(value) and value > 0:
        return None
    return _limit_message("Maksimalna snaga iz mreže", "> 0 kW", value)


def validate_pv_installed_kw(value: float | None) -> str | None:
    """Instalisana solarna snaga mora biti broj ≥ 0 kW; vraća poruku greške ili None.

    Koriste je load_inputs i polje na Dashboard-u i Podešavanjima (form_controls.py).
    """
    if _is_number(value) and value >= 0:
        return None
    return _limit_message("Instalisana solarna snaga", "≥ 0 kW", value)


def load_inputs(datum_od: date, datum_do: date, pv_installed_kw: float) -> HourlyInputs:
    """Satni ulazni podaci za period od datum_od do datum_do, uključujući oba dana.

    Broj sati je broj redova u periodu (dani sa 23 i 25 sati zbog letnjeg/zimskog vremena).
    Osnovna potrošnja se dodeljuje po satu lokalnog vremena iz vremenske oznake.
    """
    if datum_od > datum_do:
        raise ValueError(f"Početni datum ({fmt_date(datum_od)}) je posle krajnjeg "
                         f"datuma ({fmt_date(datum_do)}).")
    pv_error = validate_pv_installed_kw(pv_installed_kw)
    if pv_error:
        raise ValueError(pv_error)

    first_day, last_day = available_period()
    if datum_od < first_day or datum_do > last_day:
        raise ValueError(f"Period {fmt_period(datum_od, datum_do)} je van dostupnih podataka "
                         f"({fmt_period(first_day, last_day)}).")

    _, rows = _read_csv(SIMULATION_DATA_PATH)
    timestamps = [datetime.fromisoformat(row["timestamp"]) for row in rows]
    _, base_rows = _read_csv(BASE_LOAD_PATH)
    base_by_hour = {int(row["hour"]): float(row["base_load_kw"]) for row in base_rows}

    inputs = HourlyInputs([], [], [], [], [])
    for ts, row in zip(timestamps, rows):
        if not datum_od <= ts.date() <= datum_do:
            continue
        if ts.hour not in base_by_hour:
            raise ValueError(f"Osnovna potrošnja nije definisana za sat {ts.hour} "
                             f"({BASE_LOAD_PATH.name}).")
        inputs.timestamps.append(ts)
        # PV(t) = profil po kWp × instalisana snaga [kW = kWp]
        inputs.pv_kw.append(float(row["pv_kw_per_kwp"]) * pv_installed_kw)
        inputs.price_eur_per_kwh.append(float(row["price_eur_per_kwh"]))
        inputs.co2_g_per_kwh.append(float(row["co2_g_per_kwh"]))
        inputs.base_load_kw.append(base_by_hour[ts.hour])
    return inputs


def _number_message(key: str, kind: str, value: str) -> str:
    return f"{JOB_FIELD_NAMES[key]} mora biti {kind} (dobijeno '{value}')"


def _parse_number(row: dict, key: str, cast, kind: str):
    value = row[key]
    try:
        number = cast(value)
    except (TypeError, ValueError):  # TypeError: polje nedostaje u redu (None)
        number = None
    if number is None or not math.isfinite(number):
        raise ValueError(_number_message(key, kind, value))
    return number


def _number_type_errors(job: Job) -> list[str]:
    """Snaga mora biti konačan broj, a sati celi brojevi (korak simulacije je 1 sat).

    Za poslove iz CSV-a to već obezbeđuje _parse_number, ali poslovi iz UI-ja (polje za broj
    vraća float) dolaze direktno u run_simulation, gde bi algoritmi pali sa TypeError.
    """
    def is_number(value) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    def shown(value) -> str:
        return str(value).replace(".", ",")  # 1.5 → „1,5“

    errors = []
    if not (is_number(job.snaga_kw) and math.isfinite(job.snaga_kw)):
        errors.append(_number_message("snaga_kw", "broj", shown(job.snaga_kw)))
    for key in ("trajanje_h", "dolazak_h", "rok_h"):
        value = getattr(job, key)
        if not (is_number(value) and isinstance(value, int)):
            errors.append(_number_message(key, "ceo broj", shown(value)))
    return errors


def validate_job(job: Job, period_hours: int) -> list[str]:
    """Pravila za jedan posao (data/README.md §5); prazna lista ako je posao ispravan.

    period_hours je broj sati perioda, tj. broj redova u izdvojenom periodu (23 ili 25 na dan
    promene vremena), a ne 24 × broj dana. Istu funkciju koriste load_jobs, run_simulation i
    dijalog za posao na Podešavanjima, pa se pravila nigde ne kopiraju.
    Jedinstvenost id proverava pozivalac, jer zavisi od cele liste poslova.
    """
    type_errors = _number_type_errors(job)
    if type_errors:  # bez ispravnih brojeva ostale provere nemaju smisla (isto kao u load_jobs)
        return [f"{job.id}: {message}" for message in type_errors]
    checks = {
        "tip nije trening/batch/evaluacija": job.tip in JOB_TYPES,
        "snaga mora biti > 0": job.snaga_kw > 0,
        "trajanje mora biti ≥ 1": job.trajanje_h >= 1,
        "dolazak mora biti ≥ 0": job.dolazak_h >= 0,
        "mora važiti dolazak + trajanje ≤ rok": job.dolazak_h + job.trajanje_h <= job.rok_h,
        f"rok mora biti ≤ {period_hours}": job.rok_h <= period_hours,
    }
    return [f"{job.id}: {message}" for message, ok in checks.items() if not ok]


def load_jobs(path: str | Path, period_hours: int = 24) -> list[Job]:
    """Učitava skup poslova iz CSV fajla i proverava ga pravilima iz faze 01 (data/README.md §5).

    Rok mora biti ≤ period_hours (broj sati perioda; podrazumevano 24 kao u fazi 01).
    """
    path = Path(path)
    fieldnames, rows = _read_csv(path)
    if fieldnames != JOB_COLUMNS:
        raise ValueError(f"Fajl sa poslovima {path.name} ima kolone {fieldnames}, "
                         f"očekivano {JOB_COLUMNS}.")

    errors = []
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        errors.append("id poslova nisu jedinstveni")
    jobs = []
    for row in rows:
        try:
            power = _parse_number(row, "snaga_kw", float, "broj")
            duration, arrival, deadline = (_parse_number(row, key, int, "ceo broj")
                                           for key in ("trajanje_h", "dolazak_h", "rok_h"))
        except ValueError as error:
            errors.append(f"{row['id']}: {error}")
            continue  # bez ispravnih brojeva ostale provere ovog posla nemaju smisla
        job = Job(row["id"], row["naziv"], row["tip"], power, duration, arrival, deadline)
        errors += validate_job(job, period_hours)
        jobs.append(job)

    if errors:
        raise ValueError(f"Neispravni poslovi u fajlu {path.name}:\n"
                         + "\n".join(f"- {error}" for error in errors))
    return jobs
