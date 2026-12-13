"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets."""

# --- Instanz (Seitenleiste) ---------------------------------------------------------------------------------------------------------------
N_MIN, N_MAX, DEFAULT_N = 8, 24, 16        # Löser-Aufrufe je Lauf wachsen mit der Front; n = 24, R = 100: gemessen 3 bis 6 s für alle vier Formen (Wanduhr, Entwicklungsrechner; in der Cloud nicht gemessen)
R_WERTE = (10, 100)                         # Wertebereich der Ziele (ganze Zahlen 1 bis R); R = 1000 gibt es nur in der eingefrorenen Rastertabelle
DEFAULT_R = 100
FAMILIEN = ("neg", "unc", "pos")
DEFAULT_FAM = "neg"
SEED_MAX, DEFAULT_SEED = 999999, 3
# --- Experimente (Hauptfläche) -------------------------------------------------------------------------------------------------------------
DELTA_WERTE = ("1e-2", "1e-3", "1e-4", "1e-6")
DEFAULT_DELTA = "1e-3"
NORM_WERTE = ("summe", "spanne")
DEFAULT_NORM = "summe"
OPT_WERTE = ("standard", "tol1e-9", "tol1e-4", "gap0", "gap10")
DEFAULT_OPT = "standard"
OPT_OPTIONEN = {
    "standard": {},
    "tol1e-9": {"mip_feasibility_tolerance": 1e-9},
    "tol1e-4": {"mip_feasibility_tolerance": 1e-4},
    "gap0": {"mip_abs_gap": 0.0},
    "gap10": {"mip_abs_gap": 10.0},
}
OPT_NAMEN = {
    "standard": "Standard (mip_feasibility_tolerance 1e-6)",
    "tol1e-9": "mip_feasibility_tolerance = 1e-9",
    "tol1e-4": "mip_feasibility_tolerance = 1e-4",
    "gap0": "mip_abs_gap = 0",
    "gap10": "mip_abs_gap = 10 (Wirkungsprobe)",
}
ZI_MIN, ZI_MAX, DEFAULT_ZI = 0, 5, 0        # Instanz der Messreihe (Zelle negativ korreliert, R = 100, n = 30)
S_MIN, S_MAX, DEFAULT_S = 1, 20, 1          # Schrittweite des ε-Rasters
M_WERTE = ("summe", "1e6", "1e9", "1e10", "1e11", "1e12", "1e13")
DEFAULT_M = "summe"
MESS_ZELLE = ("neg", 100, 30)               # Zelle der Messreihen zur Zusatzterm-Falle und zur Skalierung von M
TOLERANZ_STANDARD = 1e-6                    # mip_feasibility_tolerance von HiGHS (Voreinstellung)
LAUF_ZEIT_LIMIT = 120.0                     # Sekunden je Löser-Aufruf (Netz gegen Hänger; kein Messwert)
DATEN = "eps_tabellen.json"                 # eingefrorene Messungen im Ordner daten/ (Erzeuger: tools/eps_make_tables.py)

COLOR_FRONT = "#2F6B65"
COLOR_AUSSERHALB = "#d95f02"
COLOR_GRAU = "rgba(150,150,150,0.55)"
COLOR_LINE = "#4c78a8"
FORM_FARBEN = {"einfach": "#d95f02", "lex": "#4c78a8", "M": "#2F6B65", "zusatz": "#7b3294"}

PRESETS = {
    "Standardfall (negativ korreliert, n = 16)": {"fam": "neg", "n": 16, "R": 100, "seed": 3, "delta": "1e-3", "norm": "summe", "opt": "standard", "zi": 0, "s": 1, "m": "summe"},
    "Ohne Effekt: alle vier Formen gleich": {"fam": "unc", "n": 10, "R": 10, "seed": 14, "delta": "1e-3", "norm": "summe", "opt": "standard", "zi": 0, "s": 1, "m": "summe"},
    "Gegenprobe: positiv korreliert (kurze Front)": {"fam": "pos", "n": 16, "R": 100, "seed": 2, "delta": "1e-3", "norm": "summe", "opt": "standard", "zi": 0, "s": 1, "m": "summe"},
    "Zusatzterm-Falle (δ/r unter der Toleranz)": {"fam": "neg", "n": 16, "R": 100, "seed": 3, "delta": "1e-4", "norm": "summe", "opt": "standard", "zi": 0, "s": 1, "m": "summe"},
    "Gegenfall: Toleranz 1e-9 statt 1e-6": {"fam": "neg", "n": 16, "R": 100, "seed": 3, "delta": "1e-4", "norm": "summe", "opt": "tol1e-9", "zi": 0, "s": 1, "m": "summe"},
    "Sehr großes M (10^13)": {"fam": "neg", "n": 16, "R": 100, "seed": 3, "delta": "1e-3", "norm": "summe", "opt": "standard", "zi": 3, "s": 1, "m": "1e13"},
    "Raster mit Schrittweite 5": {"fam": "neg", "n": 16, "R": 100, "seed": 3, "delta": "1e-3", "norm": "summe", "opt": "standard", "zi": 0, "s": 5, "m": "summe"},
}
PRESET_HELP = {
    "Standardfall (negativ korreliert, n = 16)": "Eine Instanz mit 21 Frontpunkten: alle vier ε-Formen und ihre Löser-Aufrufe.",
    "Ohne Effekt: alle vier Formen gleich": "Kleine Instanz mit 7 Frontpunkten: kein Punkt außerhalb der Front, die Formen unterscheiden sich nur in der Aufrufzahl.",
    "Gegenprobe: positiv korreliert (kurze Front)": "Kaum Zielkonflikt: die Front hat nur 3 Punkte, die Aufrufe je Punkt sind höher.",
    "Zusatzterm-Falle (δ/r unter der Toleranz)": "Experiment 3: Instanz 0 der Messreihe, δ = 1e-4 – der Zusatzterm liefert Punkte außerhalb der Front.",
    "Gegenfall: Toleranz 1e-9 statt 1e-6": "Experiment 3: dieselbe Instanz mit kleinerer Toleranz – der Effekt verschwindet.",
    "Sehr großes M (10^13)": "Experiment 5: Instanz 3 der Messreihe mit M = 10^13 – die Form M liefert Punkte außerhalb der Front.",
    "Raster mit Schrittweite 5": "Experiment 4: ein festes Raster mit Schrittweite 5 verfehlt Frontpunkte.",
}
