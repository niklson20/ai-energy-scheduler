"""Izveštaj (ruta /izvestaj, slika docs/UI_slike/izvestaj_simulacije.jpeg). Sadržaj stranice pravi faza 09."""

from nicegui import ui

from app.layout import page_layout


@ui.page("/izvestaj")
def report_page() -> None:
    page_layout("/izvestaj")
