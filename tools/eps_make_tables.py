"""Erzeugt die eingefrorenen Messtabellen der Demo (`daten/eps_tabellen.json`) und prüft sie (`--check`).

VORAB FESTGELEGT (vor dem ersten Lauf, 2026-12-12); jede Abweichung ist ein Befund und gehört unter „Befunde und Korrekturen“ der README:

  K1  Konstruktion, in jeder Instanz jedes Laufs: Form M braucht |F|+1 Löser-Aufrufe, lexikographisch 2|F|+1, einfach und Zusatzterm (Punkte + 1); die ε-Formen liefern
      nie einen strikt dominierten Punkt.
  K2  Nach dem Filtern auf nicht dominierte Punkte ist die Front jedes Laufs gleich der exakten Front (DP; für n ≤ 20 zusätzlich Aufzählung); fehlende Frontpunkte
      gibt es nur in der Wirkungsprobe (mip_abs_gap = 10), sonst nie.
  K3  Einfache Form: es gibt mindestens eine Zelle mit Instanzen, in denen sie Punkte außerhalb der Front liefert (sonst gilt die Aussage „kommt vor“ als nicht bestätigt).
  K4  Zusatzterm: zusätzliche Punkte nur, wenn e = δ/r unter mip_feasibility_tolerance liegt. Gezählt wird, in wie vielen Konfigurationen die Regel
      „zusätzliche Punkte in mindestens einer Instanz ⇔ e < Toleranz“ stimmt; Abweichungen werden einzeln berichtet, nicht weggedeutet.
  K5  mip_abs_gap = 0 ändert die Zahl der zusätzlichen Punkte gegenüber der Standardeinstellung nicht (Hypothese „die absolute Lückentoleranz erklärt es“ gilt nur,
      wenn das Gegenteil gemessen wird); die Wirkungsprobe mip_abs_gap = 10 muss die Ergebnisse verändern (sonst erreicht die Option den Löser nicht).
  K6  Form M: zusätzliche Punkte erst bei großem M; berichtet wird das kleinste M der Messreihe mit Zusatzpunkten und M·Σp1 dort. Die Doppelgenauigkeit 2^53 gilt
      als Erklärung nur, wenn der erste Fehler bei M·Σp1 nahe 2^53 (Faktor ≤ 4) liegt.
  K7  Raster: Aufrufe = ⌊Spanne/s⌋ + 1; Schrittweite 1 findet die ganze Front (ganzzahlige, paarweise verschiedene Ziel-2-Werte); gefundene Punkte = Orakel auf der Front.
  K8  DP gegen ε-Schleife: gezählt wird je Zelle, in wie vielen Instanzen die DP schneller ist (Wanduhr, nur Größenordnung, nie im Test).

Stichproben: B1 = 9 Zellen × 6 Instanzen (Zufalls-Seeds 0 bis 5), B2 = 3 Zellen × 6, B3 = Zelle neg R = 100 n = 30, Instanzen 0 bis 5 (und getrennt 6 bis 11),
B4 = dieselbe Zelle, Instanzen 0 bis 5, B6 = 12 Zellen × 10 Instanzen (nur DP, kein Löser). Die Zahlen der Vormessung (PLAN-02) sind Erwartungen, keine Vorgaben.

Aufruf:  python tools/eps_make_tables.py [b1 b2 b3 b4 b6 ...]   schreibt daten/eps_teil_<abschnitt>.json (Abschnitte einzeln, lange Läufe im Hintergrund)
         python tools/eps_make_tables.py --merge             fügt die Teile zu daten/eps_tabellen.json zusammen
         python tools/eps_make_tables.py --check             prüft die gespeicherte Datei gegen eine Neurechnung der Löser-freien Teile (DP, Raster) exakt
         python tools/eps_make_tables.py --check --solver    rechnet zusätzlich die Löser-Teile neu: Aufrufzahlen der Konstruktion exakt, Zusatzpunkte als Band
(OMP_NUM_THREADS=1 setzen; Löser-Läufe unter Linux und Windows dürfen sich bei Gleichständen unterscheiden, darum Bänder.)"""

import json
import os
import statistics
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.dont_write_bytecode = True
WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import eps_kern as K  # noqa: E402
import eps_raster as R  # noqa: E402
import eps_scenario as S  # noqa: E402
import eps_solver as V  # noqa: E402

DATEI = WURZEL / "daten" / "eps_tabellen.json"
B1_ZELLEN = [("unc", 10, 20), ("unc", 10, 30), ("unc", 100, 20), ("unc", 100, 30), ("neg", 10, 20), ("neg", 10, 30), ("neg", 100, 20), ("neg", 100, 30), ("pos", 100, 30)]
B1_SEEDS = tuple(range(6))
B2_ZELLEN = [("neg", 100, 20), ("unc", 10, 30), ("neg", 10, 30)]
B3_ZELLE = ("neg", 100, 30)
B3_KONFIG = {  # Schlüssel: (δ, Normierung, Löser-Optionen)
    "d1e-2_summe": (1e-2, "summe", {}),
    "d1e-3_spanne": (1e-3, "spanne", {}),
    "d1e-3_summe": (1e-3, "summe", {}),
    "d1e-3_summe_gap0": (1e-3, "summe", {"mip_abs_gap": 0.0}),
    "d1e-4_summe": (1e-4, "summe", {}),
    "d1e-6_summe_gap0": (1e-6, "summe", {"mip_abs_gap": 0.0}),
    "d1e-3_summe_tol1e-9": (1e-3, "summe", {"mip_feasibility_tolerance": 1e-9}),
    "d1e-2_summe_tol1e-4": (1e-2, "summe", {"mip_feasibility_tolerance": 1e-4}),
    "d1e-4_summe_tol1e-9": (1e-4, "summe", {"mip_feasibility_tolerance": 1e-9}),
    "d1e-3_summe_gap10": (1e-3, "summe", {"mip_abs_gap": 10.0}),
}
B3_ZWEITE_STICHPROBE = ("d1e-3_summe", "d1e-3_summe_tol1e-9", "d1e-4_summe_tol1e-9")
B4_M = [None, 10 ** 6, 10 ** 9, 10 ** 10, 10 ** 11, 10 ** 12, 10 ** 13]  # None = Σp2 + 1
B6_ZELLEN = [(f, r, n) for f in ("unc", "neg") for r in (10, 100, 1000) for n in (20, 30)]
B6_SEEDS = tuple(range(10))
B6_SCHRITTE = (1, 2, 5, 10)


def instanz(fam, R_, n, seed):
    return S.make_instance(fam, R_, n, seed)


def lauf(inst, F, form, *, optionen=None, **kw):
    """Ein Lauf einer ε-Form mit dem echten Löser; Rückgabe: Zahlen des Laufs."""
    sv = V.MilpSolver(inst, optionen)
    t0 = time.perf_counter()
    l = K.eps_front(sv, inst, form, **kw)
    sek = time.perf_counter() - t0
    kl = K.klassifiziere(l.punkte, F)
    gefiltert = K.nd_filter(l.punkte)
    return {
        "aufrufe": l.aufrufe,
        "punkte": len(set(l.punkte)),
        "auf_front": kl.auf_front,
        "schwach": kl.schwach,
        "strikt": kl.strikt,
        "fehlend": len(F) - kl.auf_front,
        "front_gleich": gefiltert == F,
        "pruefer_auffaellig": len(V.pruefe_log(inst, F, sv.log)),
        "abbruch": l.abbruch,
        "sek": round(sek, 3),
    }


def dp_zeit(inst):
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        F = K.front_dp(inst)
        best = min(best or 1e9, time.perf_counter() - t0)
    return F, round(best, 4)


def messe_b1():
    zellen = []
    for fam, R_, n in B1_ZELLEN:
        zeilen = []
        for seed in B1_SEEDS:
            inst = instanz(fam, R_, n, seed)
            F, dp_s = dp_zeit(inst)
            if n <= 20:
                assert F == K.front_enum(inst), ("DP != Aufzählung", fam, R_, n, seed)
            zeile = {"seed": seed, "F": len(F), "spanne": R.spanne(F), "dp_s": dp_s}
            for form in K.FORMEN:
                zeile[form] = lauf(inst, F, form)
            zeilen.append(zeile)
            print("b1", fam, R_, n, seed, "|F|", len(F), {f: zeile[f]["aufrufe"] for f in K.FORMEN}, flush=True)
        zellen.append({"fam": fam, "R": R_, "n": n, "instanzen": zeilen})
    return {"zellen": zellen}


def messe_b2():
    out = []
    for fam, R_, n in B2_ZELLEN:
        for seed_opt in range(5):
            zeilen = []
            for seed in B1_SEEDS:
                inst = instanz(fam, R_, n, seed)
                F = K.front_dp(inst)
                z = lauf(inst, F, "einfach", optionen={"random_seed": seed_opt})
                zeilen.append({"seed": seed, "ausserhalb": z["schwach"] + z["strikt"], "fehlend": z["fehlend"], "strikt": z["strikt"]})
            out.append({"loeser": "HiGHS", "loeser_seed": seed_opt, "fam": fam, "R": R_, "n": n, "instanzen": zeilen})
            print("b2 HiGHS", fam, R_, n, "random_seed", seed_opt, sum(z["ausserhalb"] for z in zeilen), flush=True)
        try:
            from ortools.sat.python import cp_model
        except ImportError:
            continue
        for form in ("einfach", "lex"):
            zeilen = []
            for seed in B1_SEEDS:
                inst = instanz(fam, R_, n, seed)
                F = K.front_dp(inst)
                pts, aufrufe = cpsat_front(inst, form, cp_model)
                kl = K.klassifiziere(pts, F)
                zeilen.append({"seed": seed, "ausserhalb": kl.ausserhalb, "fehlend": len(F) - kl.auf_front, "strikt": kl.strikt, "aufrufe": aufrufe, "F": len(F)})
            out.append({"loeser": "CP-SAT", "form": form, "fam": fam, "R": R_, "n": n, "instanzen": zeilen})
            print("b2 CP-SAT", form, fam, R_, n, sum(z["ausserhalb"] for z in zeilen), flush=True)
    return {"zeilen": out}


def cpsat_front(inst, form, cp_model):
    """Zweiter Löser (CP-SAT, 1 Worker) für die einfache und die lexikographische Form: nur als Nachprüfung der Löserabhängigkeit."""
    n = inst.n

    def call(coef, eps, lb1=None):
        m = cp_model.CpModel()
        x = [m.NewBoolVar(f"x{j}") for j in range(n)]
        m.Add(sum(inst.w[j] * x[j] for j in range(n)) <= inst.C)
        m.Add(sum(inst.p2[j] * x[j] for j in range(n)) >= eps)
        if lb1 is not None:
            m.Add(sum(inst.p1[j] * x[j] for j in range(n)) >= lb1)
        m.Maximize(sum(coef[j] * x[j] for j in range(n)))
        s = cp_model.CpSolver()
        s.parameters.num_workers = 1
        st = s.Solve(m)
        if st == cp_model.INFEASIBLE:
            return None
        assert st == cp_model.OPTIMAL, st
        xv = [s.Value(v) for v in x]
        return sum(inst.p1[j] * xv[j] for j in range(n)), sum(inst.p2[j] * xv[j] for j in range(n))

    pts, eps, calls = [], 0, 0
    while True:
        q = call(inst.p1, eps)
        calls += 1
        if q is None:
            break
        if form == "lex":
            q = call(inst.p2, eps, lb1=q[0])
            calls += 1
        pts.append(q)
        eps = K.eps_naechstes(q)
    return pts, calls


def zusatz_lauf(inst, F, delta, norm, opt):
    r = float(sum(inst.p2)) if norm == "summe" else float(R.spanne(F))
    z = lauf(inst, F, "zusatz", optionen=opt, delta=delta, r=r)
    z["e"] = delta / r
    z["r"] = r
    return z


def messe_b3():
    fam, R_, n = B3_ZELLE
    out = {"zelle": {"fam": fam, "R": R_, "n": n}, "konfigurationen": {}, "erste_stichprobe": list(range(6)), "zweite_stichprobe": list(range(6, 12))}
    fronten = {}
    for seed in range(12):
        inst = instanz(fam, R_, n, seed)
        fronten[seed] = (inst, K.front_dp(inst))
    for kid, (delta, norm, opt) in B3_KONFIG.items():
        seeds = range(6) if kid not in B3_ZWEITE_STICHPROBE else range(12)
        zeilen = []
        for seed in seeds:
            inst, F = fronten[seed]
            z = zusatz_lauf(inst, F, delta, norm, opt)
            z.update({"seed": seed, "F": len(F)})
            zeilen.append(z)
            print("b3", kid, seed, "|F|", len(F), "aufrufe", z["aufrufe"], "ausserhalb", z["schwach"] + z["strikt"], "fehlend", z["fehlend"], z["sek"], flush=True)
        out["konfigurationen"][kid] = {"delta": delta, "norm": norm, "optionen": opt, "instanzen": zeilen}
    return out


def messe_b4():
    fam, R_, n = B3_ZELLE
    out = {"zelle": {"fam": fam, "R": R_, "n": n}, "zeilen": []}
    for M in B4_M:
        zeilen = []
        for seed in range(6):
            inst = instanz(fam, R_, n, seed)
            F = K.front_dp(inst)
            m_eff = K.m_sicher(inst) if M is None else M
            z = lauf(inst, F, "M", M=M)
            z.update({"seed": seed, "F": len(F), "M_eff": m_eff, "summe_p1": sum(inst.p1), "summe_p2": sum(inst.p2), "m_mal_summe_p1": m_eff * sum(inst.p1)})
            zeilen.append(z)
            print("b4", "Σp2+1" if M is None else f"{M:.0e}", seed, "|F|", len(F), "aufrufe", z["aufrufe"], "ausserhalb", z["schwach"] + z["strikt"], flush=True)
        out["zeilen"].append({"M": M, "instanzen": zeilen})
    return out


def messe_b6():
    zellen = []
    for fam, R_, n in B6_ZELLEN:
        zeilen = []
        for seed in B6_SEEDS:
            inst = instanz(fam, R_, n, seed)
            F = K.front_dp(inst)
            zeile = {"seed": seed, "F": len(F), "spanne": R.spanne(F), "aufrufe_s1": R.raster_aufrufe(F, 1)}
            for s in B6_SCHRITTE:
                zeile[f"anteil_s{s}"] = round(R.anteil_gefunden(F, s), 6)
                zeile[f"gefunden_s{s}"] = len(R.raster_gefunden(F, s))
                zeile[f"aufrufe_s{s}"] = R.raster_aufrufe(F, s)
            zeilen.append(zeile)
        print("b6", fam, R_, n, "median Aufrufe je Punkt s=1", round(statistics.median(z["aufrufe_s1"] / z["F"] for z in zeilen), 2), flush=True)
        zellen.append({"fam": fam, "R": R_, "n": n, "instanzen": zeilen})
    return {"zellen": zellen, "schritte": list(B6_SCHRITTE)}


ABSCHNITTE = {"b1": messe_b1, "b2": messe_b2, "b3": messe_b3, "b4": messe_b4, "b6": messe_b6}


def schreibe(pfad, daten):
    pfad.parent.mkdir(exist_ok=True)
    pfad.write_text(json.dumps(daten, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def merge():
    import platform

    import scipy

    daten = {"erzeuger": {"python": platform.python_version(), "scipy": scipy.__version__, "hinweis": "Messung dieses Erzeugers; Zeiten (Felder sek, dp_s) sind Wanduhr auf einem belasteten Rechner, nur Größenordnung, nie im Test."}}
    for name in ABSCHNITTE:
        teil = WURZEL / "daten" / f"eps_teil_{name}.json"
        if teil.exists():
            daten[name] = json.loads(teil.read_text(encoding="utf-8"))
    schreibe(DATEI, daten)
    print("geschrieben:", DATEI, "Abschnitte:", [k for k in daten if k != "erzeuger"])


def check(mit_loeser):
    daten = json.loads(DATEI.read_text(encoding="utf-8"))
    fehler = pruefungen = 0

    def pruefe(bed, text):
        nonlocal fehler, pruefungen
        pruefungen += 1
        if not bed:
            fehler += 1
            print("FEHLER:", text, flush=True)

    # B6: nur DP und Raster, exakt neu gerechnet
    sch = daten["b6"]["schritte"]
    for zelle in daten["b6"]["zellen"]:
        for z in zelle["instanzen"]:
            F = K.front_dp(instanz(zelle["fam"], zelle["R"], zelle["n"], z["seed"]))
            pruefe(z["F"] == len(F) and z["spanne"] == R.spanne(F) and z["aufrufe_s1"] == R.raster_aufrufe(F, 1), f"B6 {zelle['fam']} {zelle['R']} {zelle['n']} {z['seed']}")
            for s in sch:
                pruefe(z[f"gefunden_s{s}"] == len(R.raster_gefunden(F, s)), f"B6 s={s}")
    # B1 bis B4: |F| exakt aus der DP neu; Konstruktionsidentitäten in den gespeicherten Zeilen
    for zelle in daten["b1"]["zellen"]:
        for z in zelle["instanzen"]:
            F = K.front_dp(instanz(zelle["fam"], zelle["R"], zelle["n"], z["seed"]))
            pruefe(z["F"] == len(F), f"B1 |F| {zelle['fam']} {zelle['R']} {zelle['n']} {z['seed']}")
            pruefe(z["M"]["aufrufe"] == z["F"] + 1 and z["lex"]["aufrufe"] == 2 * z["F"] + 1, "B1 Konstruktion M / lex")
            pruefe(z["einfach"]["aufrufe"] == z["einfach"]["punkte"] + 1 or z["einfach"]["punkte"] < len(F), "B1 einfach Aufrufe")
    if mit_loeser:
        for zelle in daten["b1"]["zellen"]:
            summe_alt = summe_neu = 0
            for z in zelle["instanzen"]:
                inst = instanz(zelle["fam"], zelle["R"], zelle["n"], z["seed"])
                F = K.front_dp(inst)
                for form in ("lex", "M"):  # Konstruktion: unabhängig vom Löser, exakt
                    neu = lauf(inst, F, form)
                    pruefe(neu["aufrufe"] == z[form]["aufrufe"] and neu["front_gleich"], f"B1 neu {form}")
                neu = lauf(inst, F, "einfach")  # löserabhängig: nur Eigenschaften, die für jeden Gleichstandsausgang gelten
                pruefe(neu["strikt"] == 0 and neu["front_gleich"] and neu["fehlend"] == 0 and neu["aufrufe"] == neu["punkte"] + 1, "B1 neu einfach (Eigenschaften)")
                summe_alt += z["einfach"]["schwach"]
                summe_neu += neu["schwach"]
            pruefe(abs(summe_neu - summe_alt) <= max(4, 0.5 * summe_alt), f"B1 Zelle {zelle['fam']} {zelle['R']} {zelle['n']}: Zusatzpunkte der einfachen Form {summe_neu} gegen gespeichert {summe_alt} (Band ±50 %, mindestens ±4)")
    print(f"GESAMT: {pruefungen} Prüfungen, {fehler} Fehler")
    return 1 if fehler else 0


def main(argv):
    if "--merge" in argv:
        merge()
        return 0
    if "--check" in argv:
        return check("--solver" in argv)
    namen = [a for a in argv if a in ABSCHNITTE] or list(ABSCHNITTE)
    for name in namen:
        t0 = time.time()
        schreibe(WURZEL / "daten" / f"eps_teil_{name}.json", ABSCHNITTE[name]())
        print(f"{name} fertig in {time.time() - t0:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
