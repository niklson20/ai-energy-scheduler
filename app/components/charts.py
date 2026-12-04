"""Grafikoni (ECharts), Gantov dijagram i delovi tabela poslova (tasks/05_ui_osnova.md §5.8,
tasks/06_dashboard.md §6.4–6.7, tasks/07_podesavanja.md §7.4, tasks/08_rezultati.md §8.6).

Svaka funkcija pravi celu karticu (naslov, ikona, legenda u redu naslova), jer su kartice iste na
Dashboard-u i Rezultatima. Prikazuju se samo vrednosti iz SimulationResult, formatirane funkcijama
iz simulation/formatting.py. ECharts ne zna srpski format, pa se tekstovi oznaka i tooltip-ova
prave ovde, a JS izraz u opcijama grafikona ih samo bira po indeksu. Brojeve na osi Y
(okrugao korak, _nice_axis) ispisuje HTML kolona levo od grafikona.
Boje i dimenzije dolaze iz theme.css (theme_var, theme_px).
"""

import json
import math
from datetime import datetime, timedelta

from nicegui import ui

from app.layout import card, card_header, theme_px, theme_var
from simulation.formatting import (MISSING, fmt_date, fmt_datetime, fmt_day, fmt_eur, fmt_kg, fmt_kw,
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


def day_hours(inputs: HourlyInputs) -> list[int]:
    """Broj sati svakog dana perioda redom, npr. [24, 23, 24] za 25.–27.03.2023.

    Dan prelaska na letnje vreme ima 23, a na zimsko 25 sati, pa ponoć nije uvek na 24 · k.
    """
    hours: dict = {}
    for t in inputs.timestamps:
        hours[t.date()] = hours.get(t.date(), 0) + 1
    return list(hours.values())


def _end_time(inputs: HourlyInputs, hour: int) -> str:
    """Vreme završetka posla; ponoć je kraj dana i piše se kao 24:00."""
    t = hour_start(inputs, hour)
    return "24:00" if (t.hour, t.minute) == (0, 0) else fmt_time(t)


# --- ECharts ---

def _pick(texts: list[str], index: str) -> str:
    """JS izraz koji bira već formatiran tekst iz liste po indeksu `index`."""
    return f"{json.dumps(texts, ensure_ascii=False)}[{index}]"


def _echart(options: dict, hours_per_day: list[int] | None = None, y_title: str | None = None,
            y_ticks: list[str] | None = None, day_labels: list[str] | None = None) -> None:
    """ECharts grafikon sa zajedničkim stilom iz theme.css (font, tooltip, bez animacija).

    hours_per_day (iz day_hours) određuje širinu grafikona, ponoćne linije i širine datuma
    iznad grafikona, pa su i dani od 23 i 25 sati na pravom mestu.
    """
    font = {"fontFamily": theme_var("--font-family"), "fontSize": theme_px("--fs-caption")}
    hours_per_day = hours_per_day or [24]
    days = len(hours_per_day)
    midnights = [sum(hours_per_day[:day]) for day in range(days)]  # indeks sata 00:00 svakog dana
    layout_classes = "chart-layout chart-layout--day-labels" if day_labels else "chart-layout"
    with ui.element("div").classes(layout_classes):
        if y_title is not None:
            with ui.element("div").classes("chart-y-axis"):
                ui.label(y_title).classes("chart-y-title")
                with ui.element("div").classes("chart-y-ticks"):
                    ticks = y_ticks or []
                    for index, tick in enumerate(ticks):
                        position = index / (len(ticks) - 1) * 100 if len(ticks) > 1 else 50
                        ui.label(tick).style(f"top: {position:.4f}%")
        with ui.element("div").classes("chart-scroll"):
            if day_labels:
                with ui.element("div").classes("chart-day-labels").style(
                    f"width: {days * 100}%; grid-template-columns: "
                    + " ".join(f"minmax(0, {hours}fr)" for hours in hours_per_day)
                ):
                    for label in day_labels:
                        ui.label(label).classes("chart-day-label")
            if days > 1:
                options = {**options, "series": [dict(series) for series in options["series"]]}
                options["series"][0]["markLine"] = {
                    "silent": True,
                    "symbol": "none",
                    "label": {"show": False},
                    "lineStyle": {"color": theme_var("--border-strong"), "width": 1, "type": "dashed"},
                    "data": [{"xAxis": midnight} for midnight in midnights],
                }
            if y_title is not None:
                # fiksni razmaci (isti tokeni kao padding .chart-y-axis), bez automatskog
                # pomeranja zbog oznaka, pa su brojevi u HTML koloni u visini linija mreže;
                # jedan dan ima i oznaku „24:00“ na kraju ose, pa mu treba mesto desno
                right = theme_px("--chart-plot-right" if days == 1 else "--space-2")
                grid = {"left": theme_px("--chart-plot-left"), "right": right,
                        "top": 0 if day_labels else theme_px("--chart-plot-top"),
                        "bottom": theme_px("--chart-plot-bottom"), "outerBoundsMode": "none"}
            else:
                grid = {"left": 0, "right": theme_px("--space-2"), "top": theme_px("--space-5"),
                        "bottom": theme_px("--space-5"), "outerBoundsMode": "same",
                        "outerBoundsContain": "all"}
            ui.echart({
                "animation": False,
                "textStyle": {**font, "color": theme_var("--text-secondary")},
                "grid": grid,
                **options,
                "tooltip": {"backgroundColor": theme_var("--tooltip-bg"), "borderWidth": 0,
                            "textStyle": {**font, "color": theme_var("--tooltip-text")},
                            **options.get("tooltip", {})},
            }).classes("chart").style(f"width: {days * 100}%")


def _time_axis(inputs: HourlyInputs) -> dict:
    """Satnice u četvoročasovnom razmaku, uz datum na ponoć za svaki dan.

    Jedan dan ide od 00:00 do 24:00, kao Gantt (00_plan.md §1.9); za više dana kraj ose nema oznaku.
    """
    labels = []
    days = (inputs.timestamps[-1].date() - inputs.timestamps[0].date()).days + 1
    for i, timestamp in enumerate(inputs.timestamps):
        if timestamp.hour % 4:
            labels.append("")
        elif timestamp.hour == 0 and i and days <= 2:
            labels.append(f"{fmt_day(timestamp)} 00:00")
        else:
            labels.append(fmt_time(timestamp))
    labels.append("24:00" if days == 1 else "")
    return {
        "type": "category",
        "boundaryGap": False,
        "data": list(range(len(labels))),
        "axisLine": {"lineStyle": {"color": theme_var("--border-strong")}},
        "axisTick": {":interval": f"(index) => {_pick(labels, 'index')} !== ''"},
        "axisLabel": {"interval": 0, "hideOverlap": True,
                      ":formatter": f"(value, index) => {_pick(labels, 'index')}"},
    }


def _day_labels(inputs: HourlyInputs, days: int) -> list[str] | None:
    """Datumi iznad grafikona kada period obuhvata više od dva dana."""
    if days <= 2:
        return None
    start = inputs.timestamps[0].date()
    return [fmt_date(start + timedelta(days=offset)) for offset in range(days)]


def _nice_axis(maximum: float, minimum_top: float,
               multipliers: tuple[float, ...]) -> tuple[float, float, int]:
    """Vrh, okrugao korak i broj koraka ose Y od 0 (tasks/06 §6.4–6.5).

    Korak je najmanji broj oblika m × 10^k (m iz `multipliers`) sa kojim osa ima najviše
    5 koraka; vrh je prvi umnožak koraka koji nije manji od najveće vrednosti (i od
    `minimum_top`). Susedni koraci se razlikuju najviše 2,5 puta, pa osa ima 4–6 oznaka,
    a svaka oznaka je tačna vrednost svoje linije mreže (npr. 2.050 kW → 0, 500 … 2.500).
    """
    maximum = max(maximum, minimum_top)
    exponent = math.floor(math.log10(maximum)) - 1  # 10^exponent ≤ maximum / 10: premali korak
    while True:
        for multiplier in multipliers:
            step = round(multiplier * 10.0 ** exponent, 10)
            count = math.ceil(maximum / step - 1e-9)  # tolerancija za 0,15 / 0,05 = 2,9999…
            if count <= 5:
                return round(count * step, 10), step, count
        exponent += 1


def _value_ticks(step: float, count: int, fmt) -> list[str]:
    """Oznake ose Y od vrha ka nuli, za HTML kolonu levo od grafikona."""
    return [fmt(round(step * i, 10)) for i in range(count, -1, -1)]


def _value_axis(top: float, step: float) -> dict:
    """Osa Y od 0 do vrha sa linijama mreže na svakom koraku; brojeve piše HTML kolona (_echart)."""
    return {
        "type": "value",
        "min": 0,
        "max": top,
        "interval": step,
        "axisLabel": {"show": False},
        "axisLine": {"show": False},
        "axisTick": {"show": False},
        "splitLine": {"showMinLine": False,
                      "lineStyle": {"color": theme_var("--border"), "width": 1.25}},
    }


def _line(name: str, values: list[float], color: str, area: bool, dense: bool = False) -> dict:
    series = {
        "name": name,
        "type": "line",
        "data": values,
        "color": theme_var(color),
        "smooth": not dense,
        "showSymbol": not dense,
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
    hours_per_day = day_hours(inputs)
    series = [("Solarna proizvodnja", balance.pv_kw, "--solar"),
              ("Ukupno opterećenje DC", balance.load_kw, "--load"),
              ("Snaga iz mreže", balance.grid_kw, "--grid")]
    # korak 100, 200, 250, 500, 1.000 … kW, vrh najmanje 500 kW; brojevi bez decimala
    y_top, y_step, y_count = _nice_axis(max(max(values) for _, values, _ in series), 500,
                                        (1, 2, 2.5, 5))
    y_ticks = _value_ticks(y_step, y_count, lambda v: fmt_kw(v).removesuffix(" kW"))
    tips = ["<br>".join([fmt_datetime(t)] + [f"{name}: {fmt_kw(values[i])}"
                                             for name, values, _ in series])
            for i, t in enumerate(inputs.timestamps)]
    with card():
        with card_header("Energetski bilans", "show_chart"):
            _legend([(name, color) for name, _, color in series])
        _echart({
            "xAxis": _time_axis(inputs),
            "yAxis": _value_axis(y_top, y_step),
            "tooltip": {"trigger": "axis", ":formatter": f"(p) => {_pick(tips, 'p[0].dataIndex')}"},
            "series": [_line(name, values, color, area=True) for name, values, color in series],
        }, hours_per_day, "Snaga (kW)", y_ticks, _day_labels(inputs, len(hours_per_day)))


def price(result: SimulationResult) -> None:
    """Satna cena električne energije za period simulacije (tasks/06 §6.5)."""
    inputs = result.inputs
    hours_per_day = day_hours(inputs)
    tips = [f"{fmt_datetime(t)}<br>Cena: {fmt_price(p)}"
            for t, p in zip(inputs.timestamps, inputs.price_eur_per_kwh)]
    # korak 0,01, 0,02, 0,05, 0,10 … €/kWh, vrh najmanje 0,05; dve decimale (0,00 · 0,05 · 0,10),
    # pa se koristi format evra bez znaka €, a ne fmt_price sa tri decimale
    y_top, y_step, y_count = _nice_axis(max(inputs.price_eur_per_kwh), 0.05, (1, 2, 5))
    y_ticks = _value_ticks(y_step, y_count, lambda v: fmt_eur(v).removesuffix(" €"))
    with card("Cena električne energije", "schedule"):
        _echart({
            "xAxis": _time_axis(inputs),
            "yAxis": _value_axis(y_top, y_step),
            "tooltip": {"trigger": "axis", ":formatter": f"(p) => {_pick(tips, 'p[0].dataIndex')}"},
            "series": [_line("Cena", inputs.price_eur_per_kwh, "--grid", area=False)],
        }, hours_per_day, "Cena (€/kWh)", y_ticks, _day_labels(inputs, len(hours_per_day)))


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
    days = (inputs.timestamps[-1].date() - inputs.timestamps[0].date()).days + 1
    timeline_width = "100%" if days == 1 else f"{max(hours * 24, 576)}px"
    marks = [(index / hours * 100, text) for index, text in enumerate(time_labels(inputs)) if text]
    jobs = schedule_order(result.greedy.scheduled_jobs)
    with card():
        with card_header("Raspored AI poslova (Gantov dijagram)", "calendar_month"):
            # boje traka po tipu posla, isti tonovi kao trake (odluka autora, tasks/06 §6.6)
            _legend([(name, f"--{tone.removeprefix('tone-')}") for name, _, tone in JOB_TYPES.values()])
        gantt_classes = "gantt gantt--single-day" if days == 1 else "gantt"
        with ui.element("div").classes(gantt_classes).style(
            f"--gantt-timeline-width: {timeline_width}"
        ):
            with ui.element("div").classes("gantt-body"):
                with ui.element("div").classes("gantt-names"):
                    with ui.element("div").classes("gantt-names-scroll"):
                        for item in jobs:
                            ui.label(item.job.naziv).classes("gantt-name")
                with ui.element("div").classes("gantt-timeline-scroll"):
                    with ui.element("div").classes("gantt-timeline-content"):
                        with ui.element("div").classes("gantt-axis"):
                            with ui.element("div").classes("gantt-track"):
                                for left, text in marks:
                                    tick_classes = "gantt-tick"
                                    if left == 0:
                                        tick_classes += " gantt-tick-start"
                                    elif left == 100:
                                        tick_classes += " gantt-tick-end"
                                    ui.label(text).classes(tick_classes).style(f"left: {left:.4f}%")
                        with ui.element("div").classes("gantt-grid"):
                            for left, _ in marks:
                                ui.element("div").classes("gantt-line").style(f"left: {left:.4f}%")
                        for item in jobs:
                            _gantt_timeline_row(item, inputs)
        ui.timer(0.1, lambda: ui.run_javascript("""
            document.querySelectorAll('.gantt').forEach((gantt) => {
                const timeline = gantt.querySelector('.gantt-timeline-scroll');
                const names = gantt.querySelector('.gantt-names-scroll');
                if (!timeline || !names || timeline.dataset.verticalSync) return;
                timeline.addEventListener('scroll', () => { names.scrollTop = timeline.scrollTop; });
                names.addEventListener('wheel', (event) => {
                    if (event.deltaY) {
                        timeline.scrollTop += event.deltaY;
                        event.preventDefault();
                    }
                }, {passive: false});
                timeline.dataset.verticalSync = 'true';
            });
        """), once=True)


def schedule_order(scheduled_jobs: list[ScheduledJob]) -> list[ScheduledJob]:
    """Redosled poslova u Gantt-u i tabeli rasporeda: po početku, pa po ID-u; neraspoređeni na kraju."""
    return sorted(scheduled_jobs, key=lambda s: (s.start_h is None, s.start_h or 0, s.job.id))


def _gantt_timeline_row(item: ScheduledJob, inputs: HourlyInputs) -> None:
    job, hours = item.job, len(inputs.timestamps)
    with ui.element("div").classes("gantt-row"):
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
