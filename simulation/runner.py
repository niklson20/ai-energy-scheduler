"""Jedinstvena ulazna tačka simulacije (tasks/04_scenariji_i_runner.md §4.3).

UI poziva samo run_simulation(params). Oba algoritma rade nad istim ulaznim podacima.
Greške su ValueError sa porukom na srpskom, koju UI prikazuje bez traceback-a.

Provera iz komandne linije:  python -m simulation.runner --scenario visok_solar
"""

import argparse
import copy
import math
import sys
from collections import Counter

from simulation.balance import compute_balance
from simulation.conclusions import conclusion, detailed_analysis
from simulation.data_loader import load_inputs, validate_job
from simulation.formatting import (fmt_eur, fmt_kg, fmt_kw, fmt_pct, fmt_period, fmt_pp,
                                   fmt_time, plural)
from simulation.metrics import compare, compute_metrics
from simulation.models import (HourlyInputs, ScheduledJob, ScheduleResult, SimulationParams,
                               SimulationResult)
from simulation.scenarios import (DEFAULT_MAX_GRID_KW, DEFAULT_PV_INSTALLED_KW, SCENARIOS,
                                  get_scenario)
from simulation.schedulers import greedy_schedule, naive_schedule


def validate(params: SimulationParams, inputs: HourlyInputs) -> None:
    """Proverava limit mreže i poslove za izabrani period; sve greške javlja odjednom."""
    errors = []
    if not math.isfinite(params.max_grid_kw) or params.max_grid_kw <= 0:
        errors.append(f"Maksimalna snaga iz mreže mora biti broj > 0 kW "
                      f"(dobijeno {str(params.max_grid_kw).replace('.', ',')}).")

    # Broj sati perioda je broj redova u periodu (23 ili 25 na dan promene vremena),
    # nikada 24 × broj dana. Rok se ne skraćuje automatski.
    period_hours = len(inputs.timestamps)
    duplicates = [job_id for job_id, count in Counter(j.id for j in params.jobs).items()
                  if count > 1]
    if duplicates:
        errors.append(f"id poslova nisu jedinstveni ({', '.join(duplicates)})")
    for job in params.jobs:
        errors += validate_job(job, period_hours)

    if errors:
        hours = plural(period_hours, "sat", "sata", "sati")
        raise ValueError(f"Neispravni parametri simulacije za period "
                         f"{fmt_period(params.datum_od, params.datum_do)} "
                         f"({period_hours} {hours}):\n" + "\n".join(f"- {e}" for e in errors))


def build_result(algorithm: str, scheduled_jobs: list[ScheduledJob], inputs: HourlyInputs,
                 params: SimulationParams) -> ScheduleResult:
    balance = compute_balance(inputs, scheduled_jobs, params.max_grid_kw)
    return ScheduleResult(algorithm, scheduled_jobs, balance,
                          compute_metrics(balance, scheduled_jobs))


def base_load_warnings(inputs: HourlyInputs, max_grid_kw: float) -> list[str]:
    """Upozorenje ako osnovna potrošnja sama probija limit mreže.

    Broje se sati u kojima je max(0, osnovna(t) − PV(t)) > limit, tj. ista provera koju Greedy
    radi (00_plan.md §1.5, korak 3): u tim satima nijedan posao ne može da radi.
    """
    hours = sum(1 for base, pv in zip(inputs.base_load_kw, inputs.pv_kw)
                if max(0.0, base - pv) > max_grid_kw)
    if hours == 0:
        return []
    return [f"Osnovna potrošnja probija limit mreže u {hours} "
            f"{plural(hours, 'satu', 'sata', 'sati')}."]


def run_simulation(params: SimulationParams) -> SimulationResult:
    """Izvršava naivni i Greedy raspored nad istim ulaznim podacima i istim periodom.

    Čista funkcija: nema globalnog stanja i ne menja params. Rezultat čuva kopiju params,
    da kasnije izmene parametara u UI-ju ne bi menjale već prikazani rezultat.
    """
    params = copy.deepcopy(params)
    inputs = load_inputs(params.datum_od, params.datum_do, params.pv_installed_kw)
    validate(params, inputs)  # poslovi u periodu, pozitivne vrednosti
    naive = build_result("naive", naive_schedule(params.jobs), inputs, params)
    greedy = build_result("greedy", greedy_schedule(params.jobs, inputs, params.max_grid_kw),
                          inputs, params)
    return SimulationResult(params, inputs, naive, greedy,
                            base_load_warnings(inputs, params.max_grid_kw))


# --- Provera iz komandne linije (tasks/04 §4.4) ---

METRIC_ROWS = [  # (naziv, polje u Metrics, format vrednosti)
    ("Ukupan trošak energije", "total_cost_eur", fmt_eur),
    ("Iskorišćenost solarne energije", "solar_utilization_pct", fmt_pct),
    ("Emisija CO₂", "total_co2_kg", fmt_kg),
    ("Vršna snaga iz mreže", "peak_grid_kw", fmt_kw),
    ("Nezavršeni poslovi", "unscheduled_count", str),
]


def _table(rows: list[list[str]]) -> str:
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = ["  ".join(cell.ljust(w) for cell, w in zip(row, widths)).rstrip() for row in rows]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def format_report(result: SimulationResult) -> str:
    """Tekstualni prikaz rezultata: pokazatelji, poslovi, analiza, zaključak, upozorenja."""
    params, inputs = result.params, result.inputs
    naive, greedy = result.naive.metrics, result.greedy.metrics
    changes = compare(naive, greedy)
    scenario = SCENARIOS[params.scenario_id]["naziv"] if params.scenario_id else "Prilagođeno"
    out = [
        f"Scenario: {scenario}",
        f"Period: {fmt_period(params.datum_od, params.datum_do)} ({len(inputs.timestamps)} h)",
        f"Maksimalna snaga iz mreže: {fmt_kw(params.max_grid_kw)}",
        f"Instalisana solarna snaga: {fmt_kw(params.pv_installed_kw)}",
        f"Broj poslova: {len(params.jobs)}",
        "",
        "POKAZATELJI",
    ]
    rows = [["Pokazatelj", "Naivni", "Greedy", "Promena"]]
    for name, key, fmt in METRIC_ROWS:
        change = changes[key]
        if key == "solar_utilization_pct":
            diff = fmt_pp(change.difference)
        else:  # u %; „—“ kada je naivna vrednost 0, npr. 0 nezavršenih poslova (00_plan.md §1.4)
            diff = fmt_pct(change.difference_pct, signed=True)
        rows.append([name, fmt(getattr(naive, key)), fmt(getattr(greedy, key)), diff])
    out +=[_table(rows), "", "POSLOVI (početak; prozor = najranije pokretanje – rok, u satima)"]

    def start_label(start: int | None) -> str:
        if start is None:
            return "—"
        ts = inputs.timestamps[start]
        return fmt_time(ts) if len(set(t.date() for t in inputs.timestamps)) == 1 \
            else f"{ts.strftime('%d.%m.')} {fmt_time(ts)}"

    rows = [["ID", "Naziv", "Snaga", "Trajanje", "Prozor", "Naivni", "Greedy", "Status (Greedy)"]]
    for n, g in zip(result.naive.scheduled_jobs, result.greedy.scheduled_jobs):
        job = n.job
        rows.append([job.id, job.naziv, fmt_kw(job.snaga_kw), f"{job.trajanje_h} h",
                     f"{job.dolazak_h}–{job.rok_h}", start_label(n.start_h),
                     start_label(g.start_h), g.status])
    out += [_table(rows), "", "DETALJNA ANALIZA"]
    out += [f"[{status}] {title} — {text}" for status, title, text in detailed_analysis(result)]
    out += ["", "ZAKLJUČAK", conclusion(result), "", "UPOZORENJA"]
    out += [f"- {w}" for w in result.warnings] or ["- nema"]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    # Tekst sadrži „−“, „₂“ i „€“; na Windows-u preusmeren izlaz bi inače bio cp1252
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Simulacija naivnog i Greedy rasporeda "
                                                 "za jedan od scenarija.")
    parser.add_argument("--scenario", required=True, choices=list(SCENARIOS))
    args = parser.parse_args(argv)
    scenario = get_scenario(args.scenario)
    params = SimulationParams(scenario["datum_od"], scenario["datum_do"], DEFAULT_MAX_GRID_KW,
                              DEFAULT_PV_INSTALLED_KW, args.scenario, scenario["jobs"])
    try:
        result = run_simulation(params)
    except ValueError as error:
        print(f"Greška: {error}", file=sys.stderr)
        return 1
    print(format_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
