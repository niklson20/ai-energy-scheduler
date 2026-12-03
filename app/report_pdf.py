"""PDF izveštaja (tasks/09_izvestaj.md §9.8): build_pdf(result) vraća bajtove PDF-a.

Iste sekcije istim redom kao stranica Izveštaj (9.2–9.7), kao tekst i tabele, bez ilustracija.
Naslovi, labele i redovi su iz app/pages/report.py, tekstovi iz simulation/conclusions.py, a
boje iz theme.css (theme_var), pa se PDF ne razlikuje od stranice. Font DejaVu Sans
(app/assets/fonts/, licenca u istom folderu) ima sva slova srpske latinice i znake ↓ ↑ − ₂ €.
"""

import re

from fpdf import FPDF
from fpdf.fonts import FontFace

from app.layout import ASSETS_DIR, theme_var
from app.pages.report import (ANALYSIS_TITLE, COMPARISON_COLUMNS, COMPARISON_TITLE,
                              CONCLUSION_TITLE, INFO_TITLE, SUBTITLE, SUMMARY_TITLE, TITLE,
                              analysis_icon, comparison_rows, info_rows, savings_style,
                              summary_rows)
from simulation.conclusions import conclusion, cost_change, detailed_analysis
from simulation.models import SimulationResult

FONTS_DIR = ASSETS_DIR / "fonts"
FONT = "DejaVu"

# ikone sa stranice (Material) kao znakovi fonta
SYMBOLS = {"arrow_downward": "↓", "arrow_upward": "↑", "check_circle": "✓", "warning": "⚠"}
# ton iz theme.css (klasa tone-*) → boja teksta, ista kao na stranici
TONE_COLORS = {"tone-success": "--success", "tone-danger": "--danger", "tone-muted": "--text-muted",
               "tone-optimized": "--optimized", "tone-warning": "--warning"}

# veličine (mm i pt); stranica A4 uspravno
MARGIN = 15
LINE = 6  # visina reda teksta
ROW = 7  # visina reda tabele
SECTION_GAP = 4  # razmak iznad naslova sekcije
HEADING_KEEP = 15  # najmanje mesta ispod naslova sekcije; inače naslov ide na novu stranu
SIZE_TITLE, SIZE_HEADING, SIZE_VALUE, SIZE_TEXT = 20, 13, 18, 10

# razmak između broja i jedinice („990 kW“, „14,6 %“) koji ne sme da bude mesto preloma reda
UNIT_SPACE = re.compile(r"(?<=\d) (?=(?:€|kWh|kW|kg|%|pp)(?!\w))")


def pdf_filename(result: SimulationResult) -> str:
    """Naziv fajla po datumu početka perioda, npr. izvestaj_simulacije_2023-06-13.pdf."""
    return f"izvestaj_simulacije_{result.params.datum_od:%Y-%m-%d}.pdf"


def _keep_units(text: str) -> str:
    """Broj i jedinica ostaju u istom redu: razmak između njih postaje nerazdvojiv (U+00A0)."""
    return UNIT_SPACE.sub("\u00a0", text)


def _color(tone: str) -> str:
    return theme_var(TONE_COLORS[tone])


def _font(pdf: FPDF, size: float, bold: bool = False, color: str = "--text-primary") -> None:
    pdf.set_font(FONT, "B" if bold else "", size)
    pdf.set_text_color(theme_var(color))


def _heading(pdf: FPDF, title: str, keep: float = HEADING_KEEP) -> None:
    """Naslov sekcije, sa razmakom iznad; ne ostaje sam na dnu strane: ako ispod njega nema
    `keep` mm za sadržaj, prelazi na novu stranu."""
    if pdf.will_page_break(SECTION_GAP + LINE + 3 + keep):
        pdf.add_page()
    else:
        pdf.ln(SECTION_GAP)
    _font(pdf, SIZE_HEADING, bold=True)
    pdf.cell(0, LINE + 2, title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    _font(pdf, SIZE_TEXT)


def _table(pdf: FPDF, col_widths: tuple, text_align: tuple, headings: bool = False):
    """Tabela sa horizontalnim linijama (--border-light) i zaglavljem na --bg-surface-muted,
    kao tabele na stranicama (UI specifikacija §17)."""
    pdf.set_draw_color(theme_var("--border-light"))
    return pdf.table(
        col_widths=col_widths, text_align=text_align, first_row_as_headings=headings,
        headings_style=FontFace(emphasis="BOLD", fill_color=theme_var("--bg-surface-muted")),
        borders_layout="HORIZONTAL_LINES", line_height=ROW, width=pdf.epw, padding=(0, 2))


def _info(pdf: FPDF, result: SimulationResult) -> None:
    _heading(pdf, INFO_TITLE)
    with _table(pdf, (1, 2), ("LEFT", "LEFT")) as table:
        for _, label, value in info_rows(result):
            table.row((label, value))


def _savings(pdf: FPDF, result: SimulationResult) -> None:
    change = cost_change(result)
    tone, arrow = savings_style(change)
    _heading(pdf, change.title)
    if arrow:  # strelica u boji tona, procenat crn
        _font(pdf, SIZE_VALUE, bold=True, color=TONE_COLORS[tone])
        pdf.cell(pdf.get_string_width(SYMBOLS[arrow] + " "), LINE + 4, SYMBOLS[arrow] + " ")
        _font(pdf, SIZE_VALUE, bold=True)
    else:  # „0 %“ i „—“ sivo, bez strelice
        _font(pdf, SIZE_VALUE, bold=True, color="--text-muted")
    pdf.cell(0, LINE + 4, change.value, new_x="LMARGIN", new_y="NEXT")
    _font(pdf, SIZE_TEXT + 1, bold=True)
    pdf.write(LINE, change.amount)
    _font(pdf, SIZE_TEXT + 1)
    pdf.write(LINE, f" {_keep_units(change.text)}")
    pdf.ln(LINE)


def _summary(pdf: FPDF, result: SimulationResult) -> None:
    _heading(pdf, SUMMARY_TITLE)
    with _table(pdf, (2, 1), ("LEFT", "RIGHT")) as table:
        for _, _, name, value in summary_rows(result):
            row = table.row()
            row.cell(name)
            row.cell(value, style=FontFace(emphasis="BOLD"))


def _comparison(pdf: FPDF, result: SimulationResult) -> None:
    _heading(pdf, COMPARISON_TITLE)
    with _table(pdf, (5, 3, 3, 3), ("LEFT", "CENTER", "CENTER", "CENTER"), headings=True) as table:
        table.row(COMPARISON_COLUMNS)
        for label, naive, greedy, (text, tone, arrow) in comparison_rows(result):
            row = table.row((label, naive, greedy))
            # „Poboljšanje“: strelica i promena u boji badge-a sa stranice
            badge = f"{SYMBOLS[arrow]} {text}" if arrow else text
            row.cell(badge, style=FontFace(emphasis="BOLD", color=_color(tone)))


def _analysis(pdf: FPDF, result: SimulationResult) -> None:
    _heading(pdf, ANALYSIS_TITLE)
    indent = 6
    for status, title, text in detailed_analysis(result):
        icon, tone = analysis_icon(status)
        _font(pdf, SIZE_TEXT + 1, bold=True, color=TONE_COLORS[tone])
        pdf.cell(indent, LINE, SYMBOLS[icon])
        pdf.set_left_margin(MARGIN + indent)  # tekst u više redova ostaje uvučen
        _font(pdf, SIZE_TEXT, bold=True)
        pdf.write(LINE, title)
        _font(pdf, SIZE_TEXT)
        pdf.write(LINE, f" – {_keep_units(text)}")
        pdf.set_left_margin(MARGIN)
        pdf.ln(LINE + 1)


def _conclusion(pdf: FPDF, result: SimulationResult) -> None:
    text = _keep_units(conclusion(result))
    _font(pdf, SIZE_TEXT + 1)
    height = pdf.multi_cell(0, LINE, text, padding=3, dry_run=True, output="HEIGHT")
    _heading(pdf, CONCLUSION_TITLE, keep=height)  # naslov i tekst na istoj strani
    _font(pdf, SIZE_TEXT + 1)
    pdf.set_fill_color(theme_var("--optimized-soft"))
    pdf.multi_cell(0, LINE, text, fill=True, padding=3, align="L")


def build_pdf(result: SimulationResult) -> bytes:
    """PDF za `result`: zaglavlje i sekcije 9.2–9.7 kao na stranici Izveštaj."""
    pdf = FPDF(format="A4")
    pdf.set_margins(MARGIN, MARGIN, MARGIN)
    pdf.set_auto_page_break(True, MARGIN)
    pdf.add_font(FONT, "", FONTS_DIR / "DejaVuSans.ttf")
    pdf.add_font(FONT, "B", FONTS_DIR / "DejaVuSans-Bold.ttf")
    pdf.set_title(TITLE)
    pdf.add_page()

    _font(pdf, SIZE_TITLE, bold=True)
    pdf.cell(0, LINE + 4, TITLE, new_x="LMARGIN", new_y="NEXT")
    _font(pdf, SIZE_TEXT + 1, color="--text-secondary")
    pdf.cell(0, LINE, SUBTITLE, new_x="LMARGIN", new_y="NEXT")

    _info(pdf, result)
    _savings(pdf, result)
    _summary(pdf, result)
    _comparison(pdf, result)
    _analysis(pdf, result)
    _conclusion(pdf, result)
    return bytes(pdf.output())
