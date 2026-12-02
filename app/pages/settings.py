"""Podešavanja (ruta /podesavanja, slika docs/UI_slike/podesavanja.jpeg). Sadržaj stranice pravi faza 07."""

from nicegui import ui

from app.layout import page_layout


@ui.page("/podesavanja")
def settings_page() -> None:
    page_layout("/podesavanja")
