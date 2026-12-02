"""Naivni i Greedy raspored AI poslova (tasks/00_plan.md §1.5, tasks/03_algoritmi.md).

Oba algoritma vraćaju samo raspored (početak i status svakog posla). Bilans i pokazatelje
računaju compute_balance i compute_metrics. Pretpostavlja se da su poslovi ispravni
(dolazak + trajanje ≤ rok ≤ broj sati perioda), jer ih proverava load_jobs.
"""

from simulation.models import (STATUS_SCHEDULED, STATUS_UNSCHEDULED, HourlyInputs, Job,
                               ScheduledJob)

# Razlike u trošku manje od ove smatraju se greškom zaokruživanja (jednak trošak)
COST_TOLERANCE = 1e-9


def naive_schedule(jobs: list[Job]) -> list[ScheduledJob]:
    """Svaki posao počinje odmah po dolasku. Limit mreže se ne proverava;
    prekoračenje se vidi u bilansu (limit_exceeded_hours, max_limit_excess_kw)."""
    return [ScheduledJob(job, job.dolazak_h, STATUS_SCHEDULED) for job in jobs]


def greedy_schedule(jobs: list[Job], inputs: HourlyInputs,
                    max_grid_kw: float) -> list[ScheduledJob]:
    """Pohlepno raspoređivanje: svaki posao dobija najjeftiniji izvodljiv početak."""
    # Opterećenje po satu, za početak samo osnovna potrošnja. Dužina niza je broj sati
    # perioda (može biti 23 ili 25 sati na dan promene vremena).
    load = list(inputs.base_load_kw)
    pv = inputs.pv_kw
    price = inputs.price_eur_per_kwh

    def grid_kw(t: int, extra_kw: float) -> float:
        """Snaga iz mreže u satu t ako se opterećenju doda još extra_kw."""
        return max(0.0, load[t] + extra_kw - pv[t])

    # 1. EDF redosled: raniji rok prvo; kod istog roka veća energija (snaga × trajanje),
    #    pa manji id, da bi rezultat bio deterministički.
    order = sorted(range(len(jobs)), key=lambda i: (jobs[i].rok_h,
                                                    -jobs[i].snaga_kw * jobs[i].trajanje_h,
                                                    jobs[i].id))
    starts: list[int | None] = [None] * len(jobs)

    for i in order:
        job = jobs[i]
        best_start, best_cost = None, 0.0

        # 2. Svi dozvoljeni počeci: s ≥ dolazak i s + trajanje ≤ rok
        for s in range(job.dolazak_h, job.rok_h - job.trajanje_h + 1):
            hours = range(s, s + job.trajanje_h)

            # 3. Početak je izvodljiv samo ako ni u jednom satu mreža ne prelazi limit
            if any(grid_kw(t, job.snaga_kw) > max_grid_kw for t in hours):
                continue

            # 4. Dodatni trošak = Σ (iz_mreže_novo − iz_mreže_staro) × cena.
            #    Deo posla koji pokriva solarni višak ne košta ništa.
            extra_cost = sum((grid_kw(t, job.snaga_kw) - grid_kw(t, 0.0)) * price[t]
                             for t in hours)

            # 5. Uzima se strogo manji trošak, pa kod jednakog troška ostaje raniji početak
            if best_start is None or extra_cost < best_cost - COST_TOLERANCE:
                best_start, best_cost = s, extra_cost

        # 6. Bez izvodljivog početka posao ostaje neraspoređen (starts[i] je None)
        if best_start is not None:
            # 7. Upisuje se termin i ažurira opterećenje pre sledećeg posla
            starts[i] = best_start
            for t in range(best_start, best_start + job.trajanje_h):
                load[t] += job.snaga_kw

    # Rezultat u originalnom redosledu poslova (radi prikaza)
    return [ScheduledJob(job, start,
                         STATUS_UNSCHEDULED if start is None else STATUS_SCHEDULED)
            for job, start in zip(jobs, starts)]
