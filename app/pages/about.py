"""O aplikaciji (ruta /o-aplikaciji, slika docs/UI_slike/o_aplikaciji.jpeg). Sadržaj stranice pravi faza 10."""

from nicegui import ui

from app.layout import page_layout


@ui.page("/o-aplikaciji")
def about_page() -> None:
    page_layout("/o-aplikaciji")
