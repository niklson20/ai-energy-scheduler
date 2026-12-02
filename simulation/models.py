"""Strukture podataka simulacije (tasks/02_model_i_bilans.md, 2.1).

Vremenski korak je 1 sat, pa je snaga u kW tokom jednog sata isto što i energija u kWh.
Satni nizovi su obične liste iste dužine; indeks je redni broj sata od početka perioda.
"""

from dataclasses import dataclass, field
from datetime import date, datetime

STATUS_SCHEDULED = "raspoređen"
STATUS_UNSCHEDULED = "neraspoređen"


@dataclass
class Job:
    id: str
    naziv: str
    tip: str  # trening, batch ili evaluacija
    snaga_kw: float
    trajanje_h: int
    dolazak_h: int  # najranije pokretanje, sat od početka perioda
    rok_h: int  # posao mora da se završi do ovog sata (početak + trajanje ≤ rok)


@dataclass
class SimulationParams:
    datum_od: date
    datum_do: date  # uključujući i ovaj dan
    max_grid_kw: float
    pv_installed_kw: float  # instalisana solarna snaga, kW (kWp)
    scenario_id: str | None
    jobs: list[Job]


@dataclass
class HourlyInputs:
    timestamps: list[datetime]  # lokalno vreme sa pomakom od UTC, početak sata
    pv_kw: list[float]
    price_eur_per_kwh: list[float]
    co2_g_per_kwh: list[float]
    base_load_kw: list[float]


@dataclass
class ScheduledJob:
    job: Job
    start_h: int | None  # None ako posao nije raspoređen
    status: str  # STATUS_SCHEDULED ili STATUS_UNSCHEDULED


@dataclass
class HourlyBalance:
    load_kw: list[float]
    pv_kw: list[float]
    solar_used_kw: list[float]
    grid_kw: list[float]
    cost_eur: list[float]
    co2_g: list[float]
    limit_exceeded: list[bool]  # grid_kw(t) > max_grid_kw
    max_grid_kw: float


@dataclass
class Metrics:
    total_cost_eur: float
    solar_utilization_pct: float | None  # None ako je Σ PV = 0
    total_co2_kg: float
    peak_grid_kw: float
    unscheduled_count: int
    limit_exceeded_hours: int
    max_limit_excess_kw: float


@dataclass
class ScheduleResult:
    algorithm: str
    scheduled_jobs: list[ScheduledJob]
    balance: HourlyBalance
    metrics: Metrics


@dataclass
class SimulationResult:
    params: SimulationParams
    inputs: HourlyInputs
    naive: ScheduleResult
    greedy: ScheduleResult
    warnings: list[str] = field(default_factory=list)  # upozorenja (ne greške), faza 04 §4.3
