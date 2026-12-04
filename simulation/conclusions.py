"""Tekstovi Detaljne analize i Zaključka iz rezultata simulacije (tasks/04_scenariji_i_runner.md §4.5).

Tekstove samo prikazuju Dashboard i Izveštaj. Svi brojevi dolaze iz rezultata (ništa unapred
upisano), a nepovoljan ishod se opisuje onakav kakav jeste, bez ulepšavanja.
Promene se uzimaju iz metrics.compare: iskorišćenost solara u pp, ostalo u % (00_plan.md §1.4).
"""

from dataclasses import dataclass

from simulation.formatting import fmt_eur, fmt_kg, fmt_kw, fmt_kwh, fmt_pct, fmt_pp, plural
from simulation.metrics import MetricComparison, compare
from simulation.models import STATUS_UNSCHEDULED, SimulationResult

STATUS_OK = "ok"
STATUS_WARNING = "upozorenje"


@dataclass
class CostChange:
    """Tekst kartice uštede na Izveštaju i u PDF-u (tasks/09_izvestaj.md §9.3)."""
    title: str  # „Ušteda u troškovima“, „Promena troškova“ ili „Bez promene troškova“
    value: str  # procenat bez znaka („14,6 %“), „0 %“ ili „—“ kada se ne računa
    amount: str  # iznos razlike bez znaka, npr. „188,20 €“ (prikazuje se podebljano)
    text: str  # nastavak posle iznosa, npr. „u odnosu na naivni raspored“
    favorable: bool | None  # iz metrics.compare; None ako troškovi nisu promenjeni


def cost_change(result: SimulationResult) -> CostChange:
    """Promena ukupnog troška Greedy rasporeda u odnosu na naivni (tasks/09 §9.3).

    Reč „ušteda“ se koristi samo kada je Greedy jeftiniji i pokrenuo je sve poslove. Ako ima
    nezavršenih poslova, naivni raspored plaća i njih, pa manji trošak nije ušteda za isti
    obavljeni posao (OP-7). Procenat se ne računa kada je naivni trošak 0 € (00_plan.md §1.4).
    """
    change = compare(result.naive.metrics, result.greedy.metrics)["total_cost_eur"]
    amount = fmt_eur(abs(change.difference))
    if change.favorable is None:  # bez promene: „0 %“ (ili „—“ kada je naivni trošak 0 €)
        return CostChange("Bez promene troškova", fmt_pct(change.difference_pct, signed=True),
                          amount, "u odnosu na naivni raspored", None)
    value = fmt_pct(None if change.difference_pct is None else abs(change.difference_pct))
    if not change.favorable:
        return CostChange("Promena troškova", value, amount, "više u odnosu na naivni raspored",
                          False)
    if result.greedy.metrics.unscheduled_count > 0:
        return CostChange("Promena troškova", value, amount, "manje u odnosu na naivni raspored",
                          True)
    return CostChange("Ušteda u troškovima", value, amount, "u odnosu na naivni raspored", True)


def _hours(n: int) -> str:
    return f"{n} {plural(n, 'sata', 'sata', 'sati')}"  # „tokom 1 sata“, „3 sata“, „5 sati“


def _status(change: MetricComparison) -> str:
    """Status stavke koja nije poboljšana: jednake vrednosti su „ok“, lošiji Greedy je
    „upozorenje“ (tasks/04 §4.5, pravilo ispod tabele)."""
    return STATUS_WARNING if change.favorable is False else STATUS_OK


def _unfinished_energy(result: SimulationResult) -> str:
    """Energija poslova koje Greedy nije pokrenuo: Σ snaga × trajanje, npr. „980,0 kWh“."""
    return fmt_kwh(sum(s.job.snaga_kw * s.job.trajanje_h for s in result.greedy.scheduled_jobs
                       if s.status == STATUS_UNSCHEDULED))


def detailed_analysis(result: SimulationResult) -> list[tuple[str, str, str]]:
    """Stavke Detaljne analize kao (status, naslov, opis), status ∈ {ok, upozorenje}."""
    naive, greedy = result.naive.metrics, result.greedy.metrics
    changes = compare(naive, greedy)
    items = []

    # Solar: prvo slučaj bez solarne proizvodnje (Σ PV = 0, iskorišćenost je tada None)
    if naive.solar_utilization_pct is None:
        items.append((STATUS_WARNING, "Nema solarne proizvodnje",
                      "u izabranom periodu solarna elektrana ne proizvodi energiju."))
    elif changes["solar_utilization_pct"].favorable:  # Greedy iskorišćenost > naivna
        items.append((STATUS_OK, "Efikasno korišćenje viška solarne energije",
                      "veći deo potrošnje je preusmeren na period najveće solarne proizvodnje."))
    else:
        items.append((_status(changes["solar_utilization_pct"]),
                      "Iskorišćenost solarne energije nije povećana",
                      f"{fmt_pct(greedy.solar_utilization_pct)} u odnosu na "
                      f"{fmt_pct(naive.solar_utilization_pct)} kod naivnog rasporeda."))

    # Vršna snaga iz mreže
    peak = changes["peak_grid_kw"]
    if peak.favorable:  # Greedy < naivni
        items.append((STATUS_OK, "Smanjenje vršne snage iz mreže",
                      f"vršna snaga je smanjena za {fmt_pct(-peak.difference_pct)} "
                      f"(sa {fmt_kw(naive.peak_grid_kw)} na {fmt_kw(greedy.peak_grid_kw)})."))
    else:
        items.append((_status(peak), "Vršna snaga iz mreže nije smanjena",
                      f"{fmt_kw(naive.peak_grid_kw)} kod naivnog i "
                      f"{fmt_kw(greedy.peak_grid_kw)} kod Greedy rasporeda."))

    # Poslovi (naivni raspored uvek pokreće sve poslove, pa se gleda Greedy)
    n = greedy.unscheduled_count
    if n == 0:
        items.append((STATUS_OK, "Svi poslovi završeni u roku",
                      "0 nezavršenih poslova, uz poštovanje svih definisanih rokova."))
    else:
        items.append((STATUS_WARNING, f"Nezavršeni poslovi: {n}",
                      "za njih nije pronađen termin u roku ispod maksimalne snage iz mreže. "
                      f"Naivni raspored plaća i ove poslove ({_unfinished_energy(result)}), "
                      "pa razlika u trošku i emisiji nije ušteda za isti obavljeni posao."))

    # Limit mreže: stavka postoji samo ako ga naivni raspored zaista probija
    if naive.limit_exceeded_hours > 0:
        # broj sati, ne vreme na satu („tokom 5 sati perioda“, a ne „u 5 sati“)
        text = (f"tokom {_hours(naive.limit_exceeded_hours)} perioda, najviše za "
                f"{fmt_kw(naive.max_limit_excess_kw)}")
        # Greedy ne dodaje poslove preko limita, ali ako osnovna potrošnja sama probija limit,
        # i njegov bilans ima sate preko limita, pa se ta tvrdnja tada izostavlja
        # (objašnjenje daje stavka „Upozorenje“).
        if greedy.limit_exceeded_hours == 0:
            text += "; Greedy raspored poštuje limit"
        items.append((STATUS_WARNING, "Naivni raspored probija limit mreže", text + "."))

    # Upozorenja iz run_simulation
    items += [(STATUS_WARNING, "Upozorenje", warning) for warning in result.warnings]
    return items


def _join(parts: list[str]) -> str:
    """„a“, „a i b“, „a, b i c“."""
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " i " + parts[-1]


def _same(result: SimulationResult) -> str:
    """„iste troškove energije i emisiju CO₂ [i iskorišćenost solarne energije]“."""
    same = ["troškove energije", "emisiju CO₂"]
    if result.naive.metrics.solar_utilization_pct is not None:
        same.append("iskorišćenost solarne energije")
    return f"iste {_join(same)}"


def _all_jobs_conclusion(result: SimulationResult, changes: dict) -> str:
    """Greedy je pokrenuo sve poslove: šta se poboljšalo, pa šta se pogoršalo."""
    naive, greedy = result.naive.metrics, result.greedy.metrics
    improved, worsened = [], []  # dopune za „omogućava …“ i „dovodi do …“

    cost = changes["total_cost_eur"]
    if cost.favorable:
        improved.append(f"uštedu od {fmt_pct(-cost.difference_pct)} u troškovima energije")
    elif cost.favorable is False:
        worsened.append("povećanja troškova energije " + (
            f"za {fmt_pct(cost.difference_pct)}" if cost.difference_pct is not None  # naivni 0 €
            else f"sa {fmt_eur(naive.total_cost_eur)} na {fmt_eur(greedy.total_cost_eur)}"))

    co2 = changes["total_co2_kg"]
    if co2.favorable:
        improved.append(f"smanjenje emisije CO₂ za {fmt_pct(-co2.difference_pct)}")
    elif co2.favorable is False:
        worsened.append("povećanja emisije CO₂ " + (
            f"za {fmt_pct(co2.difference_pct)}" if co2.difference_pct is not None  # naivni 0 kg
            else f"sa {fmt_kg(naive.total_co2_kg)} na {fmt_kg(greedy.total_co2_kg)}"))

    solar = changes["solar_utilization_pct"]  # None ako nema solarne proizvodnje
    if solar.favorable:
        improved.append("povećanje iskorišćenosti solarne energije za "
                        + fmt_pp(solar.difference, signed=False))
    elif solar.favorable is False:
        worsened.append("smanjenja iskorišćenosti solarne energije za "
                        + fmt_pp(-solar.difference, signed=False))

    if improved and worsened:
        return f"Greedy raspored omogućava {_join(improved)}, ali dovodi do {_join(worsened)}."
    if improved:
        return f"Greedy raspored omogućava {_join(improved)}."
    if worsened:
        return f"Greedy raspored dovodi do {_join(worsened)}."
    return f"Greedy raspored daje {_same(result)} kao naivni raspored."


def _unfinished_jobs_conclusion(result: SimulationResult, changes: dict) -> str:
    """Greedy nije pokrenuo sve poslove (OP-7): bez reči „ušteda“, jer naivni raspored plaća
    i poslove koje Greedy nije pokrenuo; promene se navode kao „manji / veći“."""
    naive, greedy = result.naive.metrics, result.greedy.metrics
    parts = []
    for key, noun, smaller, larger, fmt in (
            ("total_cost_eur", "trošak energije", "manji", "veći", fmt_eur),
            ("total_co2_kg", "emisiju CO₂", "manju", "veću", fmt_kg)):
        change = changes[key]
        if change.favorable is None:  # bez promene
            continue
        word = smaller if change.difference < 0 else larger
        if change.difference_pct is None:  # naivna vrednost 0, % se ne računa (00_plan.md §1.4)
            parts.append(f"{word} {noun} ({fmt(getattr(greedy, key))} umesto "
                         f"{fmt(getattr(naive, key))})")
        else:
            parts.append(f"{fmt_pct(abs(change.difference_pct))} {word} {noun}")
    solar = changes["solar_utilization_pct"]
    if solar.favorable is not None:
        word = "veću" if solar.difference > 0 else "manju"
        parts.append(f"{fmt_pp(abs(solar.difference), signed=False)} {word} "
                     "iskorišćenost solarne energije")

    n = greedy.unscheduled_count
    jobs = (f"{n} {plural(n, 'posao', 'posla', 'poslova')} ({_unfinished_energy(result)}), "
            f"{plural(n, 'koji', 'koje', 'koje')} naivni raspored plaća")
    if not parts:
        return f"Greedy raspored daje {_same(result)} kao naivni raspored, ali nije pokrenuo {jobs}."
    return (f"Greedy raspored ima {_join(parts)}, ali nije pokrenuo {jobs}. "
            "Zato ova razlika nije ušteda za isti obavljeni posao.")


def conclusion(result: SimulationResult) -> str:
    """Jedna do dve rečenice o promenama pokazatelja (tasks/04 §4.5).

    Ako Greedy nije pokrenuo sve poslove, razlika u trošku i emisiji se ne naziva uštedom (OP-7).
    """
    changes = compare(result.naive.metrics, result.greedy.metrics)
    if result.greedy.metrics.unscheduled_count > 0:
        return _unfinished_jobs_conclusion(result, changes)
    return _all_jobs_conclusion(result, changes)
