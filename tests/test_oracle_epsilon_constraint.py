"""Orakel-Test epsilon-constraint-demo: die Front und die Aufrufzahlen der vier Formen gegen unabhängige Rechenwege.

Wahrheit der Front: (1) Definition über alle 2^n Teilmengen (hier in den Tests geschrieben, nicht der Kern), (2) die DP des Kerns, (3) die Aufzählung des Kerns. Die Formen laufen mit dem echten
Löser (HiGHS über scipy.milp) und, als dritter Weg, mit CP-SAT (ortools, nur hier im Test). Aufrufzahlen sind Konstruktion: Form M |F| + 1, lexikographisch 2|F| + 1, einfach und
Zusatzterm Punkte + 1. Die Zahl der Punkte außerhalb der Front (einfache Form) hängt vom Löser ab und wird nur als Eigenschaft (nie strikt dominiert, Front nach dem Filtern vollständig) geprüft."""

import pytest
from helpers import alle_zulaessigen, nd_nach_definition

import eps_kern as K
import eps_scenario as S
import eps_solver as V

INSTANZEN = [(fam, R, n, seed) for fam in S.FAMILIEN for R in (10, 100) for n in (8, 11) for seed in range(2)]  # 24 kleine Instanzen


@pytest.mark.parametrize("fam,R,n,seed", INSTANZEN)
def test_front_dreifach_und_alle_formen_gegen_die_front(fam, R, n, seed):
    inst = S.make_instance(fam, R, n, seed)
    wahrheit = nd_nach_definition([v for v, _ in alle_zulaessigen(inst)])
    assert K.front_dp(inst) == wahrheit == K.front_enum(inst)
    P = len(wahrheit)
    for form in K.FORMEN:
        sv = V.MilpSolver(inst)
        lauf = K.eps_front(sv, inst, form)
        assert lauf.abbruch is None
        assert K.nd_filter(lauf.punkte) == wahrheit, form                                   # nach dem Filtern vollständig und nur Frontpunkte
        kl = K.klassifiziere(lauf.punkte, wahrheit)
        assert kl.strikt == 0                                                                # nie ein strikt dominierter Punkt
        assert V.pruefe_log(inst, wahrheit, sv.log) == [], form                              # jeder Aufruf besteht den Prüfer
        if form == "M":
            assert lauf.aufrufe == P + 1 and kl.ausserhalb == 0
        elif form == "lex":
            assert lauf.aufrufe == 2 * P + 1 and kl.ausserhalb == 0
        else:
            assert lauf.aufrufe == len(set(lauf.punkte)) + 1 == P + kl.ausserhalb + 1       # P + a + 1
        assert lauf.skalarisierungen == len(lauf.punkte) + 1


def test_cpsat_als_dritter_weg_lexikographisch_und_einfach():
    cp = pytest.importorskip("ortools.sat.python.cp_model")
    for fam, R, n, seed in INSTANZEN[::3]:
        inst = S.make_instance(fam, R, n, seed)
        wahrheit = K.front_dp(inst)

        def call(coef, eps, lb1=None):
            m = cp.CpModel()
            x = [m.NewBoolVar(f"x{j}") for j in range(inst.n)]
            m.Add(sum(inst.w[j] * x[j] for j in range(inst.n)) <= inst.C)
            m.Add(sum(inst.p2[j] * x[j] for j in range(inst.n)) >= eps)
            if lb1 is not None:
                m.Add(sum(inst.p1[j] * x[j] for j in range(inst.n)) >= lb1)
            m.Maximize(sum(coef[j] * x[j] for j in range(inst.n)))
            s = cp.CpSolver()
            s.parameters.num_workers = 1
            st = s.Solve(m)
            if st == cp.INFEASIBLE:
                return None
            assert st == cp.OPTIMAL
            xv = [s.Value(v) for v in x]
            return sum(inst.p1[j] * xv[j] for j in range(inst.n)), sum(inst.p2[j] * xv[j] for j in range(inst.n))

        pts, eps, calls = [], 0, 0
        while True:
            q = call(inst.p1, eps)
            calls += 1
            if q is None:
                break
            q = call(inst.p2, eps, lb1=q[0])
            calls += 1
            pts.append(q)
            eps = K.eps_naechstes(q)
        assert sorted(pts) == wahrheit and calls == 2 * len(wahrheit) + 1


def test_zweig_jede_variante_weicht_irgendwo_ab():
    """Zweig-Test: jede Variante (Form, Gleichstandswahl, M) unterscheidet sich auf mindestens einer Instanz von der Nachbarvariante; sonst liefe sie nie anders."""
    from helpers import BruteSolver

    ungleich_einfach_gut_schlecht = ungleich_M1_Msicher = ungleich_lex_M_aufrufe = False
    for fam, R, n, seed in INSTANZEN:
        inst = S.make_instance(fam, R, n, seed)
        gut = K.eps_front(BruteSolver(inst, "gut"), inst, "einfach")
        schlecht = K.eps_front(BruteSolver(inst, "schlecht"), inst, "einfach")
        ungleich_einfach_gut_schlecht |= set(gut.punkte) != set(schlecht.punkte)
        m1 = K.eps_front(BruteSolver(inst), inst, "M", M=1)
        ms = K.eps_front(BruteSolver(inst), inst, "M")
        ungleich_M1_Msicher |= set(m1.punkte) != set(ms.punkte) or m1.aufrufe != ms.aufrufe
        lex = K.eps_front(BruteSolver(inst), inst, "lex")
        ungleich_lex_M_aufrufe |= lex.aufrufe != ms.aufrufe
    assert ungleich_einfach_gut_schlecht and ungleich_M1_Msicher and ungleich_lex_M_aufrufe
