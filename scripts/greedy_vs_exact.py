"""Poredi Greedy sa potpunom pretragom termina za scenarije u kojima Greedy ne pokreće sve poslove.

- nizak_solar: traži raspored koji ispod limita mreže pokreće SVE poslove
  (pretraga sa vraćanjem: prvo posao sa najmanje mogućih termina, uz proveru da svaki
  preostali posao još ima bar jedan termin).
- mnogo_poslova: traži najveći broj poslova koji staje ispod limita (grananje i
  ograničavanje; gornja granica je broj već raspoređenih plus broj poslova koji još imaju termin).

Obe pretrage su potpune i determinističke. Termin je izvodljiv po istom pravilu kao u Greedy-ju
(simulation/schedulers.py, korak 3): ni u jednom satu posla snaga iz mreže ne prelazi limit.
Koriste se podrazumevani parametri (limit 1.000 kW, solarna elektrana 1.500 kW).
Druga pretraga traje oko dva minuta.

Pokretanje iz korena projekta:  python scripts/greedy_vs_exact.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from simulation.balance import compute_balance  # noqa: E402
from simulation.data_loader import load_inputs  # noqa: E402
from simulation.metrics import compute_metrics  # noqa: E402
from simulation.models import STATUS_SCHEDULED, HourlyInputs, Job, ScheduledJob  # noqa: E402
from simulation.scenarios import (DEFAULT_MAX_GRID_KW, DEFAULT_PV_INSTALLED_KW,  # noqa: E402
                                  get_scenario)
from simulation.schedulers import greedy_schedule  # noqa: E402

LIMIT = DEFAULT_MAX_GRID_KW


class Search:
    """Opterećenje po satu i provera izvodljivosti termina, zajednički za obe pretrage."""

    def __init__(self, inputs: HourlyInputs):
        self.load = list(inputs.base_load_kw)
        self.pv = inputs.pv_kw

    def starts(self, job: Job) -> list[int]:
        """Izvodljivi počeci posla uz trenutno opterećenje."""
        return [s for s in range(job.dolazak_h, job.rok_h - job.trajanje_h + 1)
                if all(max(0.0, self.load[t] + job.snaga_kw - self.pv[t]) <= LIMIT
                       for t in range(s, s + job.trajanje_h))]

    def place(self, job: Job, start: int, sign: int) -> None:
        for t in range(start, start + job.trajanje_h):
            self.load[t] += sign * job.snaga_kw


def schedule_all(jobs: list[Job], inputs: HourlyInputs) -> dict[str, int] | None:
    """Raspored svih poslova ispod limita (id → početak) ili None ako ne postoji."""
    search, assignment = Search(inputs), {}

    def solve(remaining: list[Job]) -> bool:
        if not remaining:
            return True
        options = {job.id: search.starts(job) for job in remaining}
        if any(not starts for starts in options.values()):
            return False
        job = min(remaining, key=lambda j: (len(options[j.id]), -j.snaga_kw * j.trajanje_h, j.id))
        rest = [j for j in remaining if j.id != job.id]
        for start in options[job.id]:
            search.place(job, start, +1)
            assignment[job.id] = start
            if solve(rest):
                return True
            search.place(job, start, -1)
            del assignment[job.id]
        return False

    return dict(assignment) if solve(list(jobs)) else None


def max_scheduled(jobs: list[Job], inputs: HourlyInputs) -> int:
    """Najveći broj poslova koji može da se rasporedi ispod limita."""
    search, best = Search(inputs), [0]

    def solve(remaining: list[Job], placed: int) -> None:
        best[0] = max(best[0], placed)
        options = {job.id: search.starts(job) for job in remaining}
        # posao bez termina ostaje bez njega i dalje, jer opterećenje samo raste
        alive = [job for job in remaining if options[job.id]]
        if placed + len(alive) <= best[0]:
            return
        job = min(alive, key=lambda j: (len(options[j.id]), -j.snaga_kw * j.trajanje_h, j.id))
        rest = [j for j in alive if j.id != job.id]
        for start in options[job.id]:
            search.place(job, start, +1)
            solve(rest, placed + 1)
            search.place(job, start, -1)
        solve(rest, placed)  # posao ostaje neraspoređen

    solve(list(jobs), 0)
    return best[0]


def scenario(scenario_id: str) -> tuple[list[Job], HourlyInputs, int]:
    sc = get_scenario(scenario_id)
    inputs = load_inputs(sc["datum_od"], sc["datum_do"], DEFAULT_PV_INSTALLED_KW)
    greedy = greedy_schedule(sc["jobs"], inputs, LIMIT)
    return sc["jobs"], inputs, sum(1 for s in greedy if s.start_h is not None)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")

    jobs, inputs, greedy_count = scenario("nizak_solar")
    found = schedule_all(jobs, inputs)
    print(f"nizak_solar: Greedy pokreće {greedy_count} od {len(jobs)} poslova.")
    if found is None:
        print("  Raspored svih poslova ispod limita ne postoji.")
    else:
        scheduled = [ScheduledJob(job, found[job.id], STATUS_SCHEDULED) for job in jobs]
        metrics = compute_metrics(compute_balance(inputs, scheduled, LIMIT), scheduled)
        print(f"  Postoji raspored svih {len(jobs)} poslova ispod limita "
              f"(vršna snaga iz mreže {metrics.peak_grid_kw:.0f} kW, "
              f"sati iznad limita: {metrics.limit_exceeded_hours}).")

    jobs, inputs, greedy_count = scenario("mnogo_poslova")
    print(f"mnogo_poslova: Greedy pokreće {greedy_count} od {len(jobs)} poslova.")
    print(f"  Najviše poslova ispod limita: {max_scheduled(jobs, inputs)} od {len(jobs)}.")


if __name__ == "__main__":
    main()
