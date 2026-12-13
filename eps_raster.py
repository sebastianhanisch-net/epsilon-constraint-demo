"""Festes ε-Raster gegen die adaptive Fortsetzung (Form M, ein Löser-Aufruf je ε).

Das Raster fragt ε_k = q0 + k·s für k = 0, 1, ... bis zum größten Ziel-2-Wert der Front; q0 ist der kleinste Ziel-2-Wert der Front. Ein Aufruf mit ε liefert den
Frontpunkt mit dem kleinsten Ziel 2 ≥ ε. Ein Frontpunkt wird also genau dann gefunden, wenn ein ε in (Ziel 2 des Vorgängers, Ziel 2 des Punktes] liegt.
Aufrufe = ⌊Spanne/s⌋ + 1, wobei Spanne = größtes minus kleinstes Ziel 2 der Front. Die zwei Randaufrufe, die die Spanne erst liefern (lexikographisch: Maximum
von Ziel 1 und Maximum von Ziel 2), sind nicht mitgezählt. Garantiert vollständig ist nur die Schrittweite 1 (ganzzahlige, paarweise verschiedene Ziel-2-Werte)."""

from eps_kern import zielkoeffizienten


def front_p2(F) -> list[int]:
    """Ziel-2-Werte der Front, aufsteigend."""
    return sorted(f[1] for f in F)


def spanne(F) -> int:
    b = front_p2(F)
    return b[-1] - b[0]


def raster_aufrufe(F, s: int) -> int:
    """Zahl der Raster-Aufrufe: ⌊Spanne/s⌋ + 1."""
    if s < 1:
        raise ValueError("Schrittweite mindestens 1")
    return spanne(F) // s + 1


def raster_werte(F, s: int) -> list[int]:
    b = front_p2(F)
    return list(range(b[0], b[-1] + 1, s))


def raster_gefunden(F, s: int) -> set[tuple[int, int]]:
    """Orakel auf der Front: Frontpunkte, die ein Aufruf mit einem ε des Rasters liefert (kleinstes Ziel 2 ≥ ε)."""
    b = front_p2(F)
    return {min((f for f in F if f[1] >= e), key=lambda f: f[1]) for e in range(b[0], b[-1] + 1, s)}


def raster_lauf(solver, inst, s: int, F):
    """Raster mit dem echten Löser (Form M, ein Aufruf je ε): Menge der gefundenen Punkte. ε-Werte aus der Front (Spanne), Zähler am Löser."""
    a, b =zielkoeffizienten("M", inst)
    gefunden = set()
    for e in raster_werte(F, s):
        q = solver.solve(a, b, eps=e)
        if q is not None:
            gefunden.add(q)
    return gefunden


def anteil_gefunden(F, s: int) -> float:
    return len(raster_gefunden(F, s)) / len(F)


def aufrufe_je_punkt(F, s: int) -> float:
    """Raster-Aufrufe geteilt durch Frontpunkte (Verfahren: Raster, Form M, ohne die zwei Randaufrufe)."""
    return raster_aufrufe(F, s) / len(F)


def dichte(F) -> float:
    """Frontpunkte geteilt durch (Spanne + 1): wie dicht die Front die ganzzahligen Ziel-2-Werte belegt."""
    return len(F) / (spanne(F) + 1)
