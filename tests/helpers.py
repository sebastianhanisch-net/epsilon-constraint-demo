"""Hilfen der Tests: die Mini-Instanz des Handbeispiels und ein Brute-Force-„Löser“, der nach der Definition arbeitet (alle 2^n Teilmengen), nicht mit derselben Funktion wie der Kern."""

import itertools

from eps_scenario import Instanz

# Handbeispiel (von Hand nachrechenbar): 8 Sendungen, Kapazität 19; 132 zulässige Teilmengen; Front (Erlös, Pünktlichkeit):
HAND_W = (6, 6, 4, 7, 4, 3, 7, 1)
HAND_P1 = (9, 5, 3, 1, 1, 2, 2, 2)
HAND_P2 = (5, 6, 2, 8, 1, 9, 3, 7)
HAND_FRONT = [(10, 30), (14, 29), (18, 27), (19, 22)]


def hand_instanz() -> Instanz:
    return Instanz("neg", 10, 0, HAND_W, HAND_P1, HAND_P2, 19)


def alle_zulaessigen(inst):
    """Alle zulässigen Teilmengen: Liste (Zielvektor, Maske). Nach der Definition, ohne eps_kern."""
    out = []
    for mask in range(1 << inst.n):
        if sum(inst.w[j] for j in range(inst.n) if mask >> j & 1) <= inst.C:
            out.append(((sum(inst.p1[j] for j in range(inst.n) if mask >> j & 1), sum(inst.p2[j] for j in range(inst.n) if mask >> j & 1)), mask))
    return out


class BruteSolver:
    """Löser nach der Definition: maximiert a·p1 + b·p2 unter p2 ≥ eps und p1 ≥ lb1 über alle Teilmengen. Bei Gleichstand wählt `tie` den Vektor:
    'schlecht' = kleinstes p2 (schwach effizient möglich), 'gut' = größtes p2. Zählt die Aufrufe wie der echte Löser."""

    def __init__(self, inst, tie="schlecht"):
        self.vecs = sorted({v for v, _ in alle_zulaessigen(inst)})
        self.tie = tie
        self.calls = 0

    def solve(self, a, b, eps=None, lb1=None):
        self.calls += 1
        cand = [v for v in self.vecs if (eps is None or v[1] >= eps) and (lb1 is None or v[0] >= lb1)]
        if not cand:
            return None
        best = max(a * v[0] + b * v[1] for v in cand)
        opt = sorted(v for v in cand if a * v[0] + b * v[1] == best)
        return opt[0] if self.tie == "schlecht" else opt[-1]


def nd_nach_definition(vecs):
    """Front nach der Definition (kein anderer Vektor ist in beiden Zielen ≥ und verschieden)."""
    vs = sorted(set(vecs))
    return [v for v in vs if not any(u != v and u[0] >= v[0] and u[1] >= v[1] for u in vs)]


def alle_paare_m_stern(inst):
    """M* = größtes (u2 - v2)/(v1 - u1) über Paare zulässiger Vektoren mit u1 < v1 (Brüche)."""
    from fractions import Fraction

    vs = sorted({v for v, _ in alle_zulaessigen(inst)})
    return max((Fraction(u[1] - v[1], v[0] - u[0]) for u, v in itertools.product(vs, vs) if u[0] < v[0]), default=Fraction(0))
