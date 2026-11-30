"""Predlaže dane za scenarije na osnovu dnevne PV energije po kWp (OP-3).

Za svako godišnje doba ispisuje sunčane dane (najveća dnevna energija), oblačne dane
(najmanja) i tipične dane (najbliži medijani). Dani prelaska na letnje i zimsko vreme
(23 ili 25 sati) se ne predlažu.
"""

import sys

from build_dataset import load_pv, to_period

SEASONS = {
    "zima (dec–feb)": [12, 1, 2],
    "proleće (mar–maj)": [3, 4, 5],
    "leto (jun–avg)": [6, 7, 8],
    "jesen (sep–nov)": [9, 10, 11],
}
COUNT = 3


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")  # i poruke o greškama sadrže srpska slova
    pv = to_period(load_pv())
    hours = pv.groupby(pv.index.date).size()
    daily = pv.groupby(pv.index.date).sum()  # kWh/kWp, jer je korak 1 h
    daily = daily[hours == 24]

    for season, months in SEASONS.items():
        days = daily[[d.month in months for d in daily.index]]
        median = days.median()
        typical = (days - median).abs().nsmallest(COUNT).index
        print(f"\n{season}: {len(days)} dana, medijana {median:.2f} kWh/kWp")
        print("  sunčan:  " + ", ".join(f"{d} ({days[d]:.2f})" for d in days.nlargest(COUNT).index))
        print("  oblačan: " + ", ".join(f"{d} ({days[d]:.2f})" for d in days.nsmallest(COUNT).index))
        print("  tipičan: " + ", ".join(f"{d} ({days[d]:.2f})" for d in typical))


if __name__ == "__main__":
    main()
