"""Kontrole parametara simulacije (tasks/06_dashboard.md §6.2, tasks/07_podesavanja.md §7.2–7.3):
izbor perioda, polja za snagu u kW i potvrda pre zamene ručno menjanih poslova.

Koriste ih Dashboard i Podešavanja, pa se kontrole i pravila validacije ne kopiraju. Pravila su
u simulation/data_loader.py; ovde se samo prikazuje njihova poruka ispod polja.
"""

import inspect
from collections.abc import Awaitable, Callable
from datetime import date

from nicegui import ui

from simulation.data_loader import available_period
from simulation.formatting import fmt_period


def field_label(icon: str, text: str) -> None:
    """Ikona i labela iznad kontrole."""
    with ui.row().classes("field-label"):
        ui.icon(icon).classes("field-label-icon")
        ui.label(text)


def period_input(datum_od: date, datum_do: date,
                 on_change: Callable[[date, date], Awaitable[None] | None]) -> None:
    """Polje sa periodom „od – do“; klik otvara kalendar za izbor opsega datuma.

    Mogu se izabrati samo dani iz dostupnih podataka (available_period). on_change(od, do) se
    poziva kada je opseg izabran, i to samo ako se razlikuje od trenutnog. Ispod polja je natpis
    o dostupnim podacima (00_plan.md §1.9).
    """
    first, last = available_period()

    async def picked(event) -> None:
        value = event.value
        if isinstance(value, str):  # isti dan izabran dva puta: Quasar vraća jedan datum
            new = (date.fromisoformat(value),) * 2
        elif isinstance(value, dict):
            new = (date.fromisoformat(value["from"]), date.fromisoformat(value["to"]))
        else:  # izbor poništen: period ostaje isti
            return
        menu.close()
        if new != (datum_od, datum_do):
            result = on_change(*new)
            if inspect.isawaitable(result):  # npr. potvrda u dijalogu pre zamene poslova
                await result

    field = ui.input(value=fmt_period(datum_od, datum_do)) \
        .props("outlined dense readonly hide-bottom-space").classes("period-input")
    with field.add_slot("prepend"):
        ui.icon("calendar_month").classes("field-icon")
    with field.add_slot("append"):
        ui.icon("expand_more").classes("field-icon")
    with field, ui.menu() as menu:
        # Kalendar počinje bez izbora, na mesecu trenutnog perioda (koji piše u polju): u režimu
        # opsega Quasar klik na već izabran dan poništava izbor, pa bi prvi klik bio izgubljen.
        picker = ui.date(None, on_change=picked).props("range minimal")
        picker.props["default-year-month"] = f"{datum_od:%Y/%m}"
        # samo dani iz dostupnih podataka; Quasar daje datum u obliku „GGGG/MM/DD“
        picker.props[":options"] = f"d => d >= '{first:%Y/%m/%d}' && d <= '{last:%Y/%m/%d}'"
        picker.props["navigation-min-year-month"] = f"{first:%Y/%m}"
        picker.props["navigation-max-year-month"] = f"{last:%Y/%m}"
    years = "–".join(sorted({str(first.year), str(last.year)}))
    ui.label(f"Dostupni podaci: {years}.").classes("field-hint")


def kw_input(value: float, validate: Callable[[float | None], str | None],
             on_change: Callable[[float], None]) -> ui.number:
    """Numeričko polje sa sufiksom „kW“ u sivom delu desno.

    `validate` je provera iz simulation/data_loader.py (validate_max_grid_kw,
    validate_pv_installed_kw): poruka greške ili None. Neispravan unos (i prazno polje) dobija
    crvenu ivicu i poruku ispod polja, a on_change se poziva samo za ispravnu vrednost, pa se
    neispravna nikada ne upisuje u parametre. Da li je polje ispravno, pozivalac vidi u `error`.
    """
    def changed(event) -> None:
        if validate(event.value) is None:
            on_change(event.value)

    return ui.number(value=value, suffix="kW", validation=validate, on_change=changed) \
        .props("outlined dense hide-bottom-space no-error-icon").classes("kw-input")


async def confirm_jobs_replacement() -> bool:
    """Pita da li se ručno menjani poslovi zamenjuju poslovima scenarija (tasks/07 §7.2–7.3).

    True samo za „Da“; „Ne“, Escape i klik van dijaloga znače da se ništa ne menja.
    """
    with ui.dialog() as dialog, ui.card().classes("dialog-card"):
        ui.label("Poslovi su ručno menjani. Ako nastavite, lista poslova biće zamenjena "
                 "poslovima scenarija za izabrani period, a ručne izmene biće izgubljene. "
                 "Da li želite da nastavite?").classes("dialog-text")
        with ui.row().classes("dialog-actions"):
            # color=None: bez Quasar klase bg-primary (!important), boje su iz theme.css
            ui.button("Ne", on_click=lambda: dialog.submit(False), color=None) \
                .props("flat no-caps").classes("btn-outline")
            ui.button("Da", on_click=lambda: dialog.submit(True), color=None) \
                .props("unelevated no-caps").classes("btn-primary")
    answer = await dialog
    dialog.delete()
    return answer is True
