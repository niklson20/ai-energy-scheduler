"""Pomoćne funkcije za male ručno zadate primere u testovima."""

from datetime import datetime, timedelta, timezone

from simulation.models import (STATUS_SCHEDULED, STATUS_UNSCHEDULED, HourlyInputs, Job,
                               ScheduledJob, SimulationParams, SimulationResult)
from simulation.runner import base_load_warnings, build_result
from simulation.schedulers import greedy_schedule, naive_schedule


def make_inputs(pv, price, co2, base):
    start = datetime(2023, 6, 13, tzinfo=timezone(timedelta(hours=2)))
    timestamps = [start + timedelta(hours=h) for h in range(len(base))]
    return HourlyInputs(timestamps, list(pv), list(price), list(co2), list(base))


def make_job(job_id, power, duration, arrival, deadline):
    return Job(job_id, f"Posao {job_id}", "batch", power, duration, arrival, deadline)


def scheduled(job_id, power, duration, start):
    job = Job(job_id, f"Posao {job_id}", "batch", power, duration, 0, 24)
    status = STATUS_UNSCHEDULED if start is None else STATUS_SCHEDULED
    return ScheduledJob(job, start, status)


def simulate(inputs, jobs, max_grid_kw):
    """Isto što i run_simulation, ali nad malim ručno zadatim ulazima (bez učitavanja podataka)."""
    day = inputs.timestamps[0].date()
    params = SimulationParams(day, day, max_grid_kw, 0.0, None, list(jobs))
    naive = build_result("naive", naive_schedule(params.jobs), inputs, params)
    greedy = build_result("greedy", greedy_schedule(params.jobs, inputs, max_grid_kw), inputs,
                          params)
    return SimulationResult(params, inputs, naive, greedy, base_load_warnings(inputs, max_grid_kw))
