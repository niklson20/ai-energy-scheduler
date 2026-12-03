"""Učitavanje i validacija ulaznih podataka (tasks/02_model_i_bilans.md, 2.2).

Greške se javljaju kao ValueError sa porukom na srpskom, koju UI prikazuje bez traceback-a.
"""

import csv
import dataclasses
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
# kolona → naziv polja u porukama o greškama (CSV, komandna linija); dijalog za posao na
# Podešavanjima daje svoje nazive, iste kao labele polja (job_field_errors, parametar names)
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


def _number_message(key: str, kind: str, value: str, names: dict[str, str] = JOB_FIELD_NAMES) -> str:
    return f"{names[key]} mora biti {kind} (dobijeno '{value}')"


def _parse_number(row: dict, key: str, cast, kind: str):
    value = row[key]
    try:
        number = cast(value)
    except (TypeError, ValueError):  # TypeError: polje nedostaje u redu (None)
        number = None
    if number is None or not math.isfinite(number):
        raise ValueError(_number_message(key, kind, value))
    return number


def _job_errors(job: Job, period_hours: int,
                names: dict[str, str] = JOB_FIELD_NAMES) -> list[tuple[str, str]]:
    """Sve greške posla kao (polje, poruka), redom polja iz Job; prazna lista ako je ispravan.

    Polja se proveravaju nezavisno, da bi dijalog za posao pokazao sve greške odjednom. Snaga
    mora biti konačan broj, a sati celi brojevi (korak simulacije je 1 sat): poslovi iz UI-ja
    (polje za broj vraća float) dolaze direktno u run_simulation, gde bi algoritmi pali sa
    TypeError. Pravila koja porede više polja proveravaju se tek kada su ta polja ispravni brojevi.
    `names` su nazivi polja snaga_kw, trajanje_h, dolazak_h i rok_h u porukama.
    """
    def number_error(key: str, kind: str, value) -> str:
        if value is None:  # prazno polje u UI-ju: nema vrednosti koja bi se navela
            return f"{names[key]} mora biti {kind}"
        return _number_message(key, kind, str(value).replace(".", ","), names)  # 1.5 → „1,5“

    def is_int(value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    errors = []
    if not isinstance(job.naziv, str) or not job.naziv.strip():
        errors.append(("naziv", "naziv ne sme biti prazan"))
    if job.tip not in JOB_TYPES:
        errors.append(("tip", "tip nije trening/batch/evaluacija"))

    if not _is_number(job.snaga_kw):
        errors.append(("snaga_kw", number_error("snaga_kw", "broj", job.snaga_kw)))
    elif job.snaga_kw <= 0:
        errors.append(("snaga_kw", f"{names['snaga_kw']} mora biti > 0"))

    hours = {key: getattr(job, key) for key in ("trajanje_h", "dolazak_h", "rok_h")}
    for key, value in hours.items():
        if not is_int(value):
            errors.append((key, number_error(key, "ceo broj", value)))
    if is_int(job.trajanje_h) and job.trajanje_h < 1:
        errors.append(("trajanje_h", f"{names['trajanje_h']} mora biti ≥ 1"))
    if is_int(job.dolazak_h) and job.dolazak_h < 0:
        errors.append(("dolazak_h", f"{names['dolazak_h']} mora biti ≥ 0"))
    if all(is_int(value) for value in hours.values()) \
            and job.dolazak_h + job.trajanje_h > job.rok_h:
        errors.append(("rok_h", f"mora važiti {names['dolazak_h']} + {names['trajanje_h']} "
                                f"≤ {names['rok_h']}"))
    if is_int(job.rok_h) and job.rok_h > period_hours:
        errors.append(("rok_h", f"{names['rok_h']} mora biti ≤ {period_hours}"))

    order = [f.name for f in dataclasses.fields(Job)]  # naziv, tip, snaga_kw …
    return sorted(errors, key=lambda error: order.index(error[0]))  # sort je stabilan


def job_field_errors(job: Job, period_hours: int,
                     names: dict[str, str] = JOB_FIELD_NAMES) -> dict[str, str]:
    """Greške posla po polju: ključ je ime polja iz Job, a poruka je bez ID-a posla.

    Koristi je dijalog za posao na Podešavanjima, koji poruku prikazuje ispod polja. Pravilo
    „dolazak + trajanje ≤ rok“ pripada polju rok_h; ako polje ima više grešaka, poruke se
    spajaju sa „; “. Prazan rečnik znači da je posao ispravan. `names` menja samo nazive polja
    u porukama (dijalog: „najranije pokretanje“ umesto „dolazak“), a pravila ostaju ista.
    """
    by_field: dict[str, list[str]] = {}
    for key, message in _job_errors(job, period_hours, names):
        by_field.setdefault(key, []).append(message)
    return {key: "; ".join(messages) for key, messages in by_field.items()}


def validate_job(job: Job, period_hours: int) -> list[str]:
    """Pravila za jedan posao (data/README.md §5); prazna lista ako je posao ispravan.

    period_hours je broj sati perioda, tj. broj redova u izdvojenom periodu (23 ili 25 na dan
    promene vremena), a ne 24 × broj dana. Istu proveru koriste load_jobs, run_simulation i
    dijalog za posao na Podešavanjima (job_field_errors), pa se pravila nigde ne kopiraju.
    Jedinstvenost id proverava pozivalac, jer zavisi od cele liste poslova.
    """
    return [f"{job.id}: {message}" for _, message in _job_errors(job, period_hours)]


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
