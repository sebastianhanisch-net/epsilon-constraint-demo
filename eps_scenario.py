"""Szenario: biobjektiver 0/1-Rucksack (Sendungen auf einem Lkw), beide Ziele maximiert. Alle Daten sind erfunden.

Gegenstände sind Sendungen, das Gewicht ist das Ladevolumen (ganze Zahlen 1 bis 20), Ziel 1 ist der Erlös, Ziel 2 der Pünktlichkeitsgewinn
(ganze Zahlen 1 bis R). Die Kapazität ist die Hälfte der Gesamtvolumina (abgerundet). Drei Familien der Zielwerte:

* `unc`: Erlös und Pünktlichkeitsgewinn unabhängig voneinander (unkorreliert),
* `neg`: gegenläufig (negativ korreliert): p2 = R + 1 - p1 plus Rauschen von höchstens ⌈R/10⌉, auf 1 bis R begrenzt,
* `pos`: gleichläufig (positiv korreliert): p2 = p1 plus dasselbe Rauschen. Nur als Gegenprobe: die Front ist dort sehr kurz.

Der Zufalls-Seed der Instanz (0 bis SEED_MAX) und die Wahl von Familie, R und n legen die Instanz fest; die Zufallsfolge ist SplitMix64 (`eps_rng.py`)."""

from dataclasses import dataclass

from eps_rng import SplitMix64

FAMILIEN = ("unc", "neg", "pos")
NAMEN = {
    "unc": "unkorreliert",
    "neg": "negativ korreliert (gegenläufig)",
    "pos": "positiv korreliert (gleichläufig, Gegenprobe)",
}
GEWICHT_MAX = 20
SEED_GRENZE = 1 << 24  # der Zufalls-Seed der Instanz muss in die untersten 24 Bit des Anfangszustands passen


@dataclass(frozen=True)
class Instanz:
    fam: str
    R: int
    seed: int
    w: tuple[int, ...]
    p1: tuple[int, ...]
    p2: tuple[int, ...]
    C: int

    @property
    def n(self) -> int:
        return len(self.w)


def anfangszustand(fam: str, R: int, n: int, seed: int) -> int:
    """Anfangszustand der Zufallsfolge aus (Familie, R, n, Zufalls-Seed); die vier Felder überlappen sich nicht (R < 2^16, n < 2^8, Seed < 2^24)."""
    assert 0 <= seed < SEED_GRENZE and 0 < R < (1 << 16) and 0 < n < (1 << 8)
    return (0x2EC << 52) ^ (FAMILIEN.index(fam) << 48) ^ (R << 32) ^ (n << 24) ^ seed


def rauschen(R: int) -> int:
    """Halbbreite des Rauschens der gekoppelten Familien: ⌈R/10⌉ (für R = 10 und R = 100 gleich ⌊R/10⌋)."""
    return max(1, (R + 9) // 10)


def make_instance(fam: str, R: int, n: int, seed: int) -> Instanz:
    """Deterministisch aus (Familie, R, n, Zufalls-Seed): Gewichte, dann Ziel 1, dann Ziel 2 beziehungsweise das Rauschen."""
    rng = SplitMix64(anfangszustand(fam, R, n, seed))
    d = rauschen(R)
    w = [1 + rng.below(GEWICHT_MAX) for _ in range(n)]
    p1 = [1 + rng.below(R) for _ in range(n)]
    if fam == "unc":
        p2 = [1 + rng.below(R) for _ in range(n)]
    else:
        noise = [rng.below(2 * d + 1) - d for _ in range(n)]
        base = [R + 1 - a for a in p1] if fam == "neg" else list(p1)
        p2 = [min(R, max(1, b + e)) for b, e in zip(base, noise)]
    return Instanz(fam, R, seed, tuple(w), tuple(p1), tuple(p2), sum(w) // 2)
