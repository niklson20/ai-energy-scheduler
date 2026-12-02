"""Dashboard (ruta /, slika docs/UI_slike/dashboard.png). Sadržaj stranice pravi faza 06."""

from nicegui import ui

from app.layout import page_layout


@ui.page("/")
def dashboard_page() -> None:
    page_layout("/")
