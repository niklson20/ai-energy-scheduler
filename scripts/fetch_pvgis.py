"""Preuzima satni PV profil za Novi Sad (2023) sa PVGIS API-ja.

Rezultat: data/raw/pvgis_novi_sad_2023.json (originalni odgovor API-ja).
Proizvodnja se računa za 1 kWp, pa se kasnije može skalirati na bilo koju instalisanu snagu.
"""

import sys
from pathlib import Path

import requests

URL = "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc"
PARAMS = {
    "lat": 45.25,  # Novi Sad
    "lon": 19.84,
    "startyear": 2023,  # poslednja godina dostupna u PVGIS-SARAH3
    "endyear": 2023,
    "pvcalculation": 1,
    "peakpower": 1,  # kWp
    "loss": 14,  # gubici sistema [%], podrazumevana vrednost PVGIS-a
    "optimalangles": 1,  # PVGIS bira optimalni nagib i orijentaciju
    "outputformat": "json",
}
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "pvgis_novi_sad_2023.json"


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # srpska slova u Windows konzoli
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova
    response = requests.get(URL, params=PARAMS, timeout=120)
    response.raise_for_status()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(response.content)
    print(f"Sačuvano: {OUT} ({len(response.content)} bajtova)")


if __name__ == "__main__":
    main()
