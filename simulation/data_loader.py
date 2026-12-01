"""Učitavanje i validacija ulaznih podataka (tasks/02_model_i_bilans.md, 2.2).

Greške se javljaju kao ValueError sa porukom na srpskom, koju UI prikazuje bez traceback-a.
"""

import csv
import math
from datetime import date, datetime
from pathlib import Path

from simulation.models import HourlyInputs, Job

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SIMULATION_DATA_PATH = DATA_DIR / "processed" / "simulation_data.csv"
BASE_LOAD_PATH = DATA_DIR / "processed" / "base_load_profile.csv"

JOB_COLUMNS = ["id", "naziv", "tip", "snaga_kw", "trajanje_h", "dolazak_h", "rok_h"]
JOB_TYPES = ("trening", "batch", "evaluacija")
# kolona → naziv polja u porukama o greškama, koje UI prikazuje korisniku
JOB_FIELD_NAMES = {"snaga_kw": "snaga", "trajanje_h": "trajanje", "dolazak_h": "dolazak",
                   "rok_h": "rok"}


def format_date(d: date) -> str:
    return f"{d.day}. {d.month}. {d.year}."


def _read_csv(path: Path) -> tuple[list[str] | None, list[dict]]:
    try:
        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            return reader.fieldnames, list(reader)
    except FileNotFoundError:
        raise ValueError(f"Fajl sa podacima ne postoji: {path}") from None


def load_inputs(datum_od: date, datum_do: date, pv_installed_mw: float) -> HourlyInputs:
    """Satni ulazni podaci za period od datum_od do datum_do, uključujući oba dana.

    Broj sati je broj redova u periodu (dani sa 23 i 25 sati zbog letnjeg/zimskog vremena).
    Osnovna potrošnja se dodeljuje po satu lokalnog vremena iz vremenske oznake.
    """
    if datum_od > datum_do:
        raise ValueError(f"Početni datum ({format_date(datum_od)}) je posle krajnjeg "
                         f"datuma ({format_date(datum_do)}).")
    if not math.isfinite(pv_installed_mw) or pv_installed_mw < 0:
        raise ValueError(f"Instalisana solarna snaga mora biti broj ≥ 0 MW "
                         f"(dobijeno {str(pv_installed_mw).replace('.', ',')}).")

    _, rows = _read_csv(SIMULATION_DATA_PATH)
    timestamps = [datetime.fromisoformat(row["timestamp"]) for row in rows]
    first_day, last_day = timestamps[0].date(), timestamps[-1].date()
    if datum_od < first_day or datum_do > last_day:
        raise ValueError(f"Period {format_date(datum_od)} – {format_date(datum_do)} je van "
                         f"dostupnih podataka ({format_date(first_day)} – {format_date(last_day)}).")

    _, base_rows = _read_csv(BASE_LOAD_PATH)
    base_by_hour = {int(row["hour"]): float(row["base_load_kw"]) for row in base_rows}

    inputs = HourlyInputs([], [], [], [], [])
    pv_installed_kwp = pv_installed_mw * 1000
    for ts, row in zip(timestamps, rows):
        if not datum_od <= ts.date() <= datum_do:
            continue
        if ts.hour not in base_by_hour:
            raise ValueError(f"Osnovna potrošnja nije definisana za sat {ts.hour} "
                             f"({BASE_LOAD_PATH.name}).")
        inputs.timestamps.append(ts)
        inputs.pv_kw.append(float(row["pv_kw_per_kwp"]) * pv_installed_kwp)
        inputs.price_eur_per_kwh.append(float(row["price_eur_per_kwh"]))
        inputs.co2_g_per_kwh.append(float(row["co2_g_per_kwh"]))
        inputs.base_load_kw.append(base_by_hour[ts.hour])
    return inputs


def _parse_number(row: dict, key: str, cast, kind: str):
    value = row[key]
    try:
        number = cast(value)
    except (TypeError, ValueError):  # TypeError: polje nedostaje u redu (None)
        number = None
    if number is None or not math.isfinite(number):
        raise ValueError(f"{JOB_FIELD_NAMES[key]} mora biti {kind} (dobijeno '{value}')")
    return number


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
        checks = {
            "tip nije trening/batch/evaluacija": row["tip"] in JOB_TYPES,
            "snaga mora biti > 0": power > 0,
            "trajanje mora biti ≥ 1": duration >= 1,
            "dolazak mora biti ≥ 0": arrival >= 0,
            "mora važiti dolazak + trajanje ≤ rok": arrival + duration <= deadline,
            f"rok mora biti ≤ {period_hours}": deadline <= period_hours,
        }
        errors += [f"{row['id']}: {message}" for message, ok in checks.items() if not ok]
        jobs.append(Job(row["id"], row["naziv"], row["tip"], power, duration, arrival, deadline))

    if errors:
        raise ValueError(f"Neispravni poslovi u fajlu {path.name}:\n"
                         + "\n".join(f"- {error}" for error in errors))
    return jobs
