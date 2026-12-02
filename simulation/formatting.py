"""Srpski format brojeva, datuma i vremena (UI specifikacija §19, tasks/05_ui_osnova.md §5.7).

Decimalni zarez, tačka za hiljade, jedinica uvek uz vrednost (snaga uvek u kW), 24-časovno vreme, datum dd.mm.gggg.
Koriste ga conclusions.py, poruke o greškama i app/, pa ne sme da zavisi od NiceGUI-ja.
"""

from datetime import date, datetime

MINUS = "−"  # znak minus (U+2212), kao u primerima „↓ −18,7 %“ (tasks/09_izvestaj.md §9.5)
MISSING = "—"  # vrednost koja ne postoji, npr. iskorišćenost solara kada je Σ PV = 0


def _number(value: float, decimals: int) -> str:
    """Broj sa zadatim brojem decimala, npr. 1250.5 → „1.250,5“."""
    text = f"{abs(value):,.{decimals}f}"  # engleski oblik: 1,250.5
    text = text.replace(",", " ").replace(".", ",").replace(" ", ".")
    # znak samo ako vrednost posle zaokruživanja nije nula (bez „−0,0“)
    if value < 0 and any(c not in "0,." for c in text):
        text = MINUS + text
    return text


def _signed(value: float, decimals: int, unit: str) -> str:
    """Promena sa znakom („+5,5 pp“, „−18,7 %“); nula posle zaokruživanja je „0 pp“ / „0 %“."""
    text = _number(value, decimals)
    if all(c in "0,." for c in text):
        return f"0 {unit}"
    return f"{'' if text.startswith(MINUS) else '+'}{text} {unit}"


def fmt_eur(value: float) -> str:
    return f"{_number(value, 2)} €"  # 412,50 €


def fmt_kwh(value: float) -> str:
    return f"{_number(value, 1)} kWh"  # 1.250,5 kWh


def fmt_kw(value: float) -> str:
    return f"{_number(value, 0)} kW"  # 930 kW


def fmt_kg(value: float) -> str:
    return f"{_number(value, 1)} kg"  # 842,3 kg


def fmt_pct(value: float | None, signed: bool = False) -> str:
    """87,6 %; sa signed=True promena sa znakom (−18,7 %). None se prikazuje kao „—“."""
    if value is None:
        return MISSING
    return _signed(value, 1, "%") if signed else f"{_number(value, 1)} %"


def fmt_pp(value: float | None, signed: bool = True) -> str:
    """Promena u procentnim poenima, podrazumevano sa znakom: +5,5 pp (bez znaka: 5,5 pp).
    None se prikazuje kao „—“."""
    if value is None:
        return MISSING
    return _signed(value, 1, "pp") if signed else f"{_number(value, 1)} pp"


def fmt_price(value: float) -> str:
    return f"{_number(value, 3)} €/kWh"  # 0,132 €/kWh (realne cene se razlikuju u 3. decimali)


def fmt_time(value: datetime) -> str:
    return value.strftime("%H:%M")  # 14:00


def fmt_date(value: date) -> str:
    return value.strftime("%d.%m.%Y")  # 02.01.2023


def fmt_day(value: date) -> str:
    return value.strftime("%d.%m.")  # 13.06. (oznaka dana na vremenskoj osi za više dana)


def fmt_datetime(value: datetime) -> str:
    return f"{fmt_date(value)} {fmt_time(value)}"  # 13.06.2023 14:00


def fmt_period(datum_od: date, datum_do: date) -> str:
    return f"{fmt_date(datum_od)} – {fmt_date(datum_do)}"  # uvek od – do, i za jedan dan


def plural(n: int, one: str, few: str, many: str) -> str:
    """Oblik imenice uz broj: 1 sat, 2 sata, 5 sati (21 sat, 22 sata, 11–14 sati)."""
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many
