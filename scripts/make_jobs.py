"""Generiše skupove AI poslova (simulirano, OP-2) i proverava ih.

- osnovni.csv: 25 poslova sa širokim vremenskim prozorima (scenariji 1 i 2).
- povecan_kratki_rokovi.csv: 50 poslova sa uskim prozorima, rok - dolazak je najviše 2 h
  duži od trajanja (scenario 3).

Snaga 50–250 kW (korak 10 kW), trajanje 1–4 h, tip slučajno izabran. Generator koristi
fiksni seed, pa skripta uvek daje iste poslove. Vremena su u satima od početka perioda (0–24).
"""

import csv
import random
import sys
from pathlib import Path

# skripta se pokreće kao `python scripts/make_jobs.py`, pa koren projekta nije na sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from simulation.data_loader import load_jobs  # jedino mesto validacije poslova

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
        try:
            load_jobs(path, period_hours=PERIOD_H)
            error = None
        except ValueError as e:
            error = e
        ok = ok and error is None
        energy = sum(j["snaga_kw"] * j["trajanje_h"] for j in jobs)
        print(f"{path.name}: {len(jobs)} poslova, ukupno {energy} kWh, "
              f"validacija: {'ispravno' if error is None else 'GREŠKE'}")
        if error is not None:
            print(error)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
