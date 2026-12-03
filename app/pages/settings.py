"""Podešavanja (ruta /podesavanja, slika docs/UI_slike/podesavanja.jpeg, tasks/07_podesavanja.md).

Stranica menja parametre i poslove isključivo funkcijama iz app/state.py i pokreće simulaciju
dugmetom iz form_controls.py (isto kao na Dashboard-u). Kontrole parametara su iste kao na
Dashboard-u. Pravila za posao su u simulation/data_loader.py (job_field_errors); dijalog samo
prikazuje njihove poruke ispod polja, sa nazivima polja iz UI-ja (job_errors). Sekcija „Ograničenja i opcije“ sa slike se ne pravi
(00_plan.md §1.7).
"""

from collections.abc import Callable

from nicegui import ui

from app import state
from app.components.charts import (JOB_TYPES, add_job_type_badge_slot, hour_start,
                                   job_type_badge_cell)
from app.components.form_controls import (confirm, field_label, kw_input, period_input,
                                          replace_jobs, run_button)
from app.components.page_header import page_header
from app.layout import card, card_header, page_layout
from simulation.data_loader import (job_field_errors, load_inputs, validate_max_grid_kw,
                                    validate_pv_installed_kw)
from simulation.formatting import fmt_datetime, fmt_kw
from simulation.models import HourlyInputs, Job
from simulation.scenarios import SCENARIOS

TITLE = "Podešavanja"
SUBTITLE = "Definišite ulazne podatke i parametre simulacije"

# scenario → (Material ikona, ton boje ikone), tasks/07 §7.3
SCENARIO_ICONS = {
    "visok_solar": ("wb_sunny", "tone-solar"),
    "nizak_solar": ("sym_o_partly_cloudy_day", "tone-secondary"),
    "mnogo_poslova": ("sym_o_stacks", "tone-secondary"),
}

# kolone tabele poslova (tasks/07 §7.4); vrednosti pravi job_row
JOB_COLUMNS = [
    {"name": "naziv", "label": "Naziv posla", "field": "naziv", "align": "left"},
    {"name": "tip", "label": "Tip", "field": "tip", "align": "left"},
    {"name": "snaga", "label": "Snaga (kW)", "field": "snaga", "align": "left"},
    {"name": "trajanje", "label": "Trajanje", "field": "trajanje", "align": "left"},
    {"name": "dolazak", "label": "Najranije pokretanje", "field": "dolazak", "align": "left"},
    {"name": "rok", "label": "Rok", "field": "rok", "align": "left"},
    {"name": "akcije", "label": "Akcije", "field": "id", "align": "right"},
]
# polja vremena: ako posao ima grešku u njima, ćelija umesto vremena prikazuje crveno „—“, a poruka
# je u tooltip-u (odluka autora): hour_start ne razlikuje sat posle kraja perioda od samog kraja
TIME_CELLS = {"dolazak": "dolazak_h", "rok": "rok_h"}
TIME_CELL_SLOT = """
    <q-td :props="props">
        <span v-if="props.row.greske.{field}" class="cell-error">
            <q-icon name="error_outline" />—
            <q-tooltip>{{{{ props.row.greske.{field} }}}}</q-tooltip>
        </span>
        <span v-else>{{{{ props.value }}}}</span>
    </q-td>"""
ACTIONS_SLOT = """
    <q-td :props="props">
        <div class="row-actions">
            <q-btn flat dense icon="edit" class="btn-icon tone-primary"
                   @click="() => $parent.$emit('edit', props.row.id)" />
            <q-btn flat dense icon="delete" class="btn-icon tone-danger"
                   @click="() => $parent.$emit('delete', props.row.id)" />
        </div>
    </q-td>"""

# Poruke o greškama posla koje vidi korisnik (tasks/07 §7.4, odluka autora): nazivi polja su isti
# kao labele dijaloga, a ne interni nazivi iz CSV-a. Pravila su i dalje u simulation/.
JOB_FIELD_LABELS = {"snaga_kw": "snaga", "trajanje_h": "trajanje",
                    "dolazak_h": "najranije pokretanje", "rok_h": "rok"}
# prazna padajuća lista: poruka kaže šta treba uraditi
CHOOSE_MESSAGES = {"tip": "Izaberite tip", "dolazak_h": "Izaberite najranije pokretanje",
                   "rok_h": "Izaberite rok"}

# polja dijaloga za posao (iste kontrole i klase kao polja parametara)
FIELD_PROPS = "outlined dense hide-bottom-space no-error-icon"
SELECT_PROPS = FIELD_PROPS + " options-dense dropdown-icon=expand_more"


def period_inputs() -> HourlyInputs:
    """Satne vremenske oznake izabranog perioda (23 ili 25 sati na dan promene vremena)."""
    return load_inputs(state.params.datum_od, state.params.datum_do, 0.0)


def capitalized(message: str | None) -> str | None:
    """Poruka iz simulation/ počinje malim slovom; ispod polja i u tooltip-u počinje velikim."""
    return message[:1].upper() + message[1:] if message else message


def job_errors(job: Job, inputs: HourlyInputs) -> dict[str, str]:
    """Greške posla po polju, za dijalog i tabelu (tasks/07 §7.4).

    Da li polje ima grešku određuje job_field_errors; ovde se bira samo tekst: nazivi polja kao u
    dijalogu, „Izaberite …“ za praznu padajuću listu i kraj perioda kao datum, a ne broj sati.
    """
    hours = len(inputs.timestamps)
    errors = job_field_errors(job, hours, JOB_FIELD_LABELS)
    for key, message in CHOOSE_MESSAGES.items():
        if key in errors and getattr(job, key) is None:
            errors[key] = message
    if "rok_h" in errors and isinstance(job.rok_h, int) and job.rok_h > hours:
        end = fmt_datetime(hour_start(inputs, hours))
        errors["rok_h"] = f"Rok je posle kraja perioda ({end})"
    return {key: capitalized(message) for key, message in errors.items()}


def job_row(job: Job, inputs: HourlyInputs) -> dict:
    """Red tabele: vrednosti formatirane funkcijama iz simulation/formatting.py."""
    errors = job_errors(job, inputs)
    return {
        "id": job.id,
        "naziv": job.naziv,
        "tip": job_type_badge_cell(job.tip),
        "snaga": fmt_kw(job.snaga_kw).removesuffix(" kW"),  # jedinica je u zaglavlju kolone
        "trajanje": f"{job.trajanje_h} h",
        "dolazak": fmt_datetime(hour_start(inputs, job.dolazak_h)),
        "rok": fmt_datetime(hour_start(inputs, job.rok_h)),  # kraj dana: sledeći dan 00:00
        "greske": {key: errors[key] for key in TIME_CELLS.values() if key in errors},
    }


async def job_dialog(job: Job | None) -> Job | None:
    """Dijalog „Dodaj posao“ (job = None) ili „Izmeni posao“; vraća posao ili None (Otkaži).

    Najranije pokretanje i rok biraju se iz punih sati izabranog perioda. Ključ opcije je sat od
    početka perioda (int), pa dani sa 23 i 25 sati rade sami. Rok može biti i kraj perioda, koji se
    ispisuje kao početak sledećeg dana. Vrednost koje nema među opcijama (npr. rok 24 na dan sa
    23 sata) ne obara dijalog: polje počinje prazno, a poruka ispod njega je o stvarnoj vrednosti.
    Greške su iz job_errors (pravila iz job_field_errors); „Sačuvaj“ ne vraća posao dok ih ima.
    """
    inputs = period_inputs()
    hours = len(inputs.timestamps)
    starts = {h: fmt_datetime(hour_start(inputs, h)) for h in range(hours)}
    ends = {h: fmt_datetime(hour_start(inputs, h)) for h in range(1, hours + 1)}
    original = job or Job("", "", None, None, None, None, None)
    # polja čija se greška prikazuje: pri izmeni sva, a kod novog posla tek kada se polje menja
    shown: set[str] = set()

    def whole(value):
        """Polje za broj vraća i 4.0; ceo broj se predaje kao int (validate_job odbija 4.0)."""
        return int(value) if isinstance(value, float) and value.is_integer() else value

    def current() -> Job:
        return Job(original.id, naziv.value, tip.value, snaga.value, whole(trajanje.value),
                   original.dolazak_h if dolazak.value is None else dolazak.value,
                   original.rok_h if rok.value is None else rok.value)

    def show_errors() -> None:
        errors = job_errors(current(), inputs)
        for key, field in fields.items():
            if key in shown:
                field.error = errors.get(key)

    def changed(key: str) -> Callable[[], None]:
        def handler() -> None:
            shown.add(key)
            show_errors()  # i ostala prikazana polja: rok zavisi od dolaska i trajanja
        return handler

    def save() -> None:
        shown.update(fields)
        show_errors()
        new = current()
        if not job_errors(new, inputs):
            dialog.submit(new)

    def field_box(label: str, wide: bool = False) -> ui.column:
        box = ui.column().classes("job-field" + (" job-field-wide" if wide else ""))
        with box:
            ui.label(label).classes("field-label")
        return box

    with ui.dialog() as dialog, ui.card().classes("dialog-card"):
        ui.label("Izmeni posao" if job else "Dodaj posao").classes("card-title")
        with ui.element("div").classes("job-form"):
            with field_box("Naziv posla", wide=True):
                naziv = ui.input(value=original.naziv).props(FIELD_PROPS)
            with field_box("Tip", wide=True):
                tip = ui.select({key: name for key, (name, _, _) in JOB_TYPES.items()},
                                value=original.tip if original.tip in JOB_TYPES else None) \
                    .props(SELECT_PROPS)
            with field_box("Snaga"):
                snaga = kw_input(original.snaga_kw, lambda _: None, lambda _: None)
            with field_box("Trajanje"):
                trajanje = kw_input(original.trajanje_h, lambda _: None, lambda _: None, unit="h") \
                    .props("step=1")
            with field_box("Najranije pokretanje"):
                dolazak = ui.select(starts, value=original.dolazak_h
                                    if original.dolazak_h in starts else None).props(SELECT_PROPS)
            with field_box("Rok"):
                rok = ui.select(ends, value=original.rok_h if original.rok_h in ends else None) \
                    .props(SELECT_PROPS)
        with ui.row().classes("dialog-actions"):
            # color=None: bez Quasar klase bg-primary (!important), boje su iz theme.css
            ui.button("Otkaži", on_click=lambda: dialog.submit(None), color=None) \
                .props("flat no-caps").classes("btn-outline")
            ui.button("Sačuvaj", on_click=save, color=None) \
                .props("unelevated no-caps").classes("btn-primary")

    fields = {"naziv": naziv, "tip": tip, "snaga_kw": snaga, "trajanje_h": trajanje,
              "dolazak_h": dolazak, "rok_h": rok}
    for key, field in fields.items():
        field.without_auto_validation()  # greške postavlja show_errors, za ceo posao odjednom
        field.on_value_change(changed(key))
    if job:  # izmena: odmah se vide greške postojećeg posla (npr. rok posle kraja perioda)
        shown.update(fields)
        show_errors()

    result = await dialog
    dialog.delete()
    return result


@ui.page("/podesavanja")
def settings_page() -> None:
    page_layout("/podesavanja")

    # --- delovi koji zavise od stanja ---

    @ui.refreshable
    def period() -> None:
        period_input(state.params.datum_od, state.params.datum_do,
                     lambda od, do: change_jobs(lambda: state.set_period(od, do)))

    @ui.refreshable
    def scenarios() -> None:
        """Tri kartice-opcije; posle bilo kakve izmene (scenario_id None) nijedna nije istaknuta."""
        with ui.element("div").classes("scenario-options"):
            for key, scenario in SCENARIOS.items():
                selected = key == state.params.scenario_id
                icon, tone = SCENARIO_ICONS[key]
                # i klik na poslednji izabrani scenario ponovo postavlja scenario
                with ui.element("div").classes("scenario-option" + (" selected" if selected else "")) \
                        .on("click", lambda key=key: change_jobs(lambda: state.select_scenario(key))):
                    ui.icon("radio_button_checked" if selected else "radio_button_unchecked") \
                        .classes("scenario-radio")
                    ui.icon(icon).classes(f"scenario-icon {tone}")
                    with ui.column().classes("scenario-text"):
                        ui.label(scenario["naziv"]).classes("scenario-title")
                        ui.label(scenario["opis"]).classes("scenario-description")

    def update_table() -> None:
        """Svi poslovi perioda, uključujući kopije za svaki dan, po najranijem pokretanju."""
        inputs = period_inputs()
        jobs = sorted(state.params.jobs, key=lambda job: job.dolazak_h)
        table.update_rows([job_row(job, inputs) for job in jobs])

    # --- akcije ---

    def jobs_changed() -> None:
        update_table()
        scenarios.refresh()  # scenario_id je sada None: nijedna opcija nije istaknuta

    async def change_jobs(change: Callable[[], None]) -> None:
        """Izbor scenarija ili promena perioda, uz potvrdu ako su poslovi ručno menjani."""
        await replace_jobs(change)
        period.refresh()  # i na „Ne“: kontrole ponovo prikazuju vrednosti iz stanja
        jobs_changed()

    def kw_changed(setter: Callable[[float], None]) -> Callable[[float], None]:
        def changed(value: float) -> None:
            setter(value)
            scenarios.refresh()
        return changed

    def find_job(job_id: str) -> Job:
        return next(job for job in state.params.jobs if job.id == job_id)

    async def add_job() -> None:
        job = await job_dialog(None)
        if job:
            state.add_job(job)
            jobs_changed()

    async def edit_job(job_id: str) -> None:
        job = await job_dialog(find_job(job_id))
        if job:
            state.update_job(job_id, job)
            jobs_changed()

    async def delete_job(job_id: str) -> None:
        job = find_job(job_id)
        if await confirm(f"Da li želite da obrišete posao „{job.naziv}“ ({job.id})?"):
            state.delete_job(job_id)
            jobs_changed()

    def simulation_done() -> None:
        """Uspešna simulacija: prelazak na Rezultate. ui.notify bi se pri prelasku izgubio, pa
        upozorenja prikazuje sledeća stranica (page_layout)."""
        state.queue_warnings(state.last_result.warnings)
        ui.navigate.to("/rezultati")

    # --- stranica ---

    page_header(TITLE, SUBTITLE)

    with card("Osnovni parametri", "sym_o_settings"):
        with ui.row().classes("param-columns"):
            with ui.column().classes("param-column"):
                field_label("calendar_month", "Period simulacije")
                period()
            with ui.column().classes("param-column"):
                field_label("bolt", "Maksimalna snaga iz mreže")
                grid = kw_input(state.params.max_grid_kw, validate_max_grid_kw,
                                kw_changed(state.set_max_grid_kw))
            with ui.column().classes("param-column"):
                field_label("solar_power", "Instalisana solarna snaga")
                pv = kw_input(state.params.pv_installed_kw, validate_pv_installed_kw,
                              kw_changed(state.set_pv_installed_kw))

    with card("Izbor scenarija", "sym_o_science"):
        scenarios()

    with card():
        with card_header("Lista AI poslova", "layers"):
            ui.button("Dodaj posao", icon="add", on_click=add_job, color=None) \
                .props("flat no-caps").classes("btn-outline")
        table = ui.table(columns=JOB_COLUMNS, rows=[], row_key="id") \
            .props("flat hide-bottom").classes("job-table")
        add_job_type_badge_slot(table, "tip")
        for column, field in TIME_CELLS.items():
            table.add_slot(f"body-cell-{column}", TIME_CELL_SLOT.format(field=field))
        table.add_slot("body-cell-akcije", ACTIONS_SLOT)
        table.on("edit", lambda event: edit_job(event.args))
        table.on("delete", lambda event: delete_job(event.args))
        update_table()

    with ui.row().classes("run-row"):
        with ui.element("div").classes("run-slot"):
            run_button([grid, pv], on_success=simulation_done)
