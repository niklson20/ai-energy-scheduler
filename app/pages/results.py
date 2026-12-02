"""Rezultati (ruta /rezultati, slika docs/UI_slike/rezultati_simulacije.jpeg). Sadržaj stranice pravi faza 08."""

from nicegui import ui

from app.layout import page_layout


@ui.page("/rezultati")
def results_page() -> None:
    page_layout("/rezultati")
