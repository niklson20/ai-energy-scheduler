"""Dashboard (ruta /, slika docs/UI_slike/dashboard.png, tasks/06_dashboard.md).

Stranica samo slaže zajedničke komponente i poziva funkcije iz app/state.py: parametri se menjaju
isključivo funkcijama stanja, a simulacija se pokreće sa state.run(). Delovi koji zavise od stanja
(badge, period, scenario, dugme, rezultati) su ui.refreshable i prave se ponovo posle izmene.
Polja za kW se ne prave ponovo, da ne bi izgubila fokus dok korisnik kuca.
"""

import asyncio
from collections.abc import Callable

from nicegui import ui

from app import state
from app.components import charts
from app.components.form_controls import (confirm_jobs_replacement, field_label, kw_input,
                                          period_input)
from app.components.kpi_card import kpi_cards
from app.components.page_header import page_header, status_badge
from app.layout import card_header, empty_state, image_slot, page_layout, theme_px
from simulation.conclusions import conclusion
from simulation.data_loader import validate_max_grid_kw, validate_pv_installed_kw
from simulation.models import SimulationResult
from simulation.scenarios import SCENARIOS

TITLE = "Energetski svesno raspoređivanje AI poslova"
SUBTITLE = ("Optimizacija rasporeda za niže troškove, manju emisiju i efikasnije korišćenje "
            "solarne energije")
# naziv kada scenario_id nije postavljen (posle bilo kakve izmene), isti kao na Izveštaju
CUSTOM_SCENARIO = "Prilagođeno"


def param_card(icon: str, label: str) -> ui.column:
    """Jedna od kartica reda parametara: ikona i labela gore, kontrola ispod (tasks/06 §6.2)."""
    with ui.column().classes("card param-card") as box:
        field_label(icon, label)
    return box


def conclusion_card(result: SimulationResult) -> None:
    """Zaključak preko cele širine sa ilustracijom dole desno (tasks/06 §6.8)."""
    with ui.row().classes("card conclusion-card"):
        with ui.column().classes("conclusion-body"):
            card_header("Zaključak", "check_circle")
            ui.label(conclusion(result)).classes("conclusion-text")
        with ui.element("div").classes("conclusion-image"):
            image_slot("zakljucak_kartica.png", theme_px("--conclusion-image-width"),
                       theme_px("--conclusion-image-height"))


@ui.page("/")
def dashboard_page() -> None:
    page_layout("/")
    kw_fields: list[tuple[ui.number, Callable]] = []  # (polje, provera iz simulation/)

    def inputs_valid() -> bool:
        return all(validate(field.value) is None for field, validate in kw_fields)

    # --- delovi koji zavise od stanja ---

    @ui.refreshable
    def status() -> None:
        status_badge(state.status)

    @ui.refreshable
    def period() -> None:
        period_input(state.params.datum_od, state.params.datum_do,
                     lambda od, do: replace_jobs(lambda: state.set_period(od, do)))

    @ui.refreshable
    def scenario() -> None:
        async def picked(event) -> None:
            if event.value is not None:
                # i izbor istog scenarija ponovo postavlja scenario (posle izmena je value None)
                await replace_jobs(lambda: state.select_scenario(event.value))

        select = ui.select({key: s["naziv"] for key, s in SCENARIOS.items()},
                           value=state.params.scenario_id, on_change=picked) \
            .props("outlined dense hide-bottom-space options-dense dropdown-icon=expand_more") \
            .classes("scenario-select")
        if state.params.scenario_id is None:  # „Prilagođeno“ se prikazuje, ali nije opcija
            select.props["display-value"] = CUSTOM_SCENARIO

    @ui.refreshable
    def run_button() -> None:
        running = state.status == state.STATUS_RUNNING
        # color=None: bez Quasar klase bg-primary (!important), boje su iz theme.css
        with ui.button(on_click=start, color=None).props("unelevated no-caps") \
                .classes("btn-primary btn-run") as button:
            if running:
                ui.spinner(size=f"{theme_px('--fs-h3')}px", color=None).classes("btn-spinner")
                ui.label(state.STATUS_RUNNING)
            else:
                ui.icon("play_arrow")
                ui.label("Pokreni simulaciju")
        button.set_enabled(not running and inputs_valid())

    @ui.refreshable
    def results() -> None:
        result = state.last_result
        if result is None:  # pre prve simulacije: bez izmišljenih vrednosti (UI spec. §18)
            empty_state()
            return
        kpi_cards(result)
        with ui.element("div").classes("chart-grid"):
            charts.energy_balance(result)
            charts.price(result)
            charts.gantt(result)
            charts.comparison(result)
        conclusion_card(result)

    # --- akcije ---

    async def replace_jobs(change: Callable[[], None]) -> None:
        """Izmena koja pravi novu listu poslova (izbor scenarija, promena perioda).

        Ako su poslovi ručno menjani, prvo se traži potvrda; na „Ne“ se ništa ne menja, a
        kontrole ponovo prikazuju stare vrednosti (tasks/07 §7.2–7.3).
        """
        if not state.jobs_modified or await confirm_jobs_replacement():
            try:
                change()
            except ValueError as error:  # period van dostupnih podataka; stanje je nepromenjeno
                ui.notify(str(error), type="negative", multi_line=True, classes="notify-lines")
        period.refresh()
        scenario.refresh()

    def kw_changed(setter: Callable[[float], None]) -> Callable[[float], None]:
        def changed(value: float) -> None:
            setter(value)
            scenario.refresh()  # scenario_id je sada None: „Prilagođeno“
        return changed

    async def start() -> None:
        if state.status == state.STATUS_RUNNING or not inputs_valid():
            return  # dvostruki klik: druga simulacija se ne pokreće
        running = asyncio.create_task(state.run())
        await asyncio.sleep(0)  # state.run pre prvog čekanja postavlja status „u toku“
        status.refresh()
        run_button.refresh()
        ok = await running
        status.refresh()
        run_button.refresh()
        if ok:
            results.refresh()
            for warning in state.last_result.warnings:
                ui.notify(warning, type="warning")
        else:  # prethodni rezultati ostaju; poruka bez traceback-a (UI spec. §18)
            ui.notify(state.error, type="negative", multi_line=True, classes="notify-lines")

    # --- stranica ---

    with page_header(TITLE, SUBTITLE):
        status()
        ui.button(icon="sym_o_settings", on_click=lambda: ui.navigate.to("/podesavanja"),
                  color=None).props("flat").classes("btn-square")

    with ui.row().classes("param-row"):
        with param_card("calendar_month", "Period simulacije"):
            period()
        with param_card("bolt", "Maks. snaga iz mreže"):
            field = kw_input(state.params.max_grid_kw, validate_max_grid_kw,
                             kw_changed(state.set_max_grid_kw))
            kw_fields.append((field, validate_max_grid_kw))
        with param_card("solar_power", "Instalisana solarna snaga"):
            field = kw_input(state.params.pv_installed_kw, validate_pv_installed_kw,
                             kw_changed(state.set_pv_installed_kw))
            kw_fields.append((field, validate_pv_installed_kw))
        with param_card("science", "Scenario"):
            scenario()
        with ui.element("div").classes("card run-card"):
            run_button()
    for field, _ in kw_fields:  # dugme je disabled dok je neko polje neispravno
        field.on_value_change(lambda: run_button.refresh())

    results()
