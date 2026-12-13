"""Kern an der Mini-Instanz (Handbeispiel): Front, vier Formen, Aufrufzählung, M, Klassen, absichtlich eingebaute Fehler.

Der Brute-Force-Löser (tests/helpers.py) arbeitet nach der Definition über alle 2^n Teilmengen; die Front wird dreifach geprüft (Aufzählung nach Definition, DP, Hand)."""

from fractions import Fraction
from math import floor

import pytest
from helpers import HAND_FRONT, HAND_P2, BruteSolver, alle_paare_m_stern, alle_zulaessigen, nd_nach_definition

import eps_kern as K


def test_hand_front_dreifach(mini):
    vecs = [v for v, _ in alle_zulaessigen(mini)]
    assert len(vecs) == 132                              # zulässige Teilmengen, von Hand gezählt
    assert nd_nach_definition(vecs) == HAND_FRONT        # Definition
    assert K.front_enum(mini) == HAND_FRONT              # Aufzählung des Kerns
    assert K.front_dp(mini) == HAND_FRONT                # zweites Verfahren
    assert all(a[0] < b[0] and a[1] > b[1] for a, b in zip(HAND_FRONT, HAND_FRONT[1:]))


def test_nd_filter_zaehlt_gleiche_vektoren_einmal_und_dominiert_nur_streng_oder_gleich_bei_einem():
    assert K.nd_filter([(3, 3), (3, 3), (2, 3), (3, 2), (1, 4), (4, 1)]) == [(1, 4), (3, 3), (4, 1)]
    assert K.nd_filter([]) == []
    assert K.nd_filter([(5, 5)]) == [(5, 5)]


def test_lexikographisch_2P_plus_1_aufrufe(mini):
    P = len(HAND_FRONT)
    sv = BruteSolver(mini)
    lauf = K.eps_front(sv, mini, "lex")
    assert sorted(lauf.punkte) == HAND_FRONT and lauf.aufrufe == 2 * P + 1 == 9 and lauf.skalarisierungen == P + 1


def test_form_M_P_plus_1_aufrufe_mit_M_summe_plus_1(mini):
    P = len(HAND_FRONT)
    assert K.m_sicher(mini) == sum(HAND_P2) + 1 == 42   # Σp2 = 41
    lauf = K.eps_front(BruteSolver(mini), mini, "M")
    assert sorted(lauf.punkte) == HAND_FRONT and lauf.aufrufe == P + 1 == 5


def test_einfache_form_hangt_an_der_gleichstandswahl(mini):
    gut = K.eps_front(BruteSolver(mini, "gut"), mini, "einfach")
    schlecht = K.eps_front(BruteSolver(mini, "schlecht"), mini, "einfach")
    assert sorted(gut.punkte) == HAND_FRONT and gut.aufrufe == 5                      # günstige Regel: P + 1
    assert set(HAND_FRONT) <= set(schlecht.punkte) and set(schlecht.punkte) - set(HAND_FRONT) == {(19, 20)}
    assert schlecht.aufrufe == 6 == len(schlecht.punkte) + 1                           # P + a + 1 mit a = 1
    kl = K.klassifiziere(schlecht.punkte, HAND_FRONT)
    assert (kl.auf_front, kl.schwach, kl.strikt, kl.ausserhalb) == (4, 1, 0, 1)
    # (19, 20) hat den Erlös von (19, 22) und weniger Pünktlichkeit: schwach effizient, nicht strikt dominiert


def test_einfache_form_liefert_bei_keinem_eps_einen_strikt_dominierten_punkt(mini):
    vecs = sorted({v for v, _ in alle_zulaessigen(mini)})
    weak_moeglich = False
    for eps in range(0, 32):
        cand = [v for v in vecs if v[1] >= eps]
        if not cand:
            continue
        best = max(v[0] for v in cand)
        for q in (v for v in cand if v[0] == best):                                    # alle möglichen Gleichstandswahlen
            if q in HAND_FRONT:
                continue
            assert not any(f[0] > q[0] and f[1] > q[1] for f in HAND_FRONT), (eps, q)  # nie strikt dominiert
            weak_moeglich = True
    assert weak_moeglich


def test_lex_und_M_liefern_bei_jedem_eps_genau_einen_vektor(mini):
    vecs = sorted({v for v, _ in alle_zulaessigen(mini)})
    M = K.m_sicher(mini)
    for eps in range(0, 32):
        cand = [v for v in vecs if v[1] >= eps]
        if not cand:
            continue
        b1 = max(v[0] for v in cand)
        stufe2 = [v for v in cand if v[0] >= b1]
        assert len([v for v in stufe2 if v[1] == max(w[1] for w in stufe2)]) == 1
        bm = max(M * v[0] + v[1] for v in cand)
        assert len([v for v in cand if M * v[0] + v[1] == bm]) == 1


def test_M_stern_und_kleinstes_ausreichendes_M(mini):
    mstar = alle_paare_m_stern(mini)
    assert mstar == 22                                                                 # von Hand: größtes (u2-v2)/(v1-u1)
    P = len(HAND_FRONT)
    assert sorted(K.eps_front(BruteSolver(mini), mini, "M", M=floor(mstar) + 1).punkte) == HAND_FRONT   # M = 23 genügt
    ab = K.eps_front(BruteSolver(mini), mini, "M", M=1)
    assert sorted(ab.punkte) != HAND_FRONT or ab.aufrufe != P + 1                      # M = 1 verfehlt die Front
    assert all(Fraction(u[1] - v[1], v[0] - u[0]) < K.m_sicher(mini) for u, _ in alle_zulaessigen(mini) for v, _ in alle_zulaessigen(mini) if u[0] < v[0])


def test_zielkoeffizienten_der_vier_formen(mini):
    assert K.zielkoeffizienten("einfach", mini) == (1, 0)
    assert K.zielkoeffizienten("lex", mini) == (1, 0) and K.zielkoeffizienten("lex", mini, stufe=2) == (0, 1)
    assert K.zielkoeffizienten("M", mini) == (42, 1) and K.zielkoeffizienten("M", mini, M=7) == (7, 1)
    a, b = K.zielkoeffizienten("zusatz", mini, delta=1e-3)
    assert a == 1 and b == pytest.approx(1e-3 / 41)
    assert K.zielkoeffizienten("zusatz", mini, delta=1e-3, r=10.0)[1] == pytest.approx(1e-4)
    with pytest.raises(ValueError):
        K.zielkoeffizienten("unbekannt", mini)


def test_zusatzterm_unterscheidet_zwei_vektoren_um_genau_delta_durch_r(mini):
    delta, r = Fraction(1, 1000), sum(HAND_P2)
    gleiche_p1 = sorted(v for v in {v for v, _ in alle_zulaessigen(mini)} if v[0] == HAND_FRONT[1][0])
    werte = [Fraction(v[0]) + delta * v[1] / r for v in gleiche_p1]
    assert all(w2 - w1 == (delta / r) * (v2[1] - v1[1]) for (w1, v1), (w2, v2) in zip(zip(werte, gleiche_p1), zip(werte[1:], gleiche_p1[1:])))


# --- absichtlich eingebaute Fehler: der Frontvergleich muss sie finden ----------------------------------------------------------------------

def test_absichtlich_falsche_verfahren_werden_vom_frontvergleich_gefunden(mini):
    P = len(HAND_FRONT)
    assert K.eps_front(BruteSolver(mini), mini, "M", M=1).punkte != tuple(HAND_FRONT) or K.eps_front(BruteSolver(mini), mini, "M", M=1).aufrufe != P + 1
    assert set(K.eps_front(BruteSolver(mini, "schlecht"), mini, "einfach").punkte) != set(HAND_FRONT)   # schlechte Gleichstandswahl: Punkt außerhalb
    # ε = Ziel 2 statt Ziel 2 + 1 würde denselben Punkt endlos wiederholen: die Schleife bricht nur über max_punkte ab
    q = (14, 29)
    assert K.eps_naechstes(q) == 30 and K.eps_naechstes(q) != q[1]
    lauf = K.eps_front(_SchlechteFortsetzung(mini), mini, "M", max_punkte=7)
    assert lauf.abbruch and "7" in lauf.abbruch and len(set(lauf.punkte)) < len(HAND_FRONT)


class _SchlechteFortsetzung(BruteSolver):
    """Löser, der immer ε = 0 behält (gleicher Fehler wie ε := Ziel 2 statt Ziel 2 + 1: derselbe Punkt wiederholt sich)."""

    def solve(self, a, b, eps=None, lb1=None):
        return super().solve(a, b, eps=0, lb1=lb1)


def test_front_enum_lehnt_zu_grosse_instanzen_ab():
    from eps_scenario import make_instance

    with pytest.raises(ValueError):
        K.front_enum(make_instance("unc", 10, K.ENUM_GRENZE + 1, 0))


def test_gepoolt_und_instanz_median_sind_verschiedene_masse():
    paare = [(2, 1), (11, 10), (101, 100)]           # kleine Fronten zählen im Median gleich viel, gepoolt kaum
    assert K.gepoolt(paare) == pytest.approx(114 / 111)
    assert K.instanz_median(paare) == pytest.approx(1.1)   # Median der Verhältnisse 2, 1,1, 1,01
    assert K.gepoolt(paare) != pytest.approx(K.instanz_median(paare))
