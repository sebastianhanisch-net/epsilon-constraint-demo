"""Kennzahlen, Verdikte (reine Funktionen) und Auswertung der eingefrorenen Messtabellen.

Zähleinheit überall: Löser-Aufruf (jede MIP-Lösung, der abschließende unzulässige Aufruf zählt mit). „Aufrufe je Frontpunkt“ steht nie ohne Maß:
**gepoolt** = Summe der Aufrufe ÷ Summe der Frontpunkte über die Stichprobe, **Instanz-Median** = Median der Verhältnisse Aufrufe ÷ |F| je Instanz.
Raster und adaptive Formen stehen nie in derselben Spalte „je Punkt“."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from statistics import median

import eps_constants as C
import eps_kern as K
import eps_raster as R
import eps_scenario as S
import eps_solver as V

DATEN_PFAD = Path(__file__).resolve().parent / "daten" / C.DATEN
_HOCH = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def zahl(x: float, stellen: int = 2) -> str:
    """Zahl mit Dezimalkomma (überall gleich: Kennzahl, Tabelle, Satz)."""
    return f"{x:.{stellen}f}".replace(".", ",")


def _zusatzpunkte(n: int) -> str:
    return "1 zusätzlicher Punkt" if n == 1 else f"{n} zusätzliche Punkte"


def _aufrufe(n: int) -> str:
    return "1 Aufruf" if n == 1 else f"{n} Aufrufe"


def pot(x: float, stellen: int = 1) -> str:
    """Zehnerpotenz-Schreibweise: 7,1·10⁻⁷ (statt 7.1e-07), für Toleranzen und e = δ/r."""
    if x == 0:
        return "0"
    mant, exp = f"{x:.{stellen}e}".split("e")
    return f"{mant.replace('.', ',')}·10{str(int(exp)).translate(_HOCH)}"


@lru_cache(maxsize=1)
def lade_daten() -> dict:
    return json.loads(DATEN_PFAD.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Settings:
    fam: str = C.DEFAULT_FAM
    n: int = C.DEFAULT_N
    R: int = C.DEFAULT_R
    seed: int = C.DEFAULT_SEED
    delta: str = C.DEFAULT_DELTA
    norm: str = C.DEFAULT_NORM
    opt: str = C.DEFAULT_OPT
    zi: int = C.DEFAULT_ZI
    s: int = C.DEFAULT_S
    m: str = C.DEFAULT_M


def instanz_von(st: Settings) -> S.Instanz:
    return S.make_instance(st.fam, st.R, st.n, st.seed)


# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 1: eine Front, vier Formen (live)
# ---------------------------------------------------------------------------------------------------------------------------------------

def rechne_formen(fam: str, R_: int, n: int, seed: int) -> dict:
    """Vier ε-Formen auf einer Instanz mit dem echten Löser (HiGHS, mip_rel_gap = 0), gegen die exakte Front (DP) und mit dem Prüfer je Löser-Aufruf."""
    inst = S.make_instance(fam, R_, n, seed)
    F = K.front_dp(inst)
    formen = {}
    for form in K.FORMEN:
        sv = V.MilpSolver(inst)
        lauf = K.eps_front(sv, inst, form)
        kl = K.klassifiziere(lauf.punkte, F)
        formen[form] = {
            "aufrufe": lauf.aufrufe,
            "punkte": tuple(sorted(set(lauf.punkte))),
            "auf_front": kl.auf_front,
            "schwach": kl.schwach,
            "strikt": kl.strikt,
            "front_vollstaendig": kl.auf_front == len(F),
            "abbruch": lauf.abbruch,
            "pruefer": tuple(V.pruefe_log(inst, F, sv.log)),
        }
    return {"F": tuple(F), "formen": formen, "C": inst.C}


def verdict_formen(F: int, formen: dict) -> tuple[str, str]:
    """Verdikt zu Experiment 1 aus der Zählung: `F` = Zahl der Frontpunkte, `formen[form]` mit aufrufe, punkte, schwach, strikt, auf_front."""
    if any(f.get("abbruch") for f in formen.values()):
        return "error", "Ein Löser-Aufruf endete mit einem Status außer „optimal“ und „unzulässig“; das Ergebnis dieser Form gilt nicht (Meldung siehe Tabelle)."
    ein, lex, m, zus = formen["einfach"], formen["lex"], formen["M"], formen["zusatz"]
    ausser = {k: v["schwach"] + v["strikt"] for k, v in formen.items()}
    if not any(ausser.values()) and all(v["auf_front"] == F for v in formen.values()):
        return "success", (f"Kein Effekt: alle vier Formen lieferten dieselben {F} Frontpunkte, keine Form einen Punkt außerhalb der Front. "
                           f"Aufrufe: einfach {ein['aufrufe']}, lexikographisch {lex['aufrufe']}, Form M {m['aufrufe']}, Zusatzterm {zus['aufrufe']}.")
    teile = [f"einfache Form: {ein['aufrufe']} Aufrufe, {ausser['einfach']} Punkt(e) nicht auf der Front" + (" (schwach effizient)" if ein["schwach"] and not ein["strikt"] else ""),
             f"lexikographisch: {lex['aufrufe']} Aufrufe, {ausser['lex']} außerhalb",
             f"Form M: {m['aufrufe']} Aufrufe, {ausser['M']} außerhalb",
             f"Zusatzterm: {zus['aufrufe']} Aufrufe, {ausser['zusatz']} außerhalb"]
    fehlt = [k for k, v in formen.items() if v["auf_front"] < F]
    ende = f" Frontpunkte fehlten bei: {', '.join(fehlt)}." if fehlt else f" Nach dem Filtern auf nicht dominierte Punkte war die Front bei jeder Form vollständig ({F} Punkte)."
    return ("warning" if any(ausser.values()) else "info"), "Bei " + str(F) + " Frontpunkten: " + "; ".join(teile) + "." + ende


def verdict_pruefer(n_aufrufe: int, auffaellig: list) -> tuple[str, str]:
    """Verdikt des Prüfers (Experiment 5): `auffaellig` = Liste (Form, Nummer, Befunde)."""
    if not auffaellig:
        return "success", f"{n_aufrufe} Löser-Aufrufe geprüft (Status, Kapazität, Rückrechnung des Vektors, ε, Zielwert gegen die exakte Front): 0 auffällig."
    namen = sorted({b for _, _, bef in auffaellig for b in bef})
    return "warning", f"{len(auffaellig)} von {n_aufrufe} Löser-Aufrufen auffällig: {'; '.join(namen)}."


# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 2: Aufrufe je Frontpunkt (eingefroren, B1/B2)
# ---------------------------------------------------------------------------------------------------------------------------------------

def b1_zellen(daten: dict | None = None) -> list[dict]:
    daten = daten or lade_daten()
    out = []
    for z in daten["b1"]["zellen"]:
        inst = z["instanzen"]
        zeile = {"fam": z["fam"], "R": z["R"], "n": z["n"], "k": len(inst), "F_mittel": sum(i["F"] for i in inst) / len(inst), "F_summe": sum(i["F"] for i in inst)}
        for form in K.FORMEN:
            paare = [(i[form]["aufrufe"], i["F"]) for i in inst]
            zeile[form] = {"gepoolt": K.gepoolt(paare), "median": K.instanz_median(paare)}
            zeile[f"inst_aus_{form}"] = sum(1 for i in inst if i[form]["schwach"] + i[form]["strikt"] > 0)
        out.append(zeile)
    return out


def b1_gesamt(daten: dict | None = None, ohne_pos: bool = False) -> dict:
    """Alle Instanzen (oder die ohne die Gegenprobe pos): gepoolt, Instanz-Median (mit Min/Max), Punkte außerhalb, Instanzen mit Punkten außerhalb."""
    daten = daten or lade_daten()
    inst = [i for z in daten["b1"]["zellen"] if not (ohne_pos and z["fam"] == "pos") for i in z["instanzen"]]
    out = {"instanzen": len(inst), "F_summe": sum(i["F"] for i in inst), "F_mittel": sum(i["F"] for i in inst) / len(inst), "F_median": median(i["F"] for i in inst)}
    for form in K.FORMEN:
        paare = [(i[form]["aufrufe"], i["F"]) for i in inst]
        verh = [a / f for a, f in paare]
        out[form] = {
            "gepoolt": K.gepoolt(paare), "median": K.instanz_median(paare), "min": min(verh), "max": max(verh), "aufrufe": sum(a for a, _ in paare),
            "punkte": sum(i[form]["punkte"] for i in inst), "ausserhalb": sum(i[form]["schwach"] + i[form]["strikt"] for i in inst),
            "strikt": sum(i[form]["strikt"] for i in inst), "fehlend": sum(i[form]["fehlend"] for i in inst),
            "instanzen_aus": sum(1 for i in inst if i[form]["schwach"] + i[form]["strikt"] > 0),
        }
    ueber = [i["einfach"]["aufrufe"] - i["F"] for i in inst]
    out["einfach_aufrufe_minus_F"] = {"mittel": sum(ueber) / len(ueber), "median": median(ueber), "max": max(ueber)}
    return out


def b1_zeiten(daten: dict | None = None) -> list[dict]:
    """Je Zelle: Median der Wanduhrzeiten (DP, Form M, alle vier Formen zusammen) und in wie vielen Instanzen die DP schneller ist als die Form M beziehungsweise alle vier Formen. Nur Größenordnung."""
    daten = daten or lade_daten()
    out = []
    for z in daten["b1"]["zellen"]:
        inst = z["instanzen"]
        vier = [sum(i[f]["sek"] for f in K.FORMEN) for i in inst]
        out.append({"fam": z["fam"], "R": z["R"], "n": z["n"], "k": len(inst), "dp_median": median(i["dp_s"] for i in inst), "m_median": median(i["M"]["sek"] for i in inst),
                    "vier_median": median(vier), "dp_schneller_als_m": sum(1 for i in inst if i["dp_s"] < i["M"]["sek"]),
                    "dp_schneller_als_vier": sum(1 for i, v in zip(inst, vier) if i["dp_s"] < v)})
    return out


def b2_zeilen(daten: dict | None = None) -> list[dict]:
    """Löserabhängigkeit der einfachen Form: je Zelle und Löser(-Einstellung) die Summe der Punkte außerhalb der Front und die Zahl der Instanzen mit mindestens einem."""
    daten = daten or lade_daten()
    out = []
    for z in daten["b2"]["zeilen"]:
        aus = [i["ausserhalb"] for i in z["instanzen"]]
        out.append({"loeser": z["loeser"], "einstellung": (f"random_seed {z['loeser_seed']}" if z["loeser"] == "HiGHS" else f"{z['form']}"), "fam": z["fam"], "R": z["R"], "n": z["n"],
                    "ausserhalb": sum(aus), "instanzen_aus": sum(1 for a in aus if a), "instanzen": len(aus), "strikt": sum(i["strikt"] for i in z["instanzen"]),
                    "fehlend": sum(i["fehlend"] for i in z["instanzen"])})
    return out


def verdict_je_punkt(g_alle: dict, g_ohne_pos: dict) -> tuple[str, str]:
    """Verdikt zu Experiment 2 aus den Messwerten (Form M, lexikographisch, einfach); beide Maße stehen im Satz."""
    def f(form, mass):
        return zahl(g_alle[form][mass], 2)
    return "info", (f"Über {g_alle['instanzen']} Instanzen (Löser HiGHS, adaptiv, ganzzahlig) kostet die Form M gepoolt {f('M', 'gepoolt')} Aufrufe je Frontpunkt (Instanz-Median {f('M', 'median')}), "
                    f"die lexikographische Form {f('lex', 'gepoolt')} ({f('lex', 'median')}) und die einfache Form {f('einfach', 'gepoolt')} ({f('einfach', 'median')}). "
                    f"Ohne die Gegenprobe (positiv korreliert) sind es gepoolt {zahl(g_ohne_pos['M']['gepoolt'])} / {zahl(g_ohne_pos['lex']['gepoolt'])} / {zahl(g_ohne_pos['einfach']['gepoolt'])}.")


# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 3: Zusatzterm und Toleranz (B3)
# ---------------------------------------------------------------------------------------------------------------------------------------

def konfig_id(delta: str, norm: str, opt: str) -> str:
    suffix = {"standard": "", "tol1e-9": "_tol1e-9", "tol1e-4": "_tol1e-4", "gap0": "_gap0", "gap10": "_gap10"}[opt]
    return f"d{delta}_{norm}{suffix}"


def toleranz_von(opt: str) -> float:
    """mip_feasibility_tolerance der Einstellung (die Optionen mip_abs_gap ändern sie nicht)."""
    return C.OPT_OPTIONEN[opt].get("mip_feasibility_tolerance", C.TOLERANZ_STANDARD)


def gespeicherter_zusatz(settings: Settings, daten: dict | None = None) -> dict | None:
    """Gespeicherte Messzeile (Instanz `zi` der ersten Stichprobe) zur Einstellung, oder None, wenn diese Kombination nicht gemessen wurde."""
    daten = daten or lade_daten()
    kon = daten["b3"]["konfigurationen"].get(konfig_id(settings.delta, settings.norm, settings.opt))
    if kon is None:
        return None
    return next((z for z in kon["instanzen"] if z["seed"] == settings.zi), None)


def rechne_zusatz(settings: Settings) -> dict:
    """Live: ein Lauf der Zusatzterm-Form auf Instanz `zi` der Messzelle (neg, R = 100, n = 30)."""
    fam, R_, n = C.MESS_ZELLE
    inst = S.make_instance(fam, R_, n, settings.zi)
    F = K.front_dp(inst)
    delta = float(settings.delta)
    r = float(sum(inst.p2)) if settings.norm == "summe" else float(R.spanne(F))
    sv = V.MilpSolver(inst, C.OPT_OPTIONEN[settings.opt])
    lauf = K.eps_front(sv, inst, "zusatz", delta=delta, r=r)
    kl = K.klassifiziere(lauf.punkte, F)
    return {"aufrufe": lauf.aufrufe, "F": len(F), "schwach": kl.schwach, "strikt": kl.strikt, "fehlend": len(F) - kl.auf_front, "e": delta / r, "r": r,
            "abbruch": lauf.abbruch, "pruefer_auffaellig": len(V.pruefe_log(inst, F, sv.log))}


def verdict_zusatz(e: float, tol: float, ausserhalb: int, fehlend: int, aufrufe: int, F: int, herkunft: str) -> tuple[str, str]:
    """Verdikt zu Experiment 3 aus einem Lauf: e = δ/r (Gewinn eines Ziel-2-Schritts im Zielwert), tol = mip_feasibility_tolerance, `herkunft` = „gespeichert“ oder „live“."""
    kopf = f"Instanz mit {F} Frontpunkten ({herkunft}): e = δ/r = {pot(e)}, Toleranz {pot(tol, 0)}, {aufrufe} Aufrufe (Front + 1 = {F + 1})."
    if fehlend > 0:
        return "warning", (kopf + f" **{fehlend} Frontpunkte fehlen und {ausserhalb} Punkte liegen außerhalb der Front**: die Einstellung hat den Löser erreicht und die Optima verfälscht. "
                           "Fehlende Frontpunkte treten sonst in keiner Messung dieser Seite auf.")
    if ausserhalb > 0:
        return "warning", (kopf + f" Der Zusatzterm lieferte **{_zusatzpunkte(ausserhalb)} außerhalb der Front**, kein Frontpunkt fehlt. "
                           + ("Hier liegt e unter der Toleranz (Deutung aus Messung, Löserquelltext nicht gelesen)." if e < tol else "Hier liegt e **nicht** unter der Toleranz: die Regel „e < Toleranz“ erklärt diesen Fall nicht."))
    if e < tol:
        return "info", kopf + " Keine zusätzlichen Punkte, obwohl e unter der Toleranz liegt: in der Messreihe trat der Fehler nicht in jeder Instanz auf."
    return "success", kopf + " Kein Effekt: keine zusätzlichen Punkte, kein fehlender Frontpunkt, e liegt nicht unter der Toleranz."


def b3_zeilen(daten: dict | None = None, stichprobe: str = "erste") -> list[dict]:
    """Je Konfiguration: e im Mittel, zusätzliche Punkte außerhalb der Front, Instanzen mit, fehlende Frontpunkte, Mehraufrufe gegenüber |F|+1. Stichprobe „erste“ = Instanzen 0 bis 5, „zweite“ = 6 bis 11."""
    daten = daten or lade_daten()
    seeds = range(6) if stichprobe == "erste" else range(6, 12)
    out = []
    for kid, kon in daten["b3"]["konfigurationen"].items():
        inst = [i for i in kon["instanzen"] if i["seed"] in seeds]
        if not inst:
            continue
        aus = [i["schwach"] + i["strikt"] for i in inst]
        out.append({"id": kid, "delta": kon["delta"], "norm": kon["norm"], "optionen": kon["optionen"], "k": len(inst), "e_mittel": sum(i["e"] for i in inst) / len(inst),
                    "ausserhalb": sum(aus), "instanzen_aus": sum(1 for a in aus if a), "fehlend": sum(i["fehlend"] for i in inst),
                    "mehraufrufe": sum(i["aufrufe"] - (i["F"] + 1) for i in inst), "tol": kon["optionen"].get("mip_feasibility_tolerance", C.TOLERANZ_STANDARD)})
    return out


def b3_regel(zeilen: list[dict]) -> tuple[int, int, list[str]]:
    """Regel „zusätzliche Punkte in mindestens einer Instanz ⇔ e (Mittel) < mip_feasibility_tolerance“ über die Konfigurationen ohne die Wirkungsprobe: (stimmt, gesamt, Ausnahmen)."""
    stimmt, gesamt, ausnahmen = 0, 0, []
    for z in zeilen:
        if z["fehlend"] > 0:
            continue
        gesamt += 1
        if (z["e_mittel"] < z["tol"]) == (z["ausserhalb"] > 0):
            stimmt += 1
        else:
            ausnahmen.append(z["id"])
    return stimmt, gesamt, ausnahmen


# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 4: festes Raster gegen adaptiv
# ---------------------------------------------------------------------------------------------------------------------------------------

def raster_zahlen(F, s: int) -> dict:
    """Zählung des festen Rasters auf der exakten Front (Form M, ein Aufruf je ε, ohne die zwei Randaufrufe) gegen die adaptive Form M."""
    P = len(F)
    gef = len(R.raster_gefunden(F, s))
    return {"P": P, "spanne": R.spanne(F), "aufrufe": R.raster_aufrufe(F, s), "gefunden": gef, "je_punkt": R.raster_aufrufe(F, s) / P, "adaptiv": P + 1,
            "adaptiv_je_punkt": (P + 1) / P, "dichte": R.dichte(F)}


def verdict_raster(z: dict, s: int) -> tuple[str, str]:
    """Verdikt zu Experiment 4 aus der Zählung (Verfahren: festes Raster ε = q0 + k·s, Form M; Zähler Aufrufe, Nenner Frontpunkte)."""
    je = zahl(z["je_punkt"], 1)
    kopf = (f"Schrittweite {s} braucht Spanne/{s} abgerundet + 1 = {_aufrufe(z['aufrufe'])} (zuzüglich 2 Randaufrufe für die Spanne {z['spanne']}) für {z['P']} Frontpunkte, "
            f"das sind {je} Aufrufe je Frontpunkt (Verfahren Raster, Form M); gefunden werden {z['gefunden']} von {z['P']}. Adaptiv (Form M): {_aufrufe(z['adaptiv'])}.")
    if z["gefunden"] < z["P"]:
        return "warning", kopf + f" Das Raster verfehlt {z['P'] - z['gefunden']} Frontpunkte; nur die Schrittweite 1 ist bei ganzzahligen Zielen garantiert vollständig."
    if s == 1:
        return "info", kopf + " Schrittweite 1 findet die ganze Front, kostet aber mehr Aufrufe als die adaptive Fortsetzung."
    return "info", kopf + " Bei dieser Instanz findet das Raster trotzdem die ganze Front; eine Garantie ist das für s > 1 nicht (hängt an der Lage der Werte)."


def b6_zellen(daten: dict | None = None) -> list[dict]:
    daten = daten or lade_daten()
    out = []
    for z in daten["b6"]["zellen"]:
        inst = z["instanzen"]
        je = [i["aufrufe_s1"] / i["F"] for i in inst]
        zeile = {"fam": z["fam"], "R": z["R"], "n": z["n"], "k": len(inst), "median": median(je), "min": min(je), "max": max(je),
                 "dichte_median": median(i["F"] / (i["spanne"] + 1) for i in inst), "F_mittel": sum(i["F"] for i in inst) / len(inst)}
        for s in daten["b6"]["schritte"]:
            zeile[f"anteil_s{s}"] = sum(i[f"anteil_s{s}"] for i in inst) / len(inst)
        out.append(zeile)
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 5: Skalierung von M (B4)
# ---------------------------------------------------------------------------------------------------------------------------------------

def m_wert(m: str, inst: S.Instanz) -> int:
    return K.m_sicher(inst) if m == "summe" else int(float(m))


def m_schluessel(m: str):
    return None if m == "summe" else int(float(m))


def gespeichertes_m(settings: Settings, daten: dict | None = None) -> dict | None:
    daten = daten or lade_daten()
    for zeile in daten["b4"]["zeilen"]:
        if zeile["M"] == m_schluessel(settings.m):
            return next((i for i in zeile["instanzen"] if i["seed"] == settings.zi), None)
    return None


def rechne_m(settings: Settings) -> dict:
    """Live: ein Lauf der Form M mit gewähltem M auf Instanz `zi` der Messzelle (neg, R = 100, n = 30)."""
    fam, R_, n = C.MESS_ZELLE
    inst = S.make_instance(fam, R_, n, settings.zi)
    F = K.front_dp(inst)
    M = m_wert(settings.m, inst)
    sv = V.MilpSolver(inst)
    lauf = K.eps_front(sv, inst, "M", M=M)
    kl = K.klassifiziere(lauf.punkte, F)
    return {"aufrufe": lauf.aufrufe, "F": len(F), "schwach": kl.schwach, "strikt": kl.strikt, "fehlend": len(F) - kl.auf_front, "M_eff": M,
            "summe_p1": sum(inst.p1), "m_mal_summe_p1": M * sum(inst.p1), "abbruch": lauf.abbruch}


def verdict_m(M: int, summe_p1: int, ausserhalb: int, fehlend: int, aufrufe: int, F: int, herkunft: str) -> tuple[str, str]:
    """Verdikt zu Experiment 5 aus einem Lauf der Form M mit dem Gewicht M (2^53 als Maßstab der Doppelgenauigkeit steht nur als Zahl da, nicht als Erklärung)."""
    faktor = 2.0 ** 53 / (M * summe_p1)
    lage = f"unter 2^53 = {pot(2.0 ** 53)}" if faktor >= 1 else f"über 2^53 = {pot(2.0 ** 53)}"
    m_text = str(M) if M < 10 ** 6 else pot(M, 0)
    kopf = f"Instanz mit {F} Frontpunkten ({herkunft}): M = {m_text}, M·Σp1 = {pot(M * summe_p1)} ({lage}), {aufrufe} Aufrufe (Front + 1 = {F + 1})."
    if fehlend > 0:
        return "warning", kopf + f" **{fehlend} Frontpunkte fehlen** und {ausserhalb} Punkte liegen außerhalb der Front."
    if ausserhalb > 0:
        if faktor >= 1:
            ursache = "Dieser Fall liegt unter 2^53: die Doppelgenauigkeit allein erklärt ihn nicht; die Ursache ist nicht isoliert."
        else:
            ursache = "Dieser Fall liegt über 2^53; in der Messreihe traten Fehler aber auch darunter auf, die Ursache ist nicht isoliert."
        return "warning", kopf + f" Die Form M lieferte **{_zusatzpunkte(ausserhalb)} außerhalb der Front**, kein Frontpunkt fehlt. " + ursache
    return "success", kopf + " Kein Effekt: die Form M lieferte genau die Front in |F| + 1 Aufrufen."


def b4_zeilen(daten: dict | None = None) -> list[dict]:
    daten = daten or lade_daten()
    out = []
    for z in daten["b4"]["zeilen"]:
        inst = z["instanzen"]
        aus = [i["schwach"] + i["strikt"] for i in inst]
        mit = [i["m_mal_summe_p1"] for i, a in zip(inst, aus) if a]
        out.append({"M": z["M"], "ausserhalb": sum(aus), "instanzen_aus": sum(1 for a in aus if a), "k": len(inst), "fehlend": sum(i["fehlend"] for i in inst),
                    "mehraufrufe": sum(i["aufrufe"] - (i["F"] + 1) for i in inst), "kleinstes_m_mal_p1": min(mit) if mit else None,
                    "auffaellig": sum(i["pruefer_auffaellig"] for i in inst)})
    return out
