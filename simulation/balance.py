"""Energetski bilans po satu (tasks/00_plan.md §1.3).

opterećenje(t)      = osnovna(t) + Σ snaga poslova koji rade u satu t
solar_iskorišćen(t) = min(PV(t), opterećenje(t))
iz_mreže(t)         = max(0, opterećenje(t) − PV(t))
trošak(t)           = iz_mreže(t) [kWh] × cena(t) [€/kWh]
CO₂(t)              = iz_mreže(t) [kWh] × faktor(t) [g/kWh]

Višak PV se gubi (nema baterije ni izvoza) i ne smanjuje trošak.
"""

from simulation.models import HourlyBalance, HourlyInputs, ScheduledJob


def compute_balance(inputs: HourlyInputs, scheduled_jobs: list[ScheduledJob],
                    max_grid_kw: float) -> HourlyBalance:
    hours = len(inputs.timestamps)
    jobs_kw = [0.0] * hours
    for scheduled in scheduled_jobs:
        start = scheduled.start_h
        if start is None:  # neraspoređen posao ne troši energiju
            continue
        end = start + scheduled.job.trajanje_h  # posao radi u satima start … end − 1
        if start < 0 or end > hours:
            raise ValueError(f"Posao {scheduled.job.id} (početak u satu {start}, trajanje "
                             f"{scheduled.job.trajanje_h} h) izlazi van perioda od {hours} sati.")
        for t in range(start, end):
            jobs_kw[t] += scheduled.job.snaga_kw

    load = [base + jobs for base, jobs in zip(inputs.base_load_kw, jobs_kw)]
    solar_used = [min(pv, ld) for pv, ld in zip(inputs.pv_kw, load)]
    grid = [max(0.0, ld - pv) for pv, ld in zip(inputs.pv_kw, load)]
    # korak je 1 h, pa je iz_mreže [kW] × 1 h = energija [kWh]
    cost = [g * price for g, price in zip(grid, inputs.price_eur_per_kwh)]
    co2 = [g * factor for g, factor in zip(grid, inputs.co2_g_per_kwh)]
    exceeded = [g > max_grid_kw for g in grid]
    return HourlyBalance(load, list(inputs.pv_kw), solar_used, grid, cost, co2, exceeded,
                         max_grid_kw)
