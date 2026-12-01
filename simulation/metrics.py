"""Pokazatelji rasporeda i poređenje dva rasporeda (tasks/00_plan.md §1.4)."""

import math
from dataclasses import dataclass

from simulation.models import STATUS_UNSCHEDULED, HourlyBalance, Metrics, ScheduledJob

# pokazatelj iz §1.4 → da li je veća vrednost bolja
HIGHER_IS_BETTER = {
    "total_cost_eur": False,
    "solar_utilization_pct": True,
    "total_co2_kg": False,
    "peak_grid_kw": False,
    "unscheduled_count": False,
}


def compute_metrics(balance: HourlyBalance, scheduled_jobs: list[ScheduledJob]) -> Metrics:
    total_pv = sum(balance.pv_kw)
    utilization = sum(balance.solar_used_kw) / total_pv * 100 if total_pv > 0 else None
    excess = [g - balance.max_grid_kw for g in balance.grid_kw if g > balance.max_grid_kw]
    return Metrics(
        total_cost_eur=sum(balance.cost_eur),
        solar_utilization_pct=utilization,
        total_co2_kg=sum(balance.co2_g) / 1000,
        peak_grid_kw=max(balance.grid_kw),
        unscheduled_count=sum(1 for s in scheduled_jobs if s.status == STATUS_UNSCHEDULED),
        limit_exceeded_hours=len(excess),
        max_limit_excess_kw=max(excess, default=0.0),
    )


@dataclass
class MetricComparison:
    naive: float | None
    greedy: float | None
    difference: float | None  # greedy − naive; za iskorišćenost solara u procentnim poenima
    difference_pct: float | None  # None za iskorišćenost solara i kada je naivna vrednost 0
    favorable: bool | None  # None ako nema promene ili se ne može uporediti


def compare(naive: Metrics, greedy: Metrics) -> dict[str, MetricComparison]:
    """Promena svakog pokazatelja iz §1.4 kod Greedy rasporeda u odnosu na naivni."""
    result = {}
    for name, higher_is_better in HIGHER_IS_BETTER.items():
        a, b = getattr(naive, name), getattr(greedy, name)
        if a is None or b is None:
            result[name] = MetricComparison(a, b, None, None, None)
            continue
        difference = b - a
        if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9):  # razlika samo od zaokruživanja
            favorable = None
        else:
            favorable = (difference > 0) == higher_is_better
        if name == "solar_utilization_pct" or a == 0:
            difference_pct = None
        else:
            difference_pct = difference / a * 100
        result[name] = MetricComparison(a, b, difference, difference_pct, favorable)
    return result
