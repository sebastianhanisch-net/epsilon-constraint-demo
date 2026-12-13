"""Löser-Hülle (scipy.milp mit HiGHS) und Prüfer: Aufrufzahlen an der Mini-Instanz, Statusprüfung, Wirkung durchgereichter Optionen, absichtlich eingebaute Fehler."""

import pytest
from helpers import HAND_FRONT, alle_zulaessigen

import eps_kern as K
import eps_scenario as S
import eps_solver as V

pytest.importorskip("scipy")
WIRKUNGSPROBE_INSTANZ = ("neg", 100, 16, 3)  # (Familie, R, n, Zufalls-Seed); Messung vorab: mip_abs_gap = 10 stört den Zusatzterm sichtbar (die Form M mit großem M bleibt unberührt)


def test_milp_reproduziert_aufrufzahlen_und_front(mini):
    P = len(HAND_FRONT)
    sv = V.MilpSolver(mini)
    lex = K.eps_front(sv, mini, "lex")
    assert sorted(lex.punkte) == HAND_FRONT and lex.aufrufe == 2 * P + 1
    sv = V.MilpSolver(mini)
    m = K.eps_front(sv, mini, "M")
    assert sorted(m.punkte) == HAND_FRONT and m.aufrufe == P + 1 and sv.calls == P + 1
    sv = V.MilpSolver(mini)
    ein = K.eps_front(sv, mini, "einfach")
    assert set(HAND_FRONT) <= set(ein.punkte) and ein.aufrufe == len(ein.punkte) + 1       # Gleichstandswahl des Lösers: a = 0 oder 1
    sv = V.MilpSolver(mini)
    zus = K.eps_front(sv, mini, "zusatz")
    assert sorted(zus.punkte) == HAND_FRONT and zus.aufrufe == P + 1                          # e = 1e-3/41 liegt hier weit über der Toleranz


def test_jeder_aufruf_besteht_den_pruefer(mini):
    for form in K.FORMEN:
        sv = V.MilpSolver(mini)
        K.eps_front(sv, mini, form)
        assert V.pruefe_log(mini, HAND_FRONT, sv.log) == [], form


def test_durchgereichte_optionen_werden_gespeichert_und_mip_rel_gap_ist_null(mini):
    sv = V.MilpSolver(mini, {"random_seed": 3, "mip_abs_gap": 0.0})
    assert sv.optionen["mip_rel_gap"] == 0.0 and sv.optionen["random_seed"] == 3 and sv.optionen["mip_abs_gap"] == 0.0
    q = sv.solve(1, 0, eps=0)
    assert q[0] == HAND_FRONT[-1][0]                                                          # derselbe optimale Wert in Ziel 1 (die Wahl bei Gleichstand darf sich ändern)


def test_status_ausser_0_und_2_bricht_ab(mini, monkeypatch):
    import scipy.optimize as so

    class Schein:
        status, x, message = 4, None, "numerische Schwierigkeiten (Schein)"

    monkeypatch.setattr(so, "milp", lambda *a, **k: Schein())
    sv = V.MilpSolver(mini)
    with pytest.raises(V.LoeserStatusFehler, match="Status 4"):
        sv.solve(1, 0, eps=0)
    assert sv.log[-1].status == 4
    abbruch = K.eps_front(sv, mini, "M")
    assert abbruch.abbruch and "Status 4" in abbruch.abbruch and abbruch.punkte == ()


def test_wirkungsprobe_mip_abs_gap_wird_vom_loeser_gesehen():
    """scipy reicht unbekannte Optionen nur mit Warnung durch; eine spätere Fassung könnte sie ignorieren. mip_abs_gap = 10 muss deshalb die Ergebnisse stören:
    auf dieser Instanz (negativ korreliert, R = 100, n = 20) findet der Prüfer Aufrufe, deren Zielwert unter dem Optimum liegt, oder die Front ist unvollständig."""
    inst = S.make_instance(*WIRKUNGSPROBE_INSTANZ)
    F = K.front_dp(inst)
    ruhig = V.MilpSolver(inst)
    K.eps_front(ruhig, inst, "zusatz", delta=1e-3)
    assert V.pruefe_log(inst, F, ruhig.log) == []                                 # ohne die Option: kein Aufruf auffällig
    gestoert = V.MilpSolver(inst, {"mip_abs_gap": 10.0})
    lauf = K.eps_front(gestoert, inst, "zusatz", delta=1e-3)
    assert len(V.pruefe_log(inst, F, gestoert.log)) > 0                          # mit der Option: Aufrufe mit Zielwert unter dem Optimum
    assert set(F) - set(lauf.punkte)                                              # und Frontpunkte fehlen (nur in dieser Probe, sonst nie gemessen)
    m_gestoert = V.MilpSolver(inst, {"mip_abs_gap": 10.0})
    K.eps_front(m_gestoert, inst, "M")
    assert V.pruefe_log(inst, F, m_gestoert.log) == []                           # Einzelbefund: die Form M mit M = Σp2 + 1 bleibt auf dieser Instanz unberührt


# --- Prüfer mit absichtlich eingebauten Fehlern --------------------------------------------------------------------------------------------

def _aufruf(mini, **kw):
    """Echter Aufruf (Form M bei ε = 0: Punkt (19, 22)) als Vorlage; kw überschreibt Felder."""
    sv = V.MilpSolver(mini)
    sv.solve(42, 1, eps=0)
    auf = sv.log[0]
    return V.Aufruf(**{**auf.__dict__, **kw})


def test_pruefer_echte_loesung_besteht(mini):
    assert V.pruefe_aufruf(mini, HAND_FRONT, _aufruf(mini)) == []


def test_pruefer_findet_status_4(mini):
    assert V.pruefe_aufruf(mini, HAND_FRONT, _aufruf(mini, status=4)) == ["Status 4"]


def test_pruefer_findet_kapazitaetsverletzung(mini):
    auf = _aufruf(mini, x=(1,) * 8, vec=(sum((9, 5, 3, 1, 1, 2, 2, 2)), sum((5, 6, 2, 8, 1, 9, 3, 7))))
    assert "Kapazität verletzt" in V.pruefe_aufruf(mini, HAND_FRONT, auf)


def test_pruefer_findet_optimal_mit_zu_schlechtem_wert(mini):
    auf = _aufruf(mini, x=(0,) * 8, vec=(0, 0))
    assert "als optimal gemeldet, der exakte Zielwert liegt unter dem Optimum" in V.pruefe_aufruf(mini, HAND_FRONT, auf)


def test_pruefer_findet_falschen_vektor_und_verletztes_eps(mini):
    auf = _aufruf(mini)
    assert "gemeldeter Zielvektor stimmt nicht mit x überein" in V.pruefe_aufruf(mini, HAND_FRONT, V.Aufruf(**{**auf.__dict__, "vec": (auf.vec[0] + 1, auf.vec[1])}))
    assert "ε verletzt" in V.pruefe_aufruf(mini, HAND_FRONT, V.Aufruf(**{**auf.__dict__, "eps": auf.vec[1] + 1}))
    assert "x nicht binär" in V.pruefe_aufruf(mini, HAND_FRONT, V.Aufruf(**{**auf.__dict__, "x": (2,) + auf.x[1:]}))


def test_pruefer_findet_falsches_unzulaessig_und_lb1(mini):
    zu_unrecht = V.Aufruf(1, 0, 0, None, 2, None, None)                                         # ε = 0 ist zulässig, der Löser sagt „unzulässig“
    assert V.pruefe_aufruf(mini, HAND_FRONT, zu_unrecht) == ["als unzulässig gemeldet, obwohl ein Frontpunkt zulässig ist"]
    wirklich = V.Aufruf(1, 0, 31, None, 2, None, None)                                          # kein Frontpunkt hat Ziel 2 ≥ 31
    assert V.pruefe_aufruf(mini, HAND_FRONT, wirklich) == []
    lb = _aufruf(mini, lb1=100)
    assert any("zweiten Stufe" in b for b in V.pruefe_aufruf(mini, HAND_FRONT, lb))


def test_bester_wert_liegt_auf_einem_frontpunkt_nach_aufzaehlung(mini):
    """Das Maximum über alle zulässigen Vektoren stimmt mit dem Maximum über die Frontpunkte überein (Aufzählung als Orakel)."""
    vecs = sorted({v for v, _ in alle_zulaessigen(mini)})
    for a, b in ((1, 0), (0, 1), (42, 1), (1, 1e-3 / 41)):
        for eps in (0, 10, 22, 27, 30, 31):
            for lb1 in (None, 14):
                aus_aufzaehlung = [V.zielwert(a, b, v) for v in vecs if v[1] >= eps and (lb1 is None or v[0] >= lb1)]
                soll = max(aus_aufzaehlung) if aus_aufzaehlung else None
                assert V.bester_wert(HAND_FRONT, a, b, eps, lb1) == soll, (a, b, eps, lb1)
