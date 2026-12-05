"""Izveštaj (ruta /izvestaj, slika docs/zadatak/UI_slike/izvestaj_simulacije.jpeg, tasks/09_izvestaj.md).

Stranica samo čita state.last_result i prikazuje ga u sekcijama 9.2–9.7. Naslovi, labele i
redovi sekcija su u funkcijama ovog modula, a PDF (app/report_pdf.py) ih koristi istim redom,
pa su stranica i PDF uvek isti. Tekstovi su iz simulation/conclusions.py, a nazivi, ikone,
boje i format pokazatelja iz rečnika KPI (app/components/kpi_card.py).

Simulacija se pokreće na Dashboard-u ili Podešavanjima, pa stranica prati stanje kao Rezultati
(tasks/08 §8.7): tajmer poredi rezultat sa prikazanim i osvežava stranicu samo kada se promeni.
"""

from nicegui import ui

from app import state
from app.components.kpi_card import KPI, change_display, kpi_icon
from app.components.page_header import page_header
from app.layout import card, empty_state, image_slot, page_layout, theme_px
from simulation.conclusions import (STATUS_OK, CostChange, conclusion, cost_change,
                                    detailed_analysis)
from simulation.formatting import MISSING, fmt_period
from simulation.metrics import compare
from simulation.models import SimulationResult

TITLE = "Izveštaj simulacije"
SUBTITLE = "Pregled rezultata i ostvarenih ušteda"
DOWNLOAD_LABEL = "Preuzmi PDF"
CHECK_INTERVAL_S = 0.5  # koliko često stranica proverava stanje (tasks/09 §9.9)

# naslovi sekcija (tasks/09 §9.2–9.7), isti na stranici i u PDF-u
INFO_TITLE = "Osnovne informacije"
SUMMARY_TITLE = "Sažetak rezultata"
COMPARISON_TITLE = "Poređenje sa naivnim rasporedom"
ANALYSIS_TITLE = "Detaljna analiza"
CONCLUSION_TITLE = "Zaključak"
ALGORITHM = "Greedy"  # Izveštaj prikazuje rezultat Greedy rasporeda

# tabela poređenja (tasks/09 §9.5): kolone i redovi (naziv reda, polje u Metrics)
COMPARISON_COLUMNS = ["Metrika", "Naivni raspored", "Greedy raspored", "Poboljšanje"]
COMPARISON_METRICS = [
    ("Trošak energije", "total_cost_eur"),
    ("Emisija CO₂", "total_co2_kg"),
    ("Iskorišćenost solarne energije", "solar_utilization_pct"),
    ("Vršna snaga", "peak_grid_kw"),
]
STATUS_ICONS = {STATUS_OK: "check_circle"}  # ostale stavke Detaljne analize: „warning“


# --- Sadržaj sekcija (stranica i PDF) ---

def info_rows(result: SimulationResult) -> list[tuple[str, str, str]]:
    """Osnovne informacije kao (ikona, labela, vrednost), iz parametara pokrenute simulacije."""
    params = result.params  # ne state.params: oni su se posle simulacije možda promenili
    return [
        ("calendar_month", "Period simulacije", fmt_period(params.datum_od, params.datum_do)),
        ("sym_o_science", "Izabrani scenario", state.scenario_name(params.scenario_id)),
        ("layers", "Korišćeni algoritam", ALGORITHM),
    ]


def summary_rows(result: SimulationResult) -> list[tuple[str, str, str, str]]:
    """Sažetak rezultata kao (ikona, ton, naziv, vrednost Greedy rasporeda), redom iz KPI."""
    rows = []
    for metric, (name, _, _, fmt) in KPI.items():
        value = getattr(result.greedy.metrics, metric)
        rows.append((*kpi_icon(metric, value), name, fmt(value)))
    return rows


def comparison_rows(result: SimulationResult) -> list[tuple[str, str, str, tuple]]:
    """Redovi tabele poređenja: (metrika, naivni, Greedy, (tekst, ton, strelica) promene)."""
    changes = compare(result.naive.metrics, result.greedy.metrics)
    rows = []
    for label, metric in COMPARISON_METRICS:
        fmt = KPI[metric][3]
        rows.append((label, fmt(getattr(result.naive.metrics, metric)),
                     fmt(getattr(result.greedy.metrics, metric)),
                     change_display(metric, changes[metric])))
    return rows


def savings_style(change: CostChange) -> tuple[str, str | None]:
    """Ton kartice uštede i strelica (tasks/09 §9.3): zelena nadole kada je Greedy jeftiniji,
    crvena nagore kada je skuplji, siva bez promene. Uz „—“ nema strelice, kao na KPI kartici."""
    tone = {True: "tone-optimized", False: "tone-danger", None: "tone-muted"}[change.favorable]
    if change.favorable is None or change.value == MISSING:
        return tone, None
    return tone, "arrow_downward" if change.favorable else "arrow_upward"


def analysis_icon(status: str) -> tuple[str, str]:
    """Ikona i ton stavke Detaljne analize: check_circle za „ok“, warning za „upozorenje“."""
    return ("check_circle", "tone-success") if status == STATUS_OK else ("warning", "tone-warning")


# --- Sekcije stranice ---

def info_card(result: SimulationResult) -> None:
    with card(INFO_TITLE, "sym_o_settings"):
        with ui.element("div").classes("info-list"):
            for icon, label, value in info_rows(result):
                with ui.element("div").classes("info-row"):
                    ui.icon(icon).classes("card-icon")
                    ui.label(label)
                    ui.label(value)


def savings_card(result: SimulationResult) -> None:
    change = cost_change(result)
    tone, arrow = savings_style(change)
    with ui.row().classes(f"card savings-card {tone}"):
        image_slot("usteda_novcici.png", theme_px("--savings-image-width"),
                   theme_px("--savings-image-height"))
        with ui.column().classes("savings-body"):
            ui.label(change.title).classes("savings-title")
            with ui.row().classes("savings-value" + ("" if arrow else " savings-value-muted")):
                if arrow:
                    ui.icon(arrow)
                ui.label(change.value)
            with ui.element("div").classes("savings-text"):
                ui.label(change.amount).classes("inline font-bold")
                ui.label(f" {change.text}").classes("inline")


def summary_card(result: SimulationResult) -> None:
    with card(SUMMARY_TITLE, "bar_chart"):
        with ui.element("div").classes("line-list"):
            for icon, tone, name, value in summary_rows(result):
                with ui.element("div").classes("line-row"):
                    with ui.element("div").classes(f"summary-icon {tone}"):
                        ui.icon(icon)
                    with ui.element("div").classes("line-body"):
                        ui.label(name)
                        ui.label(value).classes("summary-value")


def comparison_card(result: SimulationResult) -> None:
    names = ["metrika", "naivni", "greedy", "promena"]
    columns = [{"name": name, "label": label, "field": name,
                "align": "left" if name == "metrika" else "center"}
               for name, label in zip(names, COMPARISON_COLUMNS)]
    rows = [{"metrika": label, "naivni": naive, "greedy": greedy,
             "promena": {"text": text, "tone": tone, "icon": arrow}}
            for label, naive, greedy, (text, tone, arrow) in comparison_rows(result)]
    with card(COMPARISON_TITLE, "balance"):
        # zaglavlje i ćelije kao tabela poslova na Podešavanjima, ali bez fiksne visine (4 reda)
        table = ui.table(columns=columns, rows=rows, row_key="metrika").props("flat hide-bottom")
        # badge „Poboljšanje“: iste klase kao ostali badge-ovi; bez strelice kada promene nema
        table.add_slot("body-cell-promena", """
            <q-td :props="props">
                <div :class="'badge ' + props.value.tone">
                    <q-icon v-if="props.value.icon" :name="props.value.icon" />
                    <span>{{ props.value.text }}</span>
                </div>
            </q-td>""")


def analysis_card(result: SimulationResult) -> None:
    with card(ANALYSIS_TITLE, "tune"):
        with ui.element("div").classes("line-list"):
            for status, title, text in detailed_analysis(result):
                icon, tone = analysis_icon(status)
                with ui.element("div").classes("line-row"):
                    ui.icon(icon).classes(f"analysis-icon {tone}")
                    with ui.element("div").classes("line-body"):
                        with ui.element("div"):
                            ui.label(title).classes("inline font-semibold")
                            ui.label(f" – {text}").classes("inline")


def conclusion_strip(result: SimulationResult) -> None:
    """Traka Zaključak preko cele širine (tasks/09 §9.7): posebna sekcija Izveštaja, a ne
    kartica Zaključak sa Dashboard-a; tekst je isti, iz conclusions.conclusion."""
    with ui.row().classes("card report-conclusion"):
        with ui.row().classes("report-conclusion-title"):
            ui.icon("check_circle")
            ui.label(CONCLUSION_TITLE)
        ui.label(conclusion(result)).classes("report-conclusion-text")
        with ui.element("div").classes("report-conclusion-image"):
            image_slot("zakljucak_traka.png", theme_px("--report-conclusion-image-width"),
                       theme_px("--report-conclusion-image-height"))


def report(result: SimulationResult) -> None:
    """Sekcije 9.2–9.7, raspored kao na slici: 2 + 2 kartice, pa dve preko cele širine."""
    with ui.element("div").classes("report-grid report-grid-top"):
        info_card(result)
        savings_card(result)
    with ui.element("div").classes("report-grid report-grid-middle"):
        summary_card(result)
        comparison_card(result)
    analysis_card(result)
    conclusion_strip(result)


@ui.page("/izvestaj")
def report_page() -> None:
    page_layout("/izvestaj")  # prikazuje i upozorenja posle simulacije na Podešavanjima

    # rezultat koji je trenutno prikazan; od njega se pravi i PDF
    shown = {"result": state.last_result}

    # --- delovi koji zavise od stanja ---

    @ui.refreshable
    def download_button() -> None:
        # outline dugme kao na Podešavanjima; bez rezultata je disabled (tasks/09 §9.8)
        button = ui.button(DOWNLOAD_LABEL, icon="download", on_click=download, color=None) \
            .props("flat no-caps").classes("btn-outline")
        button.set_enabled(shown["result"] is not None)

    @ui.refreshable
    def content() -> None:
        if shown["result"] is None:  # pre prve simulacije: bez izmišljenih vrednosti (UI spec. §18)
            empty_state()
            return
        report(shown["result"])

    # --- akcije ---

    def download() -> None:
        # uvoz ovde, a ne na vrhu: report_pdf.py uvozi naslove i redove sekcija iz ovog modula
        from app.report_pdf import build_pdf, pdf_filename

        result = shown["result"]
        if result is not None:
            ui.download.content(build_pdf(result), pdf_filename(result), "application/pdf")

    def check() -> None:
        """Nov rezultat osvežava izveštaj i dugme; tokom simulacije i posle greške rezultat se
        ne menja, pa ostaje prethodni izveštaj. Poređenje je identitetom (tasks/08 §8.7)."""
        if state.last_result is not shown["result"]:
            shown["result"] = state.last_result
            content.refresh()
            download_button.refresh()

    # --- stranica ---

    with page_header(TITLE, SUBTITLE):
        download_button()

    content()
    ui.timer(CHECK_INTERVAL_S, check)
