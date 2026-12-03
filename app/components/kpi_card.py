"""KPI kartice Greedy rasporeda, sa poređenjem sa naivnim rasporedom ili bez njega
(tasks/05_ui_osnova.md §5.8, tasks/06_dashboard.md §6.3, tasks/08_rezultati.md §8.2).

Vrednosti su iz SimulationResult, promena i njen smer iz metrics.compare, a format iz formatting.py.
"""

from nicegui import ui

from simulation.formatting import MISSING, fmt_eur, fmt_kg, fmt_kw, fmt_pct, fmt_pp, plural
from simulation.metrics import MetricComparison, compare
from simulation.models import SimulationResult

# polje u Metrics → (naziv, Material ikona, ton kartice, format vrednosti), redosled kao na slikama
KPI = {
    "total_cost_eur": ("Ukupan trošak energije", "sym_o_database", "tone-primary", fmt_eur),
    "total_co2_kg": ("Emisija CO₂", "eco", "tone-optimized", fmt_kg),
    "solar_utilization_pct": ("Iskorišćenost solarne energije", "wb_sunny", "tone-solar", fmt_pct),
    "peak_grid_kw": ("Vršna snaga iz mreže", "bolt", "tone-grid", fmt_kw),
    "unscheduled_count": ("Nezavršeni poslovi", None, None, str),  # ikona i ton zavise od broja
}


def kpi_cards(result: SimulationResult, comparison: bool = True) -> None:
    """Pet KPI kartica u jednom redu; comparison=False je varijanta bez reda poređenja (Rezultati)."""
    with ui.row().classes("kpi-row"):
        for metric in KPI:
            kpi_card(result, metric, comparison)


def kpi_card(result: SimulationResult, metric: str, comparison: bool = True) -> None:
    """KPI kartica za jedan pokazatelj Greedy rasporeda (`metric` je ključ iz KPI)."""
    name, _, _, fmt = KPI[metric]
    value = getattr(result.greedy.metrics, metric)
    icon, tone = kpi_icon(metric, value)

    with ui.row().classes(f"kpi-card {tone}"):
        ui.icon(icon).classes("kpi-icon")
        with ui.column().classes("kpi-body"):
            ui.label(name).classes("kpi-label")
            with ui.row().classes("kpi-value-row"):
                ui.label(fmt(value)).classes("kpi-value")
                if comparison and metric != "unscheduled_count":
                    _change(metric, compare(result.naive.metrics, result.greedy.metrics)[metric])
            if comparison:
                _note(result, metric)


def kpi_icon(metric: str, value: float | None) -> tuple[str, str]:
    """Ikona i ton pokazatelja iz KPI; za Nezavršene poslove zavise od broja (tasks/05 §5.8).
    Isto i na KPI karticama i u Sažetku rezultata na Izveštaju."""
    if metric == "unscheduled_count":
        return ("check_circle", "tone-success") if value == 0 else ("error", "tone-danger")
    _, icon, tone, _ = KPI[metric]
    return icon, tone


def change_display(metric: str, change: MetricComparison) -> tuple[str, str, str | None]:
    """Promena u odnosu na naivni raspored kao (tekst, ton, ikona strelice ili None).

    Zelena ako je povoljna, crvena ako nije, siva bez strelice ako promene nema ili se ne
    računa (00_plan.md §1.4). Iskorišćenost solara je u procentnim poenima, ostalo u %.
    Isto pravilo koriste KPI kartica i badge „Poboljšanje“ na Izveštaju i u PDF-u.
    """
    if metric == "solar_utilization_pct":
        text = fmt_pp(change.difference)  # procentni poeni
    else:
        text = fmt_pct(change.difference_pct, signed=True)
    if change.favorable is None or text == MISSING:
        return text, "tone-muted", None
    arrow = "arrow_downward" if change.difference < 0 else "arrow_upward"
    return text, "tone-success" if change.favorable else "tone-danger", arrow


def _change(metric: str, change: MetricComparison) -> None:
    """Strelica i promena pored vrednosti (change_display)."""
    text, tone, arrow = change_display(metric, change)
    with ui.element("div").classes(f"kpi-change {tone}"):
        if arrow:
            ui.icon(arrow)
        ui.label(text)


def _note(result: SimulationResult, metric: str) -> None:
    """Red ispod vrednosti (tasks/06 §6.3)."""
    naive = result.naive.metrics
    if metric == "total_cost_eur":
        ui.label(f"(vs. naivni raspored: {fmt_eur(naive.total_cost_eur)})").classes("kpi-note")
    elif metric == "total_co2_kg":
        ui.label(f"(vs. naivni: {fmt_kg(naive.total_co2_kg)})").classes("kpi-note")
    elif metric == "unscheduled_count":
        count = result.greedy.metrics.unscheduled_count
        if count == 0:
            with ui.element("div").classes("kpi-note text-tone tone-success"):
                ui.icon("check")
                ui.label("Svi u rokovima")
        else:
            text = f"{count} {plural(count, 'posao', 'posla', 'poslova')} van roka"
            ui.label(text).classes("kpi-note text-tone tone-danger")
