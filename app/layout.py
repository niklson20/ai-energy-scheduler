"""Zajednički raspored stranice (tasks/05_ui_osnova.md §5.5) i male komponente koje koriste
sve stranice: kartica, prazno stanje i ilustracija (§5.8).

Tema se čita iz app/styles/theme.css. Grafikoni dobijaju iste tokene preko theme_var i theme_px,
jer ECharts ne čita CSS promenljive.
"""

import re
from pathlib import Path

from nicegui import ui

from app import state

APP_DIR = Path(__file__).resolve().parent
THEME_CSS = APP_DIR / "styles" / "theme.css"
ASSETS_DIR = APP_DIR / "assets"
ASSETS_URL = "/assets"  # main.py registruje ASSETS_DIR pod ovom putanjom
IMAGES_DIR = ASSETS_DIR / "images"

# tokeni iz theme.css („--ime: vrednost;“)
_THEME_VARS = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", THEME_CSS.read_text(encoding="utf-8")))


def theme_var(name: str) -> str:
    """Vrednost tokena iz theme.css, npr. theme_var("--solar") daje boju solarne proizvodnje."""
    return _THEME_VARS[name].strip()


def theme_px(name: str) -> int:
    """Dimenzija iz theme.css u pikselima, npr. theme_px("--sidebar-width") → 190."""
    return int(theme_var(name).removesuffix("px"))


def page_layout(route: str) -> None:
    """Tema, fiksiran sidebar sa aktivnom stavkom za `route` i glavni sadržaj stranice.

    Glavni sadržaj (padding 22 px, vertikalni skrol) je NiceGUI sadržaj stranice, pa sve što
    stranica napravi posle ovog poziva ide u njega.

    Upozorenja simulacije pokrenute pre prelaska na ovu stranicu (Podešavanja → Rezultati) se
    prikazuju ovde, svako posebno, i brišu iz stanja, pa se ne ponavljaju (tasks/07 §7.5).
    """
    # uvoz ovde, a ne na vrhu: sidebar.py uvozi image_slot iz ovog modula
    from app.components.sidebar import sidebar

    ui.add_css(THEME_CSS)
    sidebar(route)
    for warning in state.take_queued_warnings():
        ui.notify(warning, type="warning")


def card(title: str | None = None, icon: str | None = None) -> ui.column:
    """Bela kartica (UI specifikacija §17) sa naslovom i Material ikonom u --primary levo od naslova.

    Bez naslova se dobija prazna kartica, u koju se red naslova dodaje sa card_header, kada
    desno od naslova treba još nešto (legenda, dugme).
    """
    with ui.column().classes("card") as box:
        if title:
            card_header(title, icon)
    return box


def card_header(title: str, icon: str | None = None) -> ui.row:
    """Red naslova kartice; sadržaj dodat u vraćeni red stoji desno (legenda, dugme)."""
    with ui.row().classes("card-header") as header:
        if icon:
            ui.icon(icon).classes("card-icon")
        ui.label(title).classes("card-title")
        ui.space()
    return header


def empty_state() -> None:
    """Prikaz pre prve simulacije, umesto rezultata (UI specifikacija §18)."""
    with card().classes("empty-state"):
        ui.label("Još uvek nema rezultata simulacije.").classes("card-title")
        ui.label("Podesite parametre i pokrenite simulaciju da biste videli energetski bilans "
                 "i raspored AI poslova.").classes("empty-text")


def image_slot(path: str, width: int, height: int) -> None:
    """Ilustracija iz app/assets/images/ (`path`, npr. "logo.png") veličine width × height px.

    Ako fajl još ne postoji, ostaje prazan prostor istih dimenzija (00_plan.md §3), bez zamenske slike.
    """
    size = f"width: {width}px; height: {height}px"
    if (IMAGES_DIR / path).is_file():
        ui.image(f"{ASSETS_URL}/images/{path}").props("fit=contain no-spinner no-transition") \
            .classes("shrink-0").style(size)
    else:
        ui.element("div").classes("shrink-0").style(size)
