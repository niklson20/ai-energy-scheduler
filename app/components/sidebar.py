"""Leva navigacija, ista na svih pet stranica (tasks/05_ui_osnova.md §5.3, UI specifikacija §6)."""

from nicegui import ui

from app.layout import image_slot, theme_px

# (tekst, Material ikona, ruta), redosled kao na slikama (00_plan.md §1.8)
NAV_ITEMS = [
    ("Dashboard", "home", "/"),
    ("Podešavanja", "tune", "/podesavanja"),
    ("Rezultati", "bar_chart", "/rezultati"),
    ("Izveštaj", "description", "/izvestaj"),
    ("O aplikaciji", "info", "/o-aplikaciji"),
]


def sidebar(active_route: str) -> None:
    """Fiksiran sidebar (100vh, širina iz theme.css); stavka za `active_route` je istaknuta."""
    # behavior=desktop: sidebar je uvek prikazan, bez mobilnog prikaza i breakpoint-a
    # (UI specifikacija §1)
    with ui.left_drawer(value=True).props(f":width={theme_px('--sidebar-width')} behavior=desktop") \
            .classes("sidebar"):
        with ui.column().classes("sidebar-brand"):
            image_slot("logo.png", theme_px("--logo-width"), theme_px("--logo-height"))
            ui.label("AI Energy\nScheduler").classes("sidebar-title")

        for text, icon, route in NAV_ITEMS:
            active = " nav-item-active" if route == active_route else ""
            with ui.link(target=route).classes("nav-item" + active):
                ui.icon(icon)
                ui.label(text)

        with ui.column().classes("sidebar-footer"):
            image_slot("sidebar_biljka.png", theme_px("--sidebar-image-width"),
                       theme_px("--sidebar-image-height"))
            ui.label("Pametnije\nkorišćenje energije\nza održivu budućnost").classes("sidebar-text")
