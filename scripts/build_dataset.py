"""Spaja realne satne podatke u data/processed/simulation_data.csv.

Kolone: timestamp (lokalno vreme Europe/Belgrade, sa pomakom od UTC), pv_kw_per_kwp,
price_eur_per_kwh, co2_g_per_kwh.

Izvori: PVGIS (PV), Ember (cena), ENTSO-E proizvodnja po vrsti elektrane (faktor CO₂).
Svi izvori daju vreme u UTC. Vreme se pretvara u lokalno sa oznakom pomaka (+01:00 zimi,
+02:00 leti), pa nema rupa ni duplikata: 26. 3. 2023. ima 23 sata, a 29. 10. 2023. ima 25 sati.
"""

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"

PVGIS_RAW = RAW / "pvgis_novi_sad_2023.json"
PRICES_RAW = RAW / "ember_prices_serbia_hourly.csv"
GENERATION_RAW = RAW / "entsoe_generation_rs_2023.xml"

TZ = "Europe/Belgrade"
# Celi lokalni dani koje pokrivaju svi izvori. PVGIS 2023 počinje u 00:00 UTC (01:00 lokalno),
# pa 1. 1. 2023. nije ceo dan i period počinje 2. 1. 2023.
PERIOD_START = pd.Timestamp("2023-01-02 00:00", tz=TZ)
PERIOD_END = pd.Timestamp("2024-01-01 00:00", tz=TZ)  # isključivo

# Emisioni faktori po vrsti elektrane (ENTSO-E psrType) [g CO₂eq/kWh]: medijane životnog ciklusa,
# IPCC AR5 WG III (2014), Annex III, tabela A.III.2. Lignit se računa kao „Coal — PC“.
EMISSION_FACTORS = {
    "B01": 230,  # biomasa (Biomass — dedicated)
    "B02": 820,  # lignit (Coal — PC)
    "B04": 490,  # gas (Gas — Combined Cycle)
    "B10": 24,  # reverzibilne hidroelektrane (Hydropower)
    "B11": 24,  # protočne hidroelektrane (Hydropower)
    "B12": 24,  # akumulacione hidroelektrane (Hydropower)
    "B19": 11,  # vetar na kopnu (Wind onshore)
}

# Dozvoljeni opsezi kolona: (najmanje, najviše, jedinica). Donja granica cene je 0 jer u
# podacima za 2023. nema negativnih cena; ako se pojave, granicu menja autor, ne skripta.
RANGES = {
    "pv_kw_per_kwp": (0, 1.2, "kW/kWp"),
    "price_eur_per_kwh": (0, 1, "€/kWh"),
    "co2_g_per_kwh": (0, 1000, "g/kWh"),
}


def period_index():
    """Svi lokalni sati perioda, sa ispravnim prelaskom na letnje i zimsko vreme."""
    return pd.date_range(PERIOD_START, PERIOD_END, freq="h", inclusive="left", name="timestamp")


def to_period(series_utc):
    """Prevodi satnu seriju iz UTC u lokalno vreme i proverava da pokriva ceo period."""
    local = series_utc.tz_convert(TZ)
    if local.index.has_duplicates:
        raise ValueError(f"{series_utc.name}: duplikati u vremenu")
    result = local.reindex(period_index())
    missing = result[result.isna()]
    if not missing.empty:
        raise ValueError(f"{series_utc.name}: nedostaje {len(missing)} sati, prvi {missing.index[0]}")
    return result


def load_pv():
    """PV proizvodnja po 1 kWp [kW/kWp] iz PVGIS-a, po satima u UTC.

    PVGIS vrednost sa oznakom HH:10 UTC dodeljuje se satu HH:00-HH+1:00 UTC.
    P je u W za sistem od 1 kWp, pa je kW/kWp = P / 1000.
    """
    data = json.loads(PVGIS_RAW.read_text(encoding="utf-8"))
    hourly = pd.DataFrame(data["outputs"]["hourly"])
    times = pd.to_datetime(hourly["time"], format="%Y%m%d:%H%M", utc=True).dt.floor("h")
    return pd.Series(hourly["P"].to_numpy() / 1000, index=times, name="pv_kw_per_kwp")


def load_prices():
    """Day-ahead cena za Srbiju [€/kWh] iz Embera, po satima u UTC (€/MWh / 1000)."""
    raw = pd.read_csv(PRICES_RAW)
    times = pd.to_datetime(raw["Datetime (UTC)"], utc=True)
    return pd.Series(raw["Price (EUR/MWhe)"].to_numpy() / 1000, index=times, name="price_eur_per_kwh")


def load_generation():
    """Proizvodnja po vrsti elektrane [MW] iz ENTSO-E XML-a, po satima u UTC (kolona = psrType).

    ENTSO-E koristi krivu tipa A03: tačka se navodi samo kad se vrednost promeni i važi do
    sledeće tačke, pa se izostavljene pozicije popunjavaju prethodnom vrednošću.
    """
    root = ET.parse(GENERATION_RAW).getroot()
    columns = {}
    for series in root.findall("{*}TimeSeries"):
        if series.find("{*}inBiddingZone_Domain.mRID") is None:
            continue  # potrošnja (npr. pumpanje), ne proizvodnja
        psr = series.find("{*}MktPSRType/{*}psrType").text
        for period in series.findall("{*}Period"):
            if period.find("{*}resolution").text != "PT60M":
                raise ValueError(f"{psr}: očekivana satna rezolucija")
            start = pd.Timestamp(period.find("{*}timeInterval/{*}start").text)
            end = pd.Timestamp(period.find("{*}timeInterval/{*}end").text)
            index = pd.date_range(start, end, freq="h", inclusive="left")
            values = pd.Series(float("nan"), index=index)
            for point in period.findall("{*}Point"):
                position = int(point.find("{*}position").text)
                values.iloc[position - 1] = float(point.find("{*}quantity").text)
            columns.setdefault(psr, []).append(values.ffill())
    return pd.DataFrame({psr: pd.concat(parts) for psr, parts in columns.items()})


def co2_intensity(generation):
    """Satni faktor emisije [g CO₂/kWh] kao prosek emisionih faktora ponderisan proizvodnjom.

    Vrste bez faktora (B20 „ostalo“) se izostavljaju iz proseka.
    """
    known = generation[list(EMISSION_FACTORS)]
    missing = known.isna()
    if missing.any().any():
        hour = missing.any(axis=1).idxmax()  # prvi sat sa praznom vrednošću
        psr = missing.loc[hour].idxmax()  # prva vrsta prazna u tom satu
        raise ValueError(f"proizvodnja {psr}: prazna vrednost (NaN), prvi sat {hour.tz_convert(TZ)}")
    total = known.sum(axis=1)
    if (total <= 0).any():
        raise ValueError("postoji sat bez proizvodnje poznatih vrsta")
    return ((known * pd.Series(EMISSION_FACTORS)).sum(axis=1) / total).rename("co2_g_per_kwh")


def check_ranges(data):
    """Proverava da su vrednosti fizički smislene; hvata npr. pogrešnu jedinicu ili izostavljen korak."""
    for column, (low, high, unit) in RANGES.items():
        values = data[column]
        outside = values[(values < low) | (values > high)]
        if not outside.empty:
            raise ValueError(f"{column}: vrednost {outside.iloc[0]} {unit} van opsega {low}–{high} {unit}, "
                             f"prvi sat {outside.index[0]}")


def describe(series, unit):
    print(f"{series.name}: opseg {series.min():.4f}–{series.max():.4f} {unit}, prosek {series.mean():.4f}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova i €
    data = pd.concat([
        to_period(load_pv()),
        to_period(load_prices()),
        to_period(co2_intensity(load_generation())),
    ], axis=1)

    index = period_index()
    assert data.index.equals(index) and not data.index.has_duplicates and data.notna().all().all()
    check_ranges(data)

    out = data.round({"pv_kw_per_kwp": 4, "price_eur_per_kwh": 5, "co2_g_per_kwh": 1})
    out.index = out.index.map(lambda t: t.isoformat())
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_csv(PROCESSED / "simulation_data.csv")

    print(f"Sačuvano: {PROCESSED / 'simulation_data.csv'}")
    print(f"Period: {out.index[0]} – {out.index[-1]}, {len(out)} sati "
          f"({len(index.normalize().unique())} dana), bez rupa i duplikata")
    for column, (_, _, unit) in RANGES.items():
        describe(data[column], unit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
