"""Pokretanje aplikacije AI Energy Scheduler (tasks/05_ui_osnova.md §5.1):  python main.py"""

from nicegui import app as nicegui_app
from nicegui import ui

from app.layout import ASSETS_DIR, ASSETS_URL
from app.pages import about, dashboard, report, results, settings  # noqa: F401 (registruju rute)

nicegui_app.add_static_files(ASSETS_URL, ASSETS_DIR)  # ilustracije iz app/assets/

if __name__ in {"__main__", "__mp_main__"}:
    # language="sr": tekstovi Quasar kontrola na srpskom (latinica)
    ui.run(title="AI Energy Scheduler", language="sr", reload=True)
