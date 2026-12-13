"""Festes ε-Raster: Orakel auf der Front gegen Brute-Force-Raster (Definition) und gegen den echten Löser; Aufrufzahl ⌊Spanne/s⌋ + 1."""

import pytest
from helpers import HAND_FRONT, BruteSolver

import eps_kern as K
import eps_raster as R
import eps_scenario as S
import eps_solver as V


def _brute_raster(inst, s):
    """Raster nach der Definition: je ε ein Löser-Aufruf (Form M, Brute Force über alle Teilmengen), gefundene Punkte und Aufrufzahl."""
    F = K.front_dp(inst)
    b = sorted(f[1] for f in F)
    sv = BruteSolver(inst)
    a, c = K.zielkoeffizienten("M", inst)
    gef = {sv.solve(a, c, eps=e) for e in range(b[0], b[-1] + 1, s)}
    return gef, sv.calls


def test_hand_spanne_und_aufrufe(mini):
    assert R.front_p2(HAND_FRONT) == [22, 27, 29, 30] and R.spanne(HAND_FRONT) == 8      # Spanne 30 - 22
    assert R.raster_aufrufe(HAND_FRONT, 1) == 9 and R.raster_aufrufe(HAND_FRONT, 2) == 5 and R.raster_aufrufe(HAND_FRONT, 3) == 3 and R.raster_aufrufe(HAND_FRONT, 5) == 2
    assert R.raster_aufrufe(HAND_FRONT, 9) == 1 and R.raster_aufrufe(HAND_FRONT, 100) == 1
    assert R.dichte(HAND_FRONT) == pytest.approx(4 / 9)
    assert R.aufrufe_je_punkt(HAND_FRONT, 1) == pytest.approx(9 / 4)
    with pytest.raises(ValueError):
        R.raster_aufrufe(HAND_FRONT, 0)


@pytest.mark.parametrize("s", [1, 2, 3, 5, 8, 9])
def test_hand_raster_orakel_gegen_brute_force(mini, s):
    gef, aufrufe = _brute_raster(mini, s)
    assert gef == R.raster_gefunden(HAND_FRONT, s)
    assert aufrufe == R.raster_aufrufe(HAND_FRONT, s)


def test_hand_schrittweite_1_findet_alles_gross_nicht(mini):
    assert R.raster_gefunden(HAND_FRONT, 1) == set(HAND_FRONT)
    assert R.raster_gefunden(HAND_FRONT, 5) == {(19, 22), (18, 27)}                    # ε = 22 und 27: die Punkte mit Pünktlichkeit 29 und 30 fehlen
    assert any(len(R.raster_gefunden(HAND_FRONT, s)) < len(HAND_FRONT) for s in range(2, 10))
    assert R.raster_gefunden(HAND_FRONT, 9) == {(19, 22)}                             # nur ε = 22: ein Aufruf, ein Punkt


@pytest.mark.parametrize("fam", S.FAMILIEN)
def test_raster_orakel_gegen_brute_force_auf_zufallsinstanzen(fam):
    for seed in range(4):
        inst = S.make_instance(fam, 10, 10, seed)
        F = K.front_dp(inst)
        for s in (1, 2, 3, 5):
            gef, aufrufe = _brute_raster(inst, s)
            assert gef == R.raster_gefunden(F, s), (fam, seed, s)
            assert aufrufe == R.raster_aufrufe(F, s)
        assert R.raster_gefunden(F, 1) == set(F)                                       # Schrittweite 1: vollständig
        assert R.anteil_gefunden(F, 1) == 1.0


def test_raster_mit_dem_echten_loeser_stimmt_mit_dem_orakel(mini):
    for s in (1, 2, 5):
        sv = V.MilpSolver(mini)
        gef = R.raster_lauf(sv, mini, s, HAND_FRONT)
        assert gef == R.raster_gefunden(HAND_FRONT, s) and sv.calls == R.raster_aufrufe(HAND_FRONT, s)


def test_raster_kostet_mehr_als_adaptiv_bei_duenner_front(mini):
    P = len(HAND_FRONT)
    assert R.raster_aufrufe(HAND_FRONT, 1) == 9 > P + 1 == 5                           # Raster 9 Aufrufe, adaptiv (Form M) 5


def test_front_mit_einem_punkt():
    assert R.spanne([(5, 7)]) == 0 and R.raster_aufrufe([(5, 7)], 1) == 1 and R.raster_gefunden([(5, 7)], 3) == {(5, 7)} and R.dichte([(5, 7)]) == 1.0
