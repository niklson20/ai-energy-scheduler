"""O aplikaciji (ruta /o-aplikaciji, slika docs/zadatak/UI_slike/o_aplikaciji.jpeg, tasks/10_o_aplikaciji.md).

Stranica je statična: ne čita stanje simulacije i ista je pre i posle simulacije. Kartice
„Moguće integracije“ nema (00_plan.md §1.9), pa „Tehnologije“ zauzima ceo donji red.
"""

from nicegui import ui

from app.components.page_header import page_header
from app.layout import ASSETS_URL, IMAGES_DIR, card, image_slot, page_layout, theme_px

TITLE = "O aplikaciji"
SUBTITLE = "Energetski svesno raspoređivanje AI poslova"
# tekst autora (tasks/10 §10.2)
GOAL_TEXT = ("Cilj projekta je smanjenje troškova električne energije i bolje iskorišćenje "
             "solarne energije u data centru kroz pametno raspoređivanje odloživih AI poslova "
             "(treniranje modela, batch obrada). Aplikacija za svaki posao pronalazi najpovoljnije "
             "vreme početka između trenutka prispeća i krajnjeg roka — birajući periode kada je "
             "solarna proizvodnja veća ili cena struje niža — uz poštovanje maksimalnog "
             "opterećenja mreže. Uspešnost optimizacije meri se poređenjem sa standardnim "
             "(naivnim) rasporedom, gde se svaki posao pokreće odmah po dolasku.")
IMAGE = "o_aplikaciji_data_centar.png"

# oznake ispod cilja (tasks/10 §10.2): (tekst u dva reda, ikona, ton)
TAGS = [
    ("Solarna\nproizvodnja", "wb_sunny", "tone-solar"),
    ("Cena električne\nenergije", "bolt", "tone-grid"),
    ("Rokovi\nposlova", "calendar_month", "tone-optimized"),
    ("Ograničenja\nsnage mreže", "cell_tower", "tone-primary"),
]

# koraci (tasks/10 §10.4): (naslov, opis, ikona, ton); „database“ ne postoji u fontu Material
# Icons iz NiceGUI-ja, pa je valjak iz Material Symbols, kao na KPI kartici troška (odluka autora)
STEPS = [
    ("1. Analiza resursa", "Solarna proizvodnja i cena energije", "sym_o_database", "tone-primary"),
    ("2. Greedy optimizacija", "Raspored poslova prema rokovima i ograničenjima", "psychology",
     "tone-optimized"),
    ("3. Pregled rezultata", "Poređenje troška, emisija i solarne energije", "bar_chart",
     "tone-secondary"),
]

# tehnologije (tasks/10 §10.5): (naziv, zvanični logotip, ton pozadine)
TECHNOLOGIES = [
    ("Python", "logo_python.svg", "tone-primary"),
    ("NiceGUI", "logo_nicegui.svg", "tone-optimized"),
    ("Tailwind CSS", "logo_tailwind.svg", "tone-secondary"),
]


def goal_card() -> None:
    with card("Cilj projekta", "track_changes"):
        ui.label(GOAL_TEXT).classes("about-text")
        with ui.element("div").classes("about-tags"):
            for text, icon, tone in TAGS:
                with ui.element("div").classes(f"about-tag {tone}"):
                    ui.icon(icon).classes("about-tag-icon")
                    ui.label(text).classes("about-tag-text")


def image_card() -> None:
    """Ilustracija preko cele kartice; bez fajla ostaje prazna kartica istih dimenzija."""
    with ui.element("div").classes("card about-image"):
        if (IMAGES_DIR / IMAGE).is_file():
            ui.image(f"{ASSETS_URL}/images/{IMAGE}").props("fit=cover no-spinner no-transition")


def steps_card() -> None:
    with card("Kako funkcioniše?", "account_tree"):
        with ui.element("div").classes("about-steps"):
            for i, (title, text, icon, tone) in enumerate(STEPS):
                if i:
                    ui.icon("arrow_forward").classes("about-arrow")
                with ui.element("div").classes(f"about-step {tone}"):
                    ui.icon(icon).classes("about-step-icon")
                    with ui.column().classes("about-step-body"):
                        ui.label(title).classes("about-step-title")
                        ui.label(text).classes("about-step-text")


def technologies_card() -> None:
    logo = theme_px("--tech-logo-size")
    with card("Tehnologije", "layers"):
        with ui.element("div").classes("about-techs"):
            for name, path, tone in TECHNOLOGIES:
                with ui.element("div").classes(f"about-tech {tone}"):
                    image_slot(path, logo, logo)  # zvanični logotip, bez bojenja
                    ui.label(name).classes("about-tech-name")


@ui.page("/o-aplikaciji")
def about_page() -> None:
    page_layout("/o-aplikaciji")
    page_header(TITLE, SUBTITLE)
    with ui.element("div").classes("about-top"):
        goal_card()
        image_card()
    steps_card()
    technologies_card()
