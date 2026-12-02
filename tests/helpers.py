"""Pomoćne funkcije za male ručno zadate primere u testovima."""

from datetime import datetime, timedelta, timezone

from simulation.models import (STATUS_SCHEDULED, STATUS_UNSCHEDULED, HourlyInputs, Job,
                               ScheduledJob)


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
