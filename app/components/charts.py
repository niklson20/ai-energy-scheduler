"""Grafikoni (ECharts), Gantov dijagram i delovi tabela poslova (tasks/05_ui_osnova.md §5.8,
tasks/06_dashboard.md §6.4–6.7, tasks/07_podesavanja.md §7.4, tasks/08_rezultati.md §8.6).

Svaka funkcija pravi celu karticu (naslov, ikona, legenda u redu naslova), jer su kartice iste na
Dashboard-u i Rezultatima. Prikazuju se samo vrednosti iz SimulationResult, formatirane funkcijama
iz simulation/formatting.py. ECharts ne zna srpski format, pa se tekstovi oznaka i tooltip-ova
prave ovde, a JS izraz u opcijama grafikona ih samo bira po indeksu. Jedino brojeve na osi Y
bira sam ECharts, pa ih formatira pregledač (toLocaleString('sr-Latn')).
Boje i dimenzije dolaze iz theme.css (theme_var, theme_px).
"""

import json
from datetime import datetime, timedelta

from nicegui import ui

from app.layout import card, card_header, theme_px, theme_var
from simulation.formatting import (MISSING, fmt_datetime, fmt_day, fmt_eur, fmt_kg, fmt_kw,
                                   fmt_pct, fmt_price, fmt_time)
from simulation.models import (STATUS_SCHEDULED, HourlyInputs, Job, ScheduledJob,
                               SimulationResult)

# tip posla → (naziv iz UI specifikacije §12, Material ikona, ton boje iz 00_plan.md §1.9)
JOB_TYPES = {
    "trening": ("Trening modela", "psychology", "tone-info"),
    "batch": ("Batch obrada", "sym_o_database", "tone-optimized"),
    "evaluacija": ("Evaluacija", "bar_chart", "tone-grid"),
}

# grupe poređenja: (oznaka na osi, polje u Metrics, naziv u tooltip-u, format vrednosti)
COMPARISON_GROUPS = [
    ("Trošak (€)", "total_cost_eur", "Ukupan trošak energije", fmt_eur),
    ("CO₂ (kg)", "total_co2_kg", "Emisija CO₂", fmt_kg),
    ("Solarna energija (%)", "solar_utilization_pct", "Iskorišćenost solarne energije", fmt_pct),
    ("Vršna snaga (kW)", "peak_grid_kw", "Vršna snaga iz mreže", fmt_kw),
]

# uska traka čiji je kraj iza ovog dela ose ima tekst levo od sebe, da ne izađe iz kartice
GANTT_LABEL_LEFT_AFTER = 0.8


# --- Vremenska osa (00_plan.md §1.9) ---

def hour_start(inputs: HourlyInputs, hour: int) -> datetime:
    """Početak sata `hour` od početka perioda; hour = broj sati perioda je kraj perioda."""
    if hour < len(inputs.timestamps):
        return inputs.timestamps[hour]
    return inputs.timestamps[-1] + timedelta(hours=1)


def time_labels(inputs: HourlyInputs) -> list[str]:
    """Oznake vremenske ose za tačke 0 … n (n = kraj perioda); "" gde oznake nema.

    Jedan dan: 00:00, 04:00 … 24:00. Više dana: samo početak svakog dana („13.06.“).
    Isto važi za bilans, cenu i Gantt.
    """
    ts = inputs.timestamps
    if ts[0].date() == ts[-1].date():
        return [fmt_time(t) if t.hour % 4 == 0 else "" for t in ts] + ["24:00"]
    return [fmt_day(t) if i == 0 or t.date() != ts[i - 1].date() else ""
            for i, t in enumerate(ts)] + [""]


def _end_time(inputs: HourlyInputs, hour: int) -> str:
    """Vreme završetka posla; ponoć je kraj dana i piše se kao 24:00."""
    t = hour_start(inputs, hour)
    return "24:00" if (t.hour, t.minute) == (0, 0) else fmt_time(t)


# --- ECharts ---

def _pick(texts: list[str], index: str) -> str:
    """JS izraz koji bira već formatiran tekst iz liste po indeksu `index`."""
    return f"{json.dumps(texts, ensure_ascii=False)}[{index}]"


def _echart(options: dict) -> None:
    """ECharts grafikon sa zajedničkim stilom iz theme.css (font, tooltip, bez animacija)."""
    font = {"fontFamily": theme_var("--font-family"), "fontSize": theme_px("--fs-caption")}
    ui.echart({
        "animation": False,
        "textStyle": {**font, "color": theme_var("--text-secondary")},
        "grid": {"left": 0, "right": theme_px("--space-2"), "top": theme_px("--space-5"),
                 "bottom": 0, "outerBoundsMode": "same", "outerBoundsContain": "all"},
        **options,
        "tooltip": {"backgroundColor": theme_var("--tooltip-bg"), "borderWidth": 0,
                    "textStyle": {**font, "color": theme_var("--tooltip-text")},
                    **options.get("tooltip", {})},
    }).classes("chart")


def _time_axis(inputs: HourlyInputs) -> dict:
    """Osa X: tačke na početku sata, oznake i podeoci samo na mestima iz time_labels."""
    labels = time_labels(inputs)
    return {
        "type": "category",
        "boundaryGap": False,
        "data": list(range(len(labels))),
        "axisLine": {"lineStyle": {"color": theme_var("--border-strong")}},
        "axisTick": {":interval": f"(index) => {_pick(labels, 'index')} !== ''"},
        "axisLabel": {"interval": 0, ":formatter": f"(value, index) => {_pick(labels, 'index')}"},
    }


def _value_axis(name: str, fraction_digits: int = 0) -> dict:
    """Osa Y sa nazivom i brojevima u srpskom formatu (1.250; 0,05)."""
    locale = f"{{minimumFractionDigits: {fraction_digits}}}"
    return {
        "type": "value",
        "name": name,
        "nameLocation": "middle",
        "nameGap": theme_px("--chart-name-gap"),
        "axisLabel": {":formatter": f"(value) => value.toLocaleString('sr-Latn', {locale})"},
        "splitLine": {"lineStyle": {"color": theme_var("--border-light")}},
    }


def _line(name: str, values: list[float], color: str, area: bool) -> dict:
    series = {
        "name": name,
        "type": "line",
        "data": values,
        "color": theme_var(color),
        "smooth": True,  # zaglađena kriva, kao na slikama; tačke su stvarne satne vrednosti
        "symbol": "circle",
        "symbolSize": theme_px("--chart-symbol-size"),
        "lineStyle": {"width": theme_px("--chart-line-width")},
    }
    if area:  # blago popunjena površina ispod linije
        series["areaStyle"] = {"opacity": float(theme_var("--chart-area-opacity"))}
    return series


def _legend(items: list[tuple[str, str]]) -> None:
    """Legenda u redu naslova kartice: (tekst, CSS promenljiva boje), npr. ("Naivni", "--info")."""
    with ui.element("div").classes("legend"):
        for text, color in items:
            with ui.element("div").classes(f"legend-item tone-{color.removeprefix('--')}"):
                ui.element("span").classes("dot")
                ui.label(text)


def energy_balance(result: SimulationResult) -> None:
    """Energetski bilans Greedy rasporeda po satu (tasks/06 §6.4)."""
    balance, inputs = result.greedy.balance, result.inputs
    series = [("Solarna proizvodnja", balance.pv_kw, "--solar"),
              ("Ukupno opterećenje DC", balance.load_kw, "--load"),
              ("Snaga iz mreže", balance.grid_kw, "--grid")]
    tips = ["<br>".join([fmt_datetime(t)] + [f"{name}: {fmt_kw(values[i])}"
                                             for name, values, _ in series])
            for i, t in enumerate(inputs.timestamps)]
    with card():
        with card_header("Energetski bilans", "show_chart"):
            _legend([(name, color) for name, _, color in series])
        _echart({
            "xAxis": _time_axis(inputs),
            "yAxis": _value_axis("Snaga (kW)"),
            "tooltip": {"trigger": "axis", ":formatter": f"(p) => {_pick(tips, 'p[0].dataIndex')}"},
            "series": [_line(name, values, color, area=True) for name, values, color in series],
        })


def price(result: SimulationResult) -> None:
    """Satna cena električne energije za period simulacije (tasks/06 §6.5)."""
    inputs = result.inputs
    tips = [f"{fmt_datetime(t)}<br>Cena: {fmt_price(p)}"
            for t, p in zip(inputs.timestamps, inputs.price_eur_per_kwh)]
    with card("Cena električne energije", "schedule"):
        _echart({
            "xAxis": _time_axis(inputs),
            "yAxis": _value_axis("Cena (€/kWh)", fraction_digits=2),
            "tooltip": {"trigger": "axis", ":formatter": f"(p) => {_pick(tips, 'p[0].dataIndex')}"},
            "series": [_line("Cena", inputs.price_eur_per_kwh, "--grid", area=False)],
        })


def chart_grid(result: SimulationResult) -> None:
    """Četiri grafikona u dve kolone, isto na Dashboard-u i Rezultatima (tasks/06, tasks/08)."""
    with ui.element("div").classes("chart-grid"):
        energy_balance(result)
        price(result)
        gantt(result)
        comparison(result)


def comparison(result: SimulationResult) -> None:
    """Grupisani stubići Naivni / Greedy (tasks/06 §6.7).

    Metrike imaju različite jedinice, pa se svaka grupa skalira na svoju najveću vrednost
    (osa Y se ne prikazuje), a stvarne vrednosti su iznad stubića i u tooltip-u.
    """
    schedules = [("Naivni", result.naive.metrics, "--info"),
                 ("Greedy", result.greedy.metrics, "--optimized")]
    series = []
    for name, metrics, color in schedules:
        data = []
        for _, key, title, fmt in COMPARISON_GROUPS:
            value = getattr(metrics, key)  # None: iskorišćenost solara bez solarne proizvodnje
            top = max(getattr(m, key) or 0 for _, m, _ in schedules)
            data.append({"value": (value or 0) / top * 100 if top else 0,
                         "label": {"formatter": fmt(value)},
                         "tooltip": {"formatter": f"{name}<br>{title}: {fmt(value)}"}})
        series.append({"name": name, "type": "bar", "data": data, "color": theme_var(color),
                       "label": {"show": True, "position": "top",
                                 "color": theme_var("--text-primary"),
                                 "fontSize": theme_px("--fs-small")}})
    with card():
        with card_header("Poređenje algoritama", "balance"):
            _legend([(name, color) for name, _, color in schedules])
        _echart({
            "xAxis": {"type": "category", "data": [group for group, *_ in COMPARISON_GROUPS],
                      "axisTick": {"show": False},
                      "axisLine": {"lineStyle": {"color": theme_var("--border-strong")}},
                      "axisLabel": {"interval": 0, "color": theme_var("--text-primary")}},
            "yAxis": {"type": "value", "show": False, "max": 100},
            "tooltip": {"trigger": "item"},
            "series": series,
        })


# --- Gantov dijagram (HTML/CSS, UI specifikacija §12 i §20) ---

def gantt(result: SimulationResult) -> None:
    """Raspored AI poslova po Greedy rasporedu (tasks/06 §6.6): vremenska osa gore, red po poslu.

    Redovi su poređani po početku u Greedy rasporedu (pa po ID-u), a neraspoređeni su na kraju.
    Pozicije traka su isključivo iz rezultata.
    """
    inputs = result.inputs
    hours = len(inputs.timestamps)
    marks = [(index / hours * 100, text) for index, text in enumerate(time_labels(inputs)) if text]
    jobs = schedule_order(result.greedy.scheduled_jobs)
    with card("Raspored AI poslova (Gantov dijagram)", "calendar_month"):
        with ui.element("div").classes("gantt"):
            with ui.element("div").classes("gantt-axis"):
                with ui.element("div").classes("gantt-track"):
                    for left, text in marks:
                        ui.label(text).classes("gantt-tick").style(f"left: {left:.4f}%")
            with ui.element("div").classes("gantt-body"):
                with ui.element("div").classes("gantt-grid"):
                    for left, _ in marks:
                        ui.element("div").classes("gantt-line").style(f"left: {left:.4f}%")
                for item in jobs:
                    _gantt_row(item, inputs)


def schedule_order(scheduled_jobs: list[ScheduledJob]) -> list[ScheduledJob]:
    """Redosled poslova u Gantt-u i tabeli rasporeda: po početku, pa po ID-u; neraspoređeni na kraju."""
    return sorted(scheduled_jobs, key=lambda s: (s.start_h is None, s.start_h or 0, s.job.id))


def _gantt_row(item: ScheduledJob, inputs: HourlyInputs) -> None:
    job, hours = item.job, len(inputs.timestamps)
    with ui.element("div").classes("gantt-row"):
        ui.label(job.naziv).classes("gantt-name")
        with ui.element("div").classes("gantt-track"):
            if item.start_h is None:  # neraspoređen: crvena oznaka i tekst umesto trake
                with ui.element("div").classes("badge tone-danger") as marker:
                    ui.element("span").classes("dot")
                    ui.label("Neraspoređen")
            else:
                start, end = item.start_h, item.start_h + job.trajanje_h
                classes = f"gantt-bar {JOB_TYPES[job.tip][2]}"
                if end / hours > GANTT_LABEL_LEFT_AFTER:
                    classes += " gantt-bar-end"
                position = f"left: {start / hours * 100:.4f}%; width: {job.trajanje_h / hours * 100:.4f}%"
                with ui.element("div").classes(classes).style(position) as marker:
                    text = f"{fmt_time(hour_start(inputs, start))} – {_end_time(inputs, end)}"
                    ui.label(text).classes("gantt-bar-text")
            with marker, ui.tooltip():
                _gantt_tooltip(item, inputs)


def _gantt_tooltip(item: ScheduledJob, inputs: HourlyInputs) -> None:
    """Tooltip po UI specifikaciji §12: naziv, tip, snaga, trajanje, početak, završetak, rok, status."""
    job = item.job
    if item.start_h is None:
        start = end = MISSING
    else:
        start = fmt_datetime(hour_start(inputs, item.start_h))
        end = fmt_datetime(hour_start(inputs, item.start_h + job.trajanje_h))
    ui.label(job.naziv).classes("font-semibold")
    for line in (f"Tip posla: {JOB_TYPES[job.tip][0]}",
                 f"Snaga: {fmt_kw(job.snaga_kw)}",
                 f"Trajanje: {job.trajanje_h} h",
                 f"Početak: {start}",
                 f"Završetak: {end}",
                 f"Rok: {fmt_datetime(hour_start(inputs, job.rok_h))}",
                 f"Status: {item.status.capitalize()}"):
        ui.label(line)


# --- Tabele poslova (Podešavanja tasks/07 §7.4, Rezultati tasks/08 §8.6) ---

def job_cells(job: Job, inputs: HourlyInputs) -> dict:
    """Ćelije koje su iste u obe tabele poslova, formatirane funkcijama iz formatting.py."""
    return {
        "naziv": job.naziv,
        "tip": job_type_badge_cell(job.tip),
        "snaga": fmt_kw(job.snaga_kw).removesuffix(" kW"),  # jedinica je u zaglavlju kolone
        "dolazak": fmt_datetime(hour_start(inputs, job.dolazak_h)),
        "rok": fmt_datetime(hour_start(inputs, job.rok_h)),  # kraj dana: sledeći dan 00:00
    }


def term(inputs: HourlyInputs, start_h: int, duration_h: int) -> str:
    """Termin posla „13.06.2023 08:00 – 12:00“; završetak sledećeg dana ima i datum
    („13.06.2023 22:00 – 14.06.2023 00:00“), kao rok u ponoć (tasks/08 §8.6)."""
    start, end = hour_start(inputs, start_h), hour_start(inputs, start_h + duration_h)
    end_text = fmt_time(end) if end.date() == start.date() else fmt_datetime(end)
    return f"{fmt_datetime(start)} – {end_text}"


def status_badge_cell(status: str) -> dict:
    """Vrednost ćelije za add_status_badge_slot: tekst i boja kao badge neraspoređenog posla u Gantt-u."""
    tone = "tone-success" if status == STATUS_SCHEDULED else "tone-danger"
    return {"text": status.capitalize(), "tone": tone}


def add_status_badge_slot(table: ui.table, column: str) -> None:
    """Badge statusa posla (tačka i tekst) u ćeliji kolone `column`; vrednost daje status_badge_cell."""
    table.add_slot(f"body-cell-{column}", """
        <q-td :props="props">
            <div :class="'badge ' + props.value.tone">
                <span class="dot"></span><span>{{ props.value.text }}</span>
            </div>
        </q-td>""")


# --- Badge tipa posla (tasks/07 §7.4) ---

def job_type_badge(tip: str) -> None:
    """Badge sa ikonom i punim nazivom tipa posla, u boji tipa na svetloj pozadini iste boje."""
    name, icon, tone = JOB_TYPES[tip]
    with ui.element("div").classes(f"badge {tone}"):
        ui.icon(icon)
        ui.label(name)


def job_type_badge_cell(tip: str) -> dict:
    """Vrednost ćelije za add_job_type_badge_slot: naziv, ikona i ton tipa iz JOB_TYPES."""
    name, icon, tone = JOB_TYPES[tip]
    return {"name": name, "icon": icon, "tone": tone}


def add_job_type_badge_slot(table: ui.table, column: str) -> None:
    """Isti badge kao job_type_badge, u ćeliji kolone `column` tabele (ui.table ne može da prikaže
    NiceGUI element u ćeliji, pa je ćelija Vue šablon). Izgled je samo u klasama .badge i tona iz
    theme.css, a vrednost ćelije daje job_type_badge_cell(tip)."""
    table.add_slot(f"body-cell-{column}", """
        <q-td :props="props">
            <div :class="'badge ' + props.value.tone">
                <q-icon :name="props.value.icon" /><span>{{ props.value.name }}</span>
            </div>
        </q-td>""")
