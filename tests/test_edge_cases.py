"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen: n = 1, n = 2, Kapazität 0, Front mit einem Punkt, alle Werte gleich, Gleichstände, Reglerränder."""

import pytest
from helpers import BruteSolver

import eps_constants as C
import eps_evaluation as ev
import eps_kern as K
import eps_raster as R
import eps_scenario as S
import eps_solver as V
from eps_scenario import Instanz


def _inst(w, p1, p2, C_=None):
    return Instanz("unc", 10, 0, tuple(w), tuple(p1), tuple(p2), sum(w) // 2 if C_ is None else C_)


def test_n_gleich_1_nichts_passt():
    """Eine Sendung, Kapazität ⌊w/2⌋ < w: nur die leere Ladung ist zulässig. Front = {(0, 0)}, alle Formen: 2 Aufrufe (ε = 0 zulässig, ε = 1 unzulässig), lexikographisch 3."""
    inst = _inst([7], [5], [4])
    assert K.front_dp(inst) == K.front_enum(inst) == [(0, 0)]
    for form, aufrufe in (("einfach", 2), ("M", 2), ("zusatz", 2), ("lex", 3)):
        lauf = K.eps_front(V.MilpSolver(inst), inst, form)
        assert lauf.punkte == ((0, 0),) and lauf.aufrufe == aufrufe, form


def test_n_gleich_2_und_gleichstand():
    """Zwei Sendungen gleichen Volumens und gleicher Werte: nur eine passt; die Front hat einen Punkt (gleiche Vektoren zählen einmal)."""
    inst = _inst([4, 4], [3, 3], [2, 2], C_=4)
    assert K.front_dp(inst) == K.front_enum(inst) == [(3, 2)]
    lauf = K.eps_front(V.MilpSolver(inst), inst, "M")
    assert lauf.punkte == ((3, 2),) and lauf.aufrufe == 2


def test_kapazitaet_null_und_alles_passt():
    assert K.front_dp(_inst([5, 5], [1, 2], [2, 1], C_=0)) == [(0, 0)]
    alles = _inst([1, 1, 1], [1, 2, 3], [3, 2, 1], C_=3)
    assert K.front_dp(alles) == [(6, 6)] == K.front_enum(alles)
    assert R.raster_aufrufe([(6, 6)], 1) == 1


def test_alle_werte_gleich_gibt_eine_kurze_front():
    inst = _inst([2, 2, 2, 2], [5, 5, 5, 5], [5, 5, 5, 5], C_=4)
    F = K.front_dp(inst)
    assert F == K.front_enum(inst) == [(10, 10)]
    assert K.eps_front(BruteSolver(inst), inst, "lex").aufrufe == 2 * len(F) + 1


def test_front_mit_einem_punkt_alle_formen_und_pruefer():
    inst = S.make_instance("pos", 10, 8, 4)
    F = K.front_dp(inst)
    assert F == K.front_enum(inst)
    for form in K.FORMEN:
        sv = V.MilpSolver(inst)
        lauf = K.eps_front(sv, inst, form)
        assert K.nd_filter(lauf.punkte) == F and V.pruefe_log(inst, F, sv.log) == []


def test_max_punkte_bricht_ab_statt_zu_haengen():
    inst = _inst([1, 1, 1], [1, 2, 3], [3, 2, 1], C_=3)

    class Dauerlaeufer:
        calls = 0

        def solve(self, a, b, eps=None, lb1=None):
            self.calls += 1
            return (1, 1)

    lauf = K.eps_front(Dauerlaeufer(), inst, "M", max_punkte=10)
    assert lauf.abbruch and len(lauf.punkte) == 10


@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
def test_reglerraender_rechnen_und_die_front_stimmt(n):
    inst = S.make_instance("neg", 10, n, 0)
    F = K.front_dp(inst)
    if n <= K.ENUM_GRENZE:
        assert F == K.front_enum(inst)
    assert len(F) >= 1 and all(a[0] < b[0] and a[1] > b[1] for a, b in zip(F, F[1:]))


def test_verdikte_ohne_nenner_null():
    z = ev.raster_zahlen([(5, 7)], 1)
    assert z["P"] == 1 and z["aufrufe"] == 1 and z["je_punkt"] == 1.0 and z["gefunden"] == 1
    kind, text = ev.verdict_raster(z, 1)
    assert kind == "info" and "= 1 Aufruf (" in text and "1 Aufrufe" not in text
