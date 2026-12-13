"""Aussagen: jede Zahl der README und der App wird aus den eingefrorenen Messreihen (`daten/eps_tabellen.json`) über dieselben Auswertungsfunktionen wie in der App neu gerechnet.

Zwei Richtungen: (1) der Wortlaut der README enthält die Zahl, (2) die Auswertung der Daten ergibt sie. Löser-abhängige Größen stehen als eingefrorene Messung, ihre Neurechnung
(mit Löser) macht `tools/eps_make_tables.py --check --solver` als Band; hier werden sie nur gegen die Datei geprüft und auf Konstruktionsidentitäten, die für jeden Löser gelten."""

import json
import sys
from pathlib import Path

import pytest

import eps_constants as C
import eps_evaluation as ev
import eps_kern as K
import eps_raster as R
import eps_scenario as S

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
D = ev.lade_daten()
G = ev.b1_gesamt(D)
G48 = ev.b1_gesamt(D, ohne_pos=True)
Z = ev.zahl


def im_readme(*teile):
    for t in teile:
        assert t in README, f"README enthält nicht: {t!r}"


# ---------------------------------------------------------------------------------------------------------------------------------------
# B1: Aufrufe je Frontpunkt
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_b1_stichprobe_und_konstruktion():
    zellen = D["b1"]["zellen"]
    assert len(zellen) == 9 and all(len(z["instanzen"]) == 6 for z in zellen) and G["instanzen"] == 54 and G["F_summe"] == 1156 and G48["instanzen"] == 48
    im_readme("54 Instanzen (9 Zellen × 6; Σ\\|F\\| = 1156)", "48 Instanzen")
    for z in zellen:
        for i in z["instanzen"]:
            assert i["M"]["aufrufe"] == i["F"] + 1 and i["lex"]["aufrufe"] == 2 * i["F"] + 1                     # Konstruktion, jede Instanz
            for f in K.FORMEN:
                assert i[f]["strikt"] == 0 and i[f]["fehlend"] == 0 and i[f]["front_gleich"] and i[f]["abbruch"] is None
                # Der Prüfer markiert Aufrufe, deren exakter Zielwert unter dem Optimum liegt: beim Zusatzterm genau die mit Zusatzpunkt; bei der einfachen Form ist ein
                # schwach effizienter Punkt mit gleichem Erlös ein optimaler Wert und bleibt unauffällig (nur die Front-Klassifikation zeigt ihn).
                assert i[f]["pruefer_auffaellig"] == (i[f]["schwach"] if f == "zusatz" else 0)
            assert i["einfach"]["aufrufe"] == i["einfach"]["punkte"] + 1 and i["zusatz"]["aufrufe"] == i["zusatz"]["punkte"] + 1


def test_b1_gepoolt_und_instanz_median():
    e, l, m, zu = G["einfach"], G["lex"], G["M"], G["zusatz"]
    assert (Z(m["gepoolt"], 3), Z(m["median"], 3)) == ("1,047", "1,074")
    assert (Z(l["gepoolt"], 3), Z(l["median"], 3)) == ("2,047", "2,074")
    assert (Z(zu["gepoolt"], 3), Z(zu["median"], 3)) == ("1,048", "1,074")
    assert (Z(e["gepoolt"], 3), Z(e["median"], 3)) == ("1,120", "1,167")
    im_readme("Form M 1,047 / 1,074; lexikographisch 2,047 / 2,074; Zusatzterm 1,048 / 1,074; einfach 1,120 / 1,167")
    assert G["F_mittel"] == pytest.approx(1156 / 54) and G["F_median"] == 13.5
    # Nenner und Zähler nachrechnen (Zähleinheit Löser-Aufruf, Nenner Frontpunkte)
    inst = [i for z in D["b1"]["zellen"] for i in z["instanzen"]]
    assert sum(i["M"]["aufrufe"] for i in inst) / sum(i["F"] for i in inst) == pytest.approx(m["gepoolt"])
    assert K.gepoolt([(i["M"]["aufrufe"], i["F"]) for i in inst]) == pytest.approx(m["gepoolt"])
    assert K.instanz_median([(i["M"]["aufrufe"], i["F"]) for i in inst]) == pytest.approx(m["median"])


def test_b1_ohne_gegenprobe():
    assert (Z(G48["M"]["gepoolt"], 3), Z(G48["M"]["median"], 3)) == ("1,042", "1,067")
    assert (Z(G48["lex"]["gepoolt"], 3), Z(G48["lex"]["median"], 3)) == ("2,042", "2,067")
    assert (Z(G48["einfach"]["gepoolt"], 3), Z(G48["einfach"]["median"], 3)) == ("1,117", "1,131")
    im_readme("M 1,042 / 1,067; lexikographisch 2,042 / 2,067; einfach 1,117 / 1,131")


def test_einfache_form_punkte_ausserhalb():
    e = G["einfach"]
    assert (e["ausserhalb"], e["instanzen_aus"], e["strikt"], e["fehlend"]) == (85, 30, 0, 0)
    ab = G["einfach_aufrufe_minus_F"]
    assert (Z(ab["mittel"], 1), Z(ab["median"], 0), ab["max"]) == ("2,6", "2", 9)
    im_readme("85 Punkte in 30 von 54 Instanzen", "Mittel 2,6, Median 2, Maximum 9")
    r10 = [z for z in D["b1"]["zellen"] if z["R"] == 10]
    r100 = [z for z in D["b1"]["zellen"] if z["R"] == 100]
    n10 = sum(1 for z in r10 for i in z["instanzen"] if i["einfach"]["schwach"] > 0)
    n100 = sum(1 for z in r100 for i in z["instanzen"] if i["einfach"]["schwach"] > 0)
    assert (n10, sum(len(z["instanzen"]) for z in r10), n100, sum(len(z["instanzen"]) for z in r100)) == (19, 24, 11, 30)
    im_readme("R = 10: 19 von 24 Instanzen betroffen (Zellen unkorreliert und negativ); R = 100: 11 von 30 (darunter 6 Instanzen der Gegenprobe ohne Treffer)")
    assert [z["inst_aus_einfach"] for z in ev.b1_zellen(D)] == [4, 4, 0, 1, 5, 6, 5, 5, 0]                  # die Tabelle der App, Zelle für Zelle


def test_zusatzterm_in_der_hauptreihe():
    z = G["zusatz"]
    assert (z["ausserhalb"], z["instanzen_aus"], z["fehlend"]) == (1, 1, 0)
    im_readme("1 zusätzlicher Punkt in 1 von 54 Instanzen")


def test_lex_und_m_nie_zusatzpunkte():
    assert G["lex"]["ausserhalb"] == 0 and G["M"]["ausserhalb"] == 0


# ---------------------------------------------------------------------------------------------------------------------------------------
# B2: Löser gegen Löser
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_b2_loeser_gegen_loeser():
    zeilen = ev.b2_zeilen(D)
    sel = lambda loeser, einst, fam, R_, n: next(z for z in zeilen if (z["loeser"], z["einstellung"], z["fam"], z["R"], z["n"]) == (loeser, einst, fam, R_, n))  # noqa: E731
    assert [sel("HiGHS", f"random_seed {s}", "neg", 100, 20)["ausserhalb"] for s in range(5)] == [7, 7, 7, 7, 8]
    assert sel("CP-SAT", "einfach", "neg", 100, 20)["ausserhalb"] == 7 and sel("CP-SAT", "lex", "neg", 100, 20)["ausserhalb"] == 0
    assert sel("CP-SAT", "einfach", "unc", 10, 30)["ausserhalb"] == 12 and sel("CP-SAT", "lex", "unc", 10, 30)["ausserhalb"] == 0
    assert sel("CP-SAT", "einfach", "neg", 10, 30)["ausserhalb"] == 28 and sel("CP-SAT", "lex", "neg", 10, 30)["ausserhalb"] == 0
    assert all(z["strikt"] == 0 and z["fehlend"] == 0 for z in zeilen)
    im_readme("7, 7, 7, 7 und 8 Punkte außerhalb; CP-SAT (1 Worker) einfach 7, lexikographisch 0", "CP-SAT 12 gegen 0", "28 gegen 0")


# ---------------------------------------------------------------------------------------------------------------------------------------
# B3: Zusatzterm und Toleranz
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_b3_tabelle_und_regel():
    z = {r["id"]: r for r in ev.b3_zeilen(D, "erste")}
    assert (z["d1e-2_summe"]["ausserhalb"], z["d1e-3_spanne"]["ausserhalb"], z["d1e-3_summe_tol1e-9"]["ausserhalb"], z["d1e-4_summe_tol1e-9"]["ausserhalb"]) == (0, 0, 0, 0)
    assert (z["d1e-4_summe"]["ausserhalb"], z["d1e-4_summe"]["instanzen_aus"], ev.pot(z["d1e-4_summe"]["e_mittel"])) == (6, 4, "7,2·10⁻⁸")
    assert (z["d1e-3_summe"]["ausserhalb"], z["d1e-3_summe_gap0"]["ausserhalb"]) == (1, 1)
    assert (z["d1e-3_summe_gap10"]["ausserhalb"], z["d1e-3_summe_gap10"]["fehlend"]) == (24, 46)
    assert [r["fehlend"] for r in z.values() if r["id"] != "d1e-3_summe_gap10"] == [0] * 9
    assert ev.b3_regel(list(z.values())) == (9, 9, [])
    assert ev.b3_regel(ev.b3_zeilen(D, "zweite")) == (3, 3, [])
    im_readme("9 von 9 Konfigurationen", "3 von 3 an den Instanzen 6 bis 11", "e = 7,2·10⁻⁸ bei Toleranz 10⁻⁶: 6 zusätzliche Punkte in 4 von 6 Instanzen",
              "(1 gegen 1 Punkt)", "24 Zusatzpunkte und 46 fehlende Frontpunkte")
    # die einzigen fehlenden Frontpunkte der ganzen Messung stehen in der Wirkungsprobe
    fehlend_sonst = sum(i["fehlend"] for kid, k in D["b3"]["konfigurationen"].items() if kid != "d1e-3_summe_gap10" for i in k["instanzen"])
    fehlend_sonst += sum(i[f]["fehlend"] for zz in D["b1"]["zellen"] for i in zz["instanzen"] for f in K.FORMEN)
    fehlend_sonst += sum(i["fehlend"] for zeile in D["b4"]["zeilen"] for i in zeile["instanzen"])
    fehlend_sonst += sum(z["fehlend"] for z in ev.b2_zeilen(D))
    assert fehlend_sonst == 0


def test_b3_zweite_stichprobe_ist_von_der_ersten_getrennt():
    seeds_erste = {i["seed"] for k in D["b3"]["konfigurationen"].values() for i in k["instanzen"] if i["seed"] < 6}
    assert seeds_erste == set(range(6))
    assert {i["seed"] for i in D["b3"]["konfigurationen"]["d1e-3_summe"]["instanzen"]} == set(range(12))
    assert ev.b3_zeilen(D, "zweite") and all(r["k"] == 6 for r in ev.b3_zeilen(D, "zweite"))


# ---------------------------------------------------------------------------------------------------------------------------------------
# B4: große M
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_b4_grosse_m():
    z = ev.b4_zeilen(D)
    assert [(r["M"], r["ausserhalb"], r["instanzen_aus"]) for r in z] == [(None, 0, 0), (10 ** 6, 0, 0), (10 ** 9, 0, 0), (10 ** 10, 2, 1), (10 ** 11, 0, 0), (10 ** 12, 1, 1), (10 ** 13, 7, 5)]
    assert all(r["fehlend"] == 0 and r["k"] == 6 for r in z)
    kleinste = min(r["kleinstes_m_mal_p1"] for r in z if r["kleinstes_m_mal_p1"])
    assert kleinste == 15280000000000 and round(2.0 ** 53 / kleinste) == 589                                  # 9,007·10^15 / 1,528·10^13 = 589,5; die README sagt „rund 590“
    im_readme("10¹⁰ (2 Punkte in 1 Instanz), 10¹² (1 in 1) und 10¹³ (7 in 5)", "Kleinstes M·Σp¹ mit Fehler: 1,5·10¹³, rund 590-mal unter 2⁵³")
    assert ev.pot(kleinste) == "1,5·10¹³" and kleinste * 585 < 2 ** 53 < kleinste * 595


# ---------------------------------------------------------------------------------------------------------------------------------------
# B6: Raster (DP, ohne Löser)
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_b6_raster_medians_und_anteile():
    z = {(r["fam"], r["R"], r["n"]): r for r in ev.b6_zellen(D)}
    assert len(z) == 12 and all(r["k"] == 10 for r in z.values()) and D["b6"]["schritte"] == [1, 2, 5, 10]
    assert (Z(z["neg", 10, 20]["median"], 1), Z(z["neg", 10, 30]["median"], 1)) == ("2,0", "1,8")
    assert (Z(z["neg", 100, 20]["median"], 1), Z(z["neg", 100, 30]["median"], 1)) == ("9,3", "7,3")
    assert (Z(z["unc", 1000, 20]["median"], 1), Z(z["unc", 1000, 30]["median"], 1)) == ("156,7", "142,8")
    assert (Z(z["unc", 10, 20]["median"], 1), Z(z["unc", 10, 30]["median"], 1)) == ("2,6", "2,2")
    assert (Z(z["unc", 100, 20]["median"], 1), Z(z["unc", 100, 30]["median"], 1)) == ("15,9", "12,4")
    assert (Z(z["neg", 1000, 20]["median"], 2), Z(z["neg", 1000, 30]["median"], 2)) == ("79,65", "80,02")
    im_readme("2,0 (n = 20) und 1,8 (n = 30)", "9,3 und 7,3", "156,7 und 142,8", "hier 2,6 / 2,2, 15,9 / 12,4, 156,7 / 142,8, 2,0 / 1,8, 9,3 / 7,3, 79,65 / 80,02")
    assert (Z(z["neg", 10, 30]["anteil_s5"], 2), Z(z["neg", 100, 30]["anteil_s5"], 2), Z(z["unc", 1000, 30]["anteil_s5"], 3)) == ("0,37", "0,75", "0,996")
    assert all(r["anteil_s1"] == 1.0 for r in z.values())
    im_readme("0,37 (negativ R = 10, n = 30), 0,75 (negativ R = 100, n = 30), 0,996 (unkorreliert R = 1000, n = 30; also nicht 1: in 1 von 10 Instanzen fehlt ein Punkt)")


def test_b6_exakt_neu_gerechnet():
    """Der Löser-freie Teil läuft hier vollständig neu (DP und Raster), nicht nur gegen die Datei."""
    for zelle in D["b6"]["zellen"][:4]:
        for i in zelle["instanzen"][:3]:
            F = K.front_dp(S.make_instance(zelle["fam"], zelle["R"], zelle["n"], i["seed"]))
            assert (i["F"], i["spanne"], i["aufrufe_s1"]) == (len(F), R.spanne(F), R.raster_aufrufe(F, 1))
            assert i["aufrufe_s1"] == i["spanne"] + 1


def test_tabellenerzeuger_check_ohne_loeser_ist_gruen():
    sys.path.insert(0, str(ROOT / "tools"))
    import eps_make_tables as T

    assert T.check(False) == 0


# ---------------------------------------------------------------------------------------------------------------------------------------
# Zeiten (nur die Zählung, nie ein Zeitwert)
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_dp_gegen_epsilon_schleife_zaehlung():
    zt = ev.b1_zeiten(D)
    assert sum(z["k"] for z in zt) == 54 and sum(z["dp_schneller_als_m"] for z in zt) == 54 and sum(z["dp_schneller_als_vier"] for z in zt) == 54
    im_readme("In allen 54 Instanzen (n = 20 und 30) war die DP schneller")


# ---------------------------------------------------------------------------------------------------------------------------------------
# Zahlen aus Presets, Hilfetexten und Modell
# ---------------------------------------------------------------------------------------------------------------------------------------

def test_preset_hilfetexte_nennen_nur_wahre_zahlen():
    def front(name):
        p = C.PRESETS[name]
        return K.front_dp(S.make_instance(p["fam"], p["R"], p["n"], p["seed"]))

    assert len(front("Standardfall (negativ korreliert, n = 16)")) == 21 and "21 Frontpunkten" in C.PRESET_HELP["Standardfall (negativ korreliert, n = 16)"]
    assert len(front("Ohne Effekt: alle vier Formen gleich")) == 7 and "7 Frontpunkten" in C.PRESET_HELP["Ohne Effekt: alle vier Formen gleich"]
    assert len(front("Gegenprobe: positiv korreliert (kurze Front)")) == 3 and "nur 3 Punkte" in C.PRESET_HELP["Gegenprobe: positiv korreliert (kurze Front)"]
    for name, text in C.PRESET_HELP.items():
        assert text and text != "TODO", name


def test_modellzahlen_im_readme():
    assert S.GEWICHT_MAX == 20 and K.m_sicher(S.make_instance("neg", 100, 8, 0)) == sum(S.make_instance("neg", 100, 8, 0).p2) + 1
    im_readme("ganze Zahlen 1 bis 20", "$M = \\sum p^2_j + 1$")


def test_erzeugerangabe_der_datei():
    assert D["erzeuger"]["scipy"] and D["erzeuger"]["python"]
    im_readme(f"scipy {D['erzeuger']['scipy']}")
    json.dumps(D)                                                                                           # serialisierbar
