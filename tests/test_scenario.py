"""Instanzerzeuger: deterministisch, Wertebereiche, Familien, Randfälle; SplitMix64-Kopie mit Kopier-Test."""

import hashlib
from pathlib import Path

import pytest

import eps_scenario as S
from eps_rng import SplitMix64

ROOT = Path(__file__).resolve().parent.parent
RNG_HASH = "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"  # SHA-256 von eps_rng.py (Zeilenenden LF), Kopie von tools/templates/rng_splitmix64_exact.py


def test_splitmix64_bekannte_folge():
    """Referenzwerte der veröffentlichten SplitMix64-Folge (Zufalls-Seed 0): erste drei Ausgaben."""
    r = SplitMix64(0)
    assert [r.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_rng_kopie_ist_unveraendert():
    """Eigenständigkeit: `eps_rng.py` ist die Kopie der Vorlage `tools/templates/rng_splitmix64_exact.py` des Website-Repos (Import-Präfix entfällt: die Datei importiert nichts Eigenes).
    Geprüft über einen gespeicherten Hash des Quelltexts; ist die Vorlage zugänglich, zusätzlich Byte für Byte gegen sie."""
    quelle = (ROOT / "eps_rng.py").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(quelle).hexdigest() == RNG_HASH
    vorlage = ROOT.parent / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
    if vorlage.is_file():
        assert vorlage.read_bytes().replace(b"\r\n", b"\n") == quelle


@pytest.mark.parametrize("fam", S.FAMILIEN)
def test_instanz_ist_deterministisch_und_im_wertebereich(fam):
    a = S.make_instance(fam, 100, 12, 7)
    b = S.make_instance(fam, 100, 12, 7)
    assert a == b and a is not b
    assert a.n == 12 and len(a.w) == len(a.p1) == len(a.p2) == 12
    assert all(1 <= w <= S.GEWICHT_MAX for w in a.w)
    assert all(1 <= p <= 100 for p in a.p1 + a.p2)
    assert a.C == sum(a.w) // 2
    assert S.make_instance(fam, 100, 12, 8) != a


def test_familien_haben_die_beschriebene_kopplung():
    n = 200
    rauschen = S.rauschen(100)
    assert S.rauschen(10) == 1 and S.rauschen(100) == 10 and S.rauschen(1000) == 100 and S.rauschen(3) == 1
    neg = S.make_instance("neg", 100, n, 1)
    pos = S.make_instance("pos", 100, n, 1)
    unc = S.make_instance("unc", 100, n, 1)
    assert all(abs(b - (101 - a)) <= rauschen for a, b in zip(neg.p1, neg.p2) if 1 + rauschen < b < 100 - rauschen)
    assert all(abs(b - a) <= rauschen for a, b in zip(pos.p1, pos.p2) if 1 + rauschen < b < 100 - rauschen)
    assert _korr(neg.p1, neg.p2) < -0.9 and _korr(pos.p1, pos.p2) > 0.9 and abs(_korr(unc.p1, unc.p2)) < 0.2


def _korr(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5


def test_anfangszustand_felder_ueberlappen_nicht():
    zustaende = {S.anfangszustand(f, R, n, s) for f in S.FAMILIEN for R in (10, 100, 1000) for n in (8, 24, 30) for s in (0, 1, 999999)}
    assert len(zustaende) == 3 * 3 * 3 * 3                       # alle verschieden
    with pytest.raises(AssertionError):
        S.anfangszustand("neg", 100, 16, S.SEED_GRENZE)          # Seed passt nicht in 24 Bit


def test_instanz_regression_erste_werte():
    """Regression: die Zufallsfolge des Erzeugers darf sich nicht still ändern (alle eingefrorenen Tabellen hängen daran)."""
    i = S.make_instance("neg", 100, 8, 0)
    assert (i.w, i.p1, i.p2, i.C) == ((19, 7, 20, 16, 7, 18, 1, 20), (33, 32, 39, 69, 95, 96, 38, 35), (68, 59, 59, 30, 3, 2, 54, 72), 54)
    assert i.C == sum(i.w) // 2 == 54                                                          # von Hand: 108 // 2
    assert all(abs(b - (101 - a)) <= 10 for a, b in zip(i.p1, i.p2))                            # gegenläufig mit Rauschen höchstens 10
