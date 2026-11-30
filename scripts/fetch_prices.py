"""Preuzima satne day-ahead cene električne energije za Srbiju (Ember, CC-BY-4.0).

Ember objavljuje jednu ZIP arhivu sa fajlom po zemlji. Iz nje se čuva samo originalni
fajl za Srbiju: data/raw/ember_prices_serbia_hourly.csv (sve godine, vreme u UTC, EUR/MWh).
"""

import io
import sys
import zipfile
from pathlib import Path

import requests

URL = "https://files.ember-energy.org/public-downloads/price/outputs/european_wholesale_electricity_price_data_hourly.zip"
MEMBER = "Serbia.csv"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "ember_prices_serbia_hourly.csv"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova
    response = requests.get(URL, timeout=300)
    response.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        name = next(n for n in archive.namelist() if Path(n).name == MEMBER)
        content = archive.read(name)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(content)
    print(f"Sačuvano: {OUT} ({len(content)} bajtova)")


if __name__ == "__main__":
    main()
