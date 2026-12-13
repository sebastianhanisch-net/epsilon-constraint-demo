"""Kern: Dominanz, die exakte Front (DP und Aufzählung als Wahrheit), die vier ε-Formen als adaptive Schleife und das Zählen der Löser-Aufrufe.

Beide Ziele werden maximiert. Eine Front ist hier die Menge der **verschiedenen** nicht dominierten Zielvektoren (gleiche Vektoren zählen einmal), aufsteigend nach
Ziel 1 und damit absteigend nach Ziel 2. Der ε-Constraint maximiert Ziel 1 unter der Nebenbedingung Ziel 2 ≥ ε und beginnt bei ε = 0; nach jedem Punkt wird
ε := Ziel 2 des Punktes + 1 gesetzt (adaptiv, ganzzahlig), und das Verfahren endet beim ersten unzulässigen Aufruf. Zähleinheit ist der **Löser-Aufruf**
(jede MIP-Lösung, der abschließende unzulässige Aufruf zählt mit); die lexikographische Form braucht zwei Aufrufe je zulässiges ε.

Der Löser ist ein Objekt mit `solve(a, b, eps, lb1) -> (p1, p2) | None` und dem Zähler `calls` (siehe `eps_solver.MilpSolver`); er maximiert a·p1 + b·p2
unter Kapazität, p2 ≥ eps und (falls gegeben) p1 ≥ lb1."""

from dataclasses import dataclass
from statistics import median

import numpy as np

from eps_scenario import Instanz

FORMEN = ("einfach", "lex", "M", "zusatz")
FORMEN_NAMEN = {
    "einfach": "einfach",
    "lex": "lexikographisch",
    "M": "Form M (großes Gewicht auf Ziel 1)",
    "zusatz": "Zusatzterm (Mavrotas-artig)",
}
ENUM_GRENZE = 22  # so viele Gegenstände darf die Aufzählung aller Teilmengen höchstens haben


def nd_filter(vecs) -> list[tuple[int, int]]:
    """Verschiedene nicht dominierte Zielvektoren (beide Ziele maximiert), aufsteigend nach Ziel 1. Dominiert wird, wer in beiden Zielen höchstens gleich und in einem schlechter ist."""
    best2 = -1
    out = []
    for a, b in sorted(set(vecs), key=lambda v: (-v[0], -v[1])):
        if b > best2:
            out.append((a, b))
            best2 = b
    out.sort()
    return out


def front_dp(inst: Instanz) -> list[tuple[int, int]]:
    """Wahrheit 1: Dynamische Programmierung über der Kapazität (Nemhauser-Ullmann). F[c] = nicht dominierte Vektoren aller Teilmengen mit Gewicht höchstens c."""
    C = inst.C
    F = [[(0, 0)] for _ in range(C + 1)]
    for j in range(inst.n):
        wj, a, b = inst.w[j], inst.p1[j], inst.p2[j]
        for c in range(C, wj - 1, -1):
            F[c] = nd_filter(F[c] + [(x + a, y + b) for (x, y) in F[c - wj]])
    return F[C]


def front_enum(inst: Instanz) -> list[tuple[int, int]]:
    """Wahrheit 2 (Definition): alle 2^n Teilmengen aufzählen, die zulässigen filtern. Nur für n ≤ ENUM_GRENZE."""
    if inst.n > ENUM_GRENZE:
        raise ValueError(f"Aufzählung nur bis n = {ENUM_GRENZE}")
    idx = np.arange(1 << inst.n, dtype=np.int64)
    W = np.zeros(idx.size, dtype=np.int64)
    A = np.zeros(idx.size, dtype=np.int64)
    B = np.zeros(idx.size, dtype=np.int64)
    for j in range(inst.n):
        bit = (idx >> j) & 1
        W += bit * inst.w[j]
        A += bit * inst.p1[j]
        B += bit * inst.p2[j]
    ok = W <= inst.C
    return nd_filter(zip(A[ok].tolist(), B[ok].tolist()))


@dataclass(frozen=True)
class Klassen:
    auf_front: int  # verschiedene zurückgegebene Punkte, die auf der Front liegen
    schwach: int  # nicht auf der Front, aber kein Frontpunkt ist in beiden Zielen strikt besser (schwach effizient)
    strikt: int  # in beiden Zielen strikt von einem Frontpunkt übertroffen (strikt dominiert)

    @property
    def ausserhalb(self) -> int:
        return self.schwach + self.strikt


def klassifiziere(punkte, F) -> Klassen:
    """Zerlegt die (verschiedenen) zurückgegebenen Punkte in: auf der Front / schwach effizient / strikt dominiert."""
    front = set(F)
    auf = schwach = strikt = 0
    for q in set(punkte):
        if q in front:
            auf += 1
        elif any(f[0] > q[0] and f[1] > q[1] for f in F):
            strikt += 1
        else:
            schwach += 1
    return Klassen(auf, schwach, strikt)


def eps_naechstes(punkt: tuple[int, int]) -> int:
    """Adaptive Fortsetzung bei ganzzahligen Zielen: das nächste ε ist Ziel 2 des letzten Punktes plus 1."""
    return punkt[1] + 1


def m_sicher(inst: Instanz) -> int:
    """M = Σp2 + 1: so groß, dass M·p1 + p2 die lexikographische Wahl trifft (u2 - v2 ≤ Σp2 und v1 - u1 ≥ 1 für alle Paare mit u1 < v1)."""
    return sum(inst.p2) + 1


def zielkoeffizienten(form: str, inst: Instanz, *, M: int | None = None, delta: float = 1e-3, r: float | None = None, stufe: int = 1) -> tuple[float, float]:
    """Koeffizienten (a, b) der Zielfunktion a·p1 + b·p2 der Form; `stufe` 2 ist die zweite Stufe der lexikographischen Form (max p2 bei p1 ≥ Stufe-1-Wert)."""
    if form == "einfach":
        return 1, 0
    if form == "lex":
        return (1, 0) if stufe == 1 else (0, 1)
    if form == "M":
        return (m_sicher(inst) if M is None else M), 1
    if form == "zusatz":
        return 1, delta / (sum(inst.p2) if r is None else r)
    raise ValueError(form)


@dataclass(frozen=True)
class Lauf:
    punkte: tuple[tuple[int, int], ...]  # in der Reihenfolge der Aufrufe (mit Wiederholungen, falls der Löser einen Punkt zweimal liefert)
    aufrufe: int  # Löser-Aufrufe dieses Laufs
    skalarisierungen: int  # verschiedene ε-Werte (lexikographisch: zwei Aufrufe je zulässige Skalarisierung)
    abbruch: str | None  # None, oder die Meldung, wenn der Löser einen Status außer 0 und 2 meldete


def eps_front(solver, inst: Instanz, form: str, *, M: int | None = None, delta: float = 1e-3, r: float | None = None, max_punkte: int = 5000) -> Lauf:
    """Adaptiver ε-Constraint auf Ziel 2 in einer der vier Formen. Statusfehler des Lösers beenden den Lauf mit Meldung, nie mit einem stillen Ergebnis."""
    pts: list[tuple[int, int]] = []
    eps = 0
    start = solver.calls
    skal = 0
    abbruch = None
    while True:
        try:
            skal += 1
            a, b = zielkoeffizienten(form, inst, M=M, delta=delta, r=r)
            q = solver.solve(a, b, eps=eps)
            if q is not None and form == "lex":
                a2, b2 = zielkoeffizienten(form, inst, stufe=2)
                q = solver.solve(a2, b2, eps=eps, lb1=q[0])
                if q is None:
                    abbruch = "lexikographisch: zweite Stufe unzulässig (kann bei gleichem ε nicht vorkommen)"
        except RuntimeError as e:
            abbruch = str(e)
            break
        if q is None:
            break
        pts.append(q)
        eps = eps_naechstes(q)
        if len(pts) >= max_punkte:
            abbruch = f"mehr als {max_punkte} Punkte"
            break
    return Lauf(tuple(pts), solver.calls - start, skal, abbruch)


def gepoolt(paare) -> float:
    """Gepoolt: Summe der Aufrufe geteilt durch Summe der Frontpunkte über die Stichprobe; `paare` = [(Aufrufe, |F|), ...]."""
    paare = list(paare)
    return sum(a for a, _ in paare) / sum(f for _, f in paare)


def instanz_median(paare) -> float:
    """Instanz-Median: Median der Verhältnisse Aufrufe ÷ |F| je Instanz (kleine Fronten zählen hier gleich viel wie große)."""
    return median(a / f for a, f in paare)
