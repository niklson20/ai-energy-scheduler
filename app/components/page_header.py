"""Zaglavlje stranice i badge statusa simulacije (tasks/05_ui_osnova.md §5.4, UI specifikacija §7)."""

from nicegui import ui

from app import state

# status → boja badge-a; „Spremna za simulaciju“ je zelena, kao na slici Dashboard-a
# (00_plan.md §1.9)
STATUS_TONES = {
    state.STATUS_READY: "tone-success",
    state.STATUS_RUNNING: "tone-info",
    state.STATUS_DONE: "tone-success",
    state.STATUS_ERROR: "tone-danger",
}


def page_header(title: str, subtitle: str | None = None) -> ui.row:
    """Naslov (H1) i opcioni podnaslov levo. Vraća desni deo zaglavlja, u koji stranica
    dodaje svoj sadržaj (badge statusa, zupčanik, dugme)."""
    with ui.row().classes("page-header"):
        with ui.column().classes("page-header-text"):
            ui.label(title).classes("page-title")
            if subtitle:
                ui.label(subtitle).classes("page-subtitle")
        actions = ui.row().classes("page-header-actions")
    return actions


def status_badge(status: str) -> None:
    """Badge statusa simulacije sa tačkom u boji ispred teksta."""
    with ui.element("div").classes(f"badge badge-status {STATUS_TONES[status]}"):
        ui.element("span").classes("dot")
        ui.label(status)
