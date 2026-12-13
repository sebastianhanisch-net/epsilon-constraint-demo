"""Löser-Hülle um `scipy.optimize.milp` (HiGHS) und der Prüfer für jeden einzelnen Löser-Aufruf.

Die Hülle zählt jeden Aufruf, erlaubt nur die Status 0 (optimal) und 2 (unzulässig) und bricht bei jedem anderen mit `LoeserStatusFehler` ab, statt einen Zielwert
zu lesen, der keiner ist. `mip_rel_gap = 0` steht an jeder Aufrufstelle; weitere Optionen (zum Beispiel `mip_feasibility_tolerance`, `mip_abs_gap`, `random_seed`)
reicht scipy mit einer Warnung an HiGHS durch. Die Prüfer-Funktionen rechnen unabhängig vom Löser: Kapazität, Rückrechnung des Zielvektors, ε, und den
Zielwert gegen die exakte Front (in Brüchen)."""

import warnings
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from eps_scenario import Instanz

STANDARD_OPTIONEN = {"mip_rel_gap": 0.0, "disp": False, "time_limit": 120.0}


class LoeserStatusFehler(RuntimeError):
    """Der Löser meldete weder optimal (0) noch unzulässig (2): Zeitgrenze, Numerikfehler oder Ähnliches."""


@dataclass(frozen=True)
class Aufruf:
    a: float  # Zielfunktion a·p1 + b·p2 (maximiert)
    b: float
    eps: int | None  # Nebenbedingung p2 ≥ eps
    lb1: int | None  # Nebenbedingung p1 ≥ lb1 (zweite Stufe der lexikographischen Form)
    status: int
    x: tuple[int, ...] | None
    vec: tuple[int, int] | None  # aus x zurückgerechnet, nicht vom Löser übernommen


class MilpSolver:
    """`solve(a, b, eps, lb1)`: maximiert a·p1 + b·p2 über binäre x mit Kapazität, optional p2 ≥ eps und p1 ≥ lb1. Rückgabe (p1, p2) oder None (unzulässig)."""

    def __init__(self, inst: Instanz, optionen: dict | None = None):
        self.inst = inst
        self.optionen = dict(STANDARD_OPTIONEN)
        self.optionen.update(optionen or {})
        self.log: list[Aufruf] = []
        self._w = np.array(inst.w, dtype=float)
        self._p1 = np.array(inst.p1, dtype=float)
        self._p2 = np.array(inst.p2, dtype=float)

    @property
    def calls(self) -> int:
        return len(self.log)

    def solve(self, a: float, b: float, eps: int | None = None, lb1: int | None = None):
        from scipy.optimize import Bounds, LinearConstraint, milp  # schwerer Import erst hier (kürzerer Kaltstart)

        rows, lo, hi = [self._w], [-np.inf], [float(self.inst.C)]
        if eps is not None:
            rows.append(self._p2)
            lo.append(float(eps))
            hi.append(np.inf)
        if lb1 is not None:
            rows.append(self._p1)
            lo.append(float(lb1))
            hi.append(np.inf)
        c = -(a * self._p1 + b * self._p2)
        n = self.inst.n
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # scipy warnt bei Optionen, die es nicht selbst kennt, und reicht sie trotzdem durch
            res = milp(c, constraints=LinearConstraint(np.array(rows), np.array(lo), np.array(hi)), integrality=np.ones(n),
                       bounds=Bounds(np.zeros(n), np.ones(n)), options=self.optionen)
        if res.status == 2:
            self.log.append(Aufruf(a, b, eps, lb1, 2, None, None))
            return None
        if res.status != 0 or res.x is None:
            self.log.append(Aufruf(a, b, eps, lb1, int(res.status), None, None))
            raise LoeserStatusFehler(f"Löser-Status {res.status}: {res.message}")
        x = tuple(int(v) for v in np.rint(res.x))
        vec = (sum(p * v for p, v in zip(self.inst.p1, x)), sum(p * v for p, v in zip(self.inst.p2, x)))
        self.log.append(Aufruf(a, b, eps, lb1, 0, x, vec))
        return vec


def zielwert(a: float, b: float, vec: tuple[int, int]) -> Fraction:
    """Exakter Zielwert a·p1 + b·p2 in Brüchen (a und b als die Gleitkommazahlen, die der Löser bekam)."""
    return Fraction(a) * vec[0] + Fraction(b) * vec[1]


def bester_wert(F, a: float, b: float, eps, lb1) -> Fraction | None:
    """Optimaler Zielwert nach der exakten Front: unter den Frontpunkten mit p2 ≥ eps und p1 ≥ lb1 der beste. Das Maximum einer in beiden Zielen nicht fallenden Zielfunktion
    liegt immer auf einem Frontpunkt (ein dominierender Frontpunkt ist zulässig und nicht schlechter). None: kein Frontpunkt zulässig, also ist das Problem unzulässig."""
    werte = [zielwert(a, b, f) for f in F if (eps is None or f[1] >= eps) and (lb1 is None or f[0] >= lb1)]
    return max(werte) if werte else None


def pruefe_aufruf(inst: Instanz, F, auf: Aufruf) -> list[str]:
    """Befunde zu einem Löser-Aufruf (leer = bestanden). Regeln: Status 0 oder 2; bei 2 darf kein Frontpunkt zulässig sein; bei 0: x binär, Kapazität, Rückrechnung des
    Vektors, ε und lb1 eingehalten, exakter Zielwert gleich dem besten Wert nach der exakten Front."""
    f: list[str] = []
    if auf.status not in (0, 2):
        return [f"Status {auf.status}"]
    soll = bester_wert(F, auf.a, auf.b, auf.eps, auf.lb1)
    if auf.status == 2:
        if soll is not None:
            f.append("als unzulässig gemeldet, obwohl ein Frontpunkt zulässig ist")
        return f
    if auf.x is None or auf.vec is None:
        return ["optimal gemeldet ohne Lösung"]
    if any(v not in (0, 1) for v in auf.x):
        f.append("x nicht binär")
    if sum(w * v for w, v in zip(inst.w, auf.x)) > inst.C:
        f.append("Kapazität verletzt")
    vec = (sum(p * v for p, v in zip(inst.p1, auf.x)), sum(p * v for p, v in zip(inst.p2, auf.x)))
    if vec != tuple(auf.vec):
        f.append("gemeldeter Zielvektor stimmt nicht mit x überein")
    if auf.eps is not None and vec[1] < auf.eps:
        f.append("ε verletzt")
    if auf.lb1 is not None and vec[0] < auf.lb1:
        f.append("Bedingung der zweiten Stufe (p1 ≥ Wert der ersten Stufe) verletzt")
    if soll is None:
        f.append("als lösbar gemeldet, obwohl kein Frontpunkt zulässig ist")
    elif zielwert(auf.a, auf.b, vec) < soll:
        f.append("als optimal gemeldet, der exakte Zielwert liegt unter dem Optimum")
    return f


def pruefe_log(inst: Instanz, F, log) -> list[tuple[int, list[str]]]:
    """Prüft jeden Aufruf; Rückgabe: [(Nummer des Aufrufs ab 1, Befunde)] nur für auffällige Aufrufe."""
    return [(i + 1, b) for i, auf in enumerate(log) if (b := pruefe_aufruf(inst, F, auf))]
