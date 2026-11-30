"""Generiše skupove AI poslova (simulirano, OP-2) i proverava ih.

- osnovni.csv: 25 poslova sa širokim vremenskim prozorima (scenariji 1 i 2).
- povecan_kratki_rokovi.csv: 50 poslova sa uskim prozorima, rok - dolazak je najviše 2 h
  duži od trajanja (scenario 3).

Snaga 50–250 kW (korak 10 kW), trajanje 1–4 h, tip slučajno izabran. Generator koristi
fiksni seed, pa skripta uvek daje iste poslove. Vremena su u satima od početka perioda (0–24).
"""

import csv
import math
import random
import sys
from pathlib import Path

JOBS_DIR = Path(__file__).resolve().parent.parent / "data" / "jobs"
COLUMNS = ["id", "naziv", "tip", "snaga_kw", "trajanje_h", "dolazak_h", "rok_h"]
TYPES = {"trening": "Trening modela", "batch": "Batch obrada", "evaluacija": "Evaluacija"}
PERIOD_H = 24

# naziv fajla: (broj poslova, seed, najmanja i najveća rezerva rok - dolazak - trajanje [h])
SETS = {
    "osnovni": (25, 1, 4, 12),
    "povecan_kratki_rokovi": (50, 2, 0, 2),
}


def generate(count, seed, slack_min, slack_max):
    rng = random.Random(seed)
    jobs = []
    for i in range(1, count + 1):
        tip = rng.choice(list(TYPES))
        power = rng.randrange(50, 251, 10)
        duration = rng.randint(1, 4)
        slack = rng.randint(slack_min, slack_max)
        arrival = rng.randint(0, PERIOD_H - duration - slack_min)
        deadline = min(PERIOD_H, arrival + duration + slack)
        jobs.append({
            "id": f"AI-{i:03d}",
            "naziv": f"{TYPES[tip]} #{i}",
            "tip": tip,
            "snaga_kw": power,
            "trajanje_h": duration,
            "dolazak_h": arrival,
            "rok_h": deadline,
        })
    return jobs


def parse_field(row, key, cast, kind):
    """Pretvara polje posla u broj (cast = float ili int); ako ne uspe, baca ValueError sa porukom."""
    value = row[key]
    try:
        number = cast(value)
    except (TypeError, ValueError):  # TypeError: polje nedostaje u redu (None)
        number = None
    if number is None or not math.isfinite(number):
        raise ValueError(f"{key} mora biti {kind} (dobijeno '{value}')")
    return number


def validate(path):
    """Vraća listu grešaka za skup poslova u CSV fajlu (prazna lista znači da je skup ispravan)."""
    errors = []
    with path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            return [f"kolone {reader.fieldnames}, očekivano {COLUMNS}"]
        rows = list(reader)
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        errors.append("id poslova nisu jedinstveni")
    for row in rows:
        try:
            power = parse_field(row, "snaga_kw", float, "broj")
            duration, arrival, deadline = (parse_field(row, k, int, "ceo broj")
                                           for k in ("trajanje_h", "dolazak_h", "rok_h"))
        except ValueError as error:
            errors.append(f"{row['id']}: {error}")
            continue  # bez ispravnih brojeva ostale provere ovog posla nemaju smisla
        checks = {
            "tip nije trening/batch/evaluacija": row["tip"] in TYPES,
            "snaga mora biti > 0": power > 0,
            "trajanje mora biti ≥ 1": duration >= 1,
            "dolazak mora biti ≥ 0": arrival >= 0,
            "mora važiti dolazak + trajanje ≤ rok": arrival + duration <= deadline,
            f"rok mora biti ≤ {PERIOD_H}": deadline <= PERIOD_H,
        }
        errors += [f"{row['id']}: {message}" for message, ok in checks.items() if not ok]
    return errors


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova i €
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    ok = True
    for name, params in SETS.items():
        path = JOBS_DIR / f"{name}.csv"
        jobs = generate(*params)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(jobs)
        errors = validate(path)
        ok = ok and not errors
        energy = sum(j["snaga_kw"] * j["trajanje_h"] for j in jobs)
        print(f"{path.name}: {len(jobs)} poslova, ukupno {energy} kWh, "
              f"validacija: {'ispravno' if not errors else 'GREŠKE'}")
        for error in errors:
            print(f"  - {error}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
