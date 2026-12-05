"""Pravi dnevni profil osnovne potrošnje data centra (simulirano, OP-1).

Oblik prati primer iz docs/zadatak/izvori_podataka_za_projekat.md §4 (35 → 40 → 45 → 50 → 38 kW),
pomnožen približno 11,5 puta do Dashboard skale (~400–600 kW):
od 00 do 18 h raste za 10 kW po satu (400 → 580 kW), a od 19 do 23 h pada za 30 kW po satu (do 430 kW).

Rezultat: data/processed/base_load_profile.csv (24 reda, ponavljaju se za svaki dan perioda).
"""

import csv
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "processed" / "base_load_profile.csv"


def base_load_kw(hour):
    if hour <= 18:
        return 400 + 10 * hour
    return 580 - 30 * (hour - 18)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova
    rows = [(hour, base_load_kw(hour)) for hour in range(24)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["hour", "base_load_kw"])
        writer.writerows(rows)
    values = [kw for _, kw in rows]
    print(f"Sačuvano: {OUT}")
    print(f"24 sata, opseg {min(values)}–{max(values)} kW, dnevno {sum(values)} kWh")


if __name__ == "__main__":
    main()
