"""Rezultati (ruta /rezultati, slika docs/zadatak/UI_slike/rezultati_simulacije.jpeg, tasks/08_rezultati.md).

Stranica samo čita stanje (state.status, state.last_result) i slaže iste komponente kao Dashboard,
bez reda parametara, dugmeta za pokretanje i Zaključka. Ispod grafikona je tabela „Raspored
poslova“ sa terminima u oba rasporeda, koju Dashboard nema (tasks/08 §8.6). Simulacija se pokreće
na Dashboard-u ili Podešavanjima, pa stranica sama prati stanje (tasks/08 §8.7): mali tajmer
poredi stanje sa prikazanim i osvežava samo ono što se promenilo.
"""

from nicegui import ui

from app import state
from app.components import charts
from app.components.kpi_card import kpi_cards
from app.components.page_header import page_header, status_badge
from app.layout import card, empty_state, page_layout
from simulation.formatting import MISSING
from simulation.models import ScheduledJob, SimulationResult

TITLE = "Rezultati simulacije"
CHECK_INTERVAL_S = 0.5  # koliko često stranica proverava stanje (tasks/08 §8.7)

# kolone tabele rasporeda (tasks/08 §8.6); prvih pet su iste kao na Podešavanjima (job_cells)
SCHEDULE_COLUMNS = [
    {"name": "naziv", "label": "Naziv posla", "field": "naziv", "align": "left"},
    {"name": "tip", "label": "Tip", "field": "tip", "align": "left"},
    {"name": "snaga", "label": "Snaga (kW)", "field": "snaga", "align": "left"},
    {"name": "dolazak", "label": "Najranije pokretanje", "field": "dolazak", "align": "left"},
    {"name": "rok", "label": "Rok", "field": "rok", "align": "left"},
    {"name": "naivni", "label": "Naivni raspored", "field": "naivni", "align": "left"},
    {"name": "greedy", "label": "Greedy raspored", "field": "greedy", "align": "left"},
    {"name": "status", "label": "Status", "field": "status", "align": "left"},
]


def _term(item: ScheduledJob, result: SimulationResult) -> str:
    if item.start_h is None:  # neraspoređen posao nema termin
        return MISSING
    return charts.term(result.inputs, item.start_h, item.job.trajanje_h)


def schedule_table(result: SimulationResult) -> None:
    """Termin svakog posla u naivnom i Greedy rasporedu, redosledom kao u Gantt-u (tasks/08 §8.6)."""
    naive = {item.job.id: item for item in result.naive.scheduled_jobs}
    rows = [{
        "id": item.job.id,
        **charts.job_cells(item.job, result.inputs),
        "naivni": _term(naive[item.job.id], result),
        "greedy": _term(item, result),
        "status": charts.status_badge_cell(item.status),
    } for item in charts.schedule_order(result.greedy.scheduled_jobs)]
    with card("Raspored poslova", "table_chart"):
        # iste klase i props kao tabela poslova na Podešavanjima (00_plan.md §1.9)
        table = ui.table(columns=SCHEDULE_COLUMNS, rows=rows, row_key="id") \
            .props("flat hide-bottom").classes("job-table")
        charts.add_job_type_badge_slot(table, "tip")
        charts.add_status_badge_slot(table, "status")


@ui.page("/rezultati")
def results_page() -> None:
    page_layout("/rezultati")  # prikazuje i upozorenja posle simulacije na Podešavanjima

    # ono što je trenutno prikazano, da bi tajmer prepoznao promenu
    shown = {"status": state.status, "result": state.last_result}

    # --- delovi koji zavise od stanja ---

    @ui.refreshable
    def status() -> None:
        status_badge(shown["status"])

    @ui.refreshable
    def results() -> None:
        result = shown["result"]
        if result is None:  # pre prve simulacije: bez izmišljenih vrednosti (UI spec. §18)
            empty_state()
            return
        kpi_cards(result, comparison=False)
        charts.chart_grid(result)
        schedule_table(result)

    def check() -> None:
        """Promena statusa osvežava samo badge, a nov rezultat KPI kartice, grafikone i tabelu.

        Rezultat se poredi identitetom: svaka simulacija daje nov objekat, a poređenje celog
        rezultata sa == bi bilo sporo. Kod greške se menja samo status, pa prethodni rezultati ostaju.
        """
        if state.status != shown["status"]:
            shown["status"] = state.status
            status.refresh()
        if state.last_result is not shown["result"]:
            shown["result"] = state.last_result
            results.refresh()

    # --- stranica ---

    with page_header(TITLE):
        status()

    results()
    ui.timer(CHECK_INTERVAL_S, check)
