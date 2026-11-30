"""Preuzima stvarnu proizvodnju po vrsti elektrane za Srbiju (2023) sa ENTSO-E Transparency Platform.

Serija: Actual Generation per Production Type [16.1.B&C], documentType A75.
Token se čita iz .env (ENTSOE_API_TOKEN=...), koji nije u repozitorijumu.
Rezultat: data/raw/entsoe_generation_rs_2023.xml (originalni XML odgovor API-ja).
"""

import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "raw" / "entsoe_generation_rs_2023.xml"
URL = "https://web-api.tp.entsoe.eu/api"
PARAMS = {
    "documentType": "A75",  # Actual Generation per Production Type
    "processType": "A16",  # Realised
    "in_Domain": "10YCS-SERBIATSOV",  # Srbija
    "periodStart": "202301010000",  # UTC
    "periodEnd": "202401010000",
}


def read_token():
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        key, _, value = line.partition("=")
        if key.strip() == "ENTSOE_API_TOKEN":
            return value.strip().strip("\"'")
    raise SystemExit("U .env fajlu nema ENTSOE_API_TOKEN.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova
    response = requests.get(URL, params={**PARAMS, "securityToken": read_token()}, timeout=300)
    response.raise_for_status()
    if "<Reason>" in response.text:
        raise SystemExit(f"ENTSO-E je odbio zahtev:\n{response.text[:1000]}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(response.content)
    print(f"Sačuvano: {OUT} ({len(response.content)} bajtova)")


if __name__ == "__main__":
    main()
