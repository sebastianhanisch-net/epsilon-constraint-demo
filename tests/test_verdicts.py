"""Verdikte an von Hand gesetzten Werten: jede Schwelle, jeder Zweig und jede Zahl im Text steht hier (reine Funktionen, keine Seeds)."""

import pytest

import eps_evaluation as ev


def _f(aufrufe, auf_front, schwach=0, strikt=0, abbruch=None):
    return {"aufrufe": aufrufe, "auf_front": auf_front, "schwach": schwach, "strikt": strikt, "abbruch": abbruch, "punkte": ()}


def _formen(**kw):
    basis = {"einfach": _f(4, 3), "lex": _f(7, 3), "M": _f(4, 3), "zusatz": _f(4, 3)}
    basis.update(kw)
    return basis


def test_zahl_und_pot_formatieren_mit_komma_und_hochzahl():
    assert ev.zahl(1.05) == "1,05" and ev.zahl(2.0, 0) == "2" and ev.zahl(7.125, 1) == "7,1"
    assert ev.pot(7.2e-7) == "7,2·10⁻⁷" and ev.pot(1e-9, 0) == "1·10⁻⁹" and ev.pot(1e12, 0) == "1·10¹²" and ev.pot(0) == "0"


def test_verdikt_formen_kein_effekt():
    kind, text = ev.verdict_formen(3, _formen())
    assert kind == "success" and text.startswith("Kein Effekt: alle vier Formen lieferten dieselben 3 Frontpunkte")
    assert "einfach 4, lexikographisch 7, Form M 4, Zusatzterm 4" in text


def test_verdikt_formen_punkt_ausserhalb_der_front_wird_gezaehlt():
    kind, text = ev.verdict_formen(4, _formen(einfach=_f(6, 4, schwach=1), lex=_f(9, 4), M=_f(5, 4), zusatz=_f(5, 4)))
    assert kind == "warning"
    assert "Bei 4 Frontpunkten" in text and "einfache Form: 6 Aufrufe, 1 Punkt(e) nicht auf der Front (schwach effizient)" in text
    assert "lexikographisch: 9 Aufrufe, 0 außerhalb" in text and "Form M: 5 Aufrufe, 0 außerhalb" in text and "Zusatzterm: 5 Aufrufe, 0 außerhalb" in text
    assert "vollständig (4 Punkte)" in text


def test_verdikt_formen_strikt_dominiert_steht_nicht_als_schwach_effizient():
    kind, text = ev.verdict_formen(3, _formen(einfach=_f(5, 3, schwach=0, strikt=1)))
    assert kind == "warning" and "1 Punkt(e) nicht auf der Front" in text and "(schwach effizient)" not in text


def test_verdikt_formen_fehlende_frontpunkte_und_abbruch():
    kind, text = ev.verdict_formen(3, _formen(M=_f(3, 2)))
    assert "Frontpunkte fehlten bei: M." in text
    kind, text = ev.verdict_formen(3, _formen(lex=_f(2, 0, abbruch="Löser-Status 4")))
    assert kind == "error" and "Status außer" in text


def test_verdikt_pruefer():
    assert ev.verdict_pruefer(15, []) == ("success", "15 Löser-Aufrufe geprüft (Status, Kapazität, Rückrechnung des Vektors, ε, Zielwert gegen die exakte Front): 0 auffällig.")
    kind, text = ev.verdict_pruefer(15, [("zusatz", 4, ["Kapazität verletzt"]), ("zusatz", 9, ["Kapazität verletzt", "ε verletzt"])])
    assert kind == "warning" and text.startswith("2 von 15 Löser-Aufrufen auffällig: Kapazität verletzt; ε verletzt")


def test_verdikt_zusatz_vier_zweige_und_die_schwelle_ist_streng():
    tol = 1e-6
    k, t = ev.verdict_zusatz(7e-7, tol, 2, 0, 90, 87, "live gerechnet")
    assert k == "warning" and "**2 zusätzliche Punkte außerhalb der Front**" in t and "kein Frontpunkt fehlt" in t and "Hier liegt e unter der Toleranz" in t
    assert "e = δ/r = 7,0·10⁻⁷, Toleranz 1·10⁻⁶, 90 Aufrufe (Front + 1 = 88)" in t and "(live gerechnet)" in t
    k, t = ev.verdict_zusatz(7e-6, tol, 2, 0, 90, 87, "gespeicherte Messung")
    assert k == "warning" and "**nicht** unter der Toleranz" in t                       # Punkte außerhalb, obwohl e ≥ Toleranz: die Regel erklärt es nicht
    k, t = ev.verdict_zusatz(7e-7, tol, 0, 0, 88, 87, "gespeicherte Messung")
    assert k == "info" and "obwohl e unter der Toleranz liegt" in t
    k, t = ev.verdict_zusatz(7e-6, tol, 0, 0, 88, 87, "gespeicherte Messung")
    assert k == "success" and "Kein Effekt" in t
    k, t = ev.verdict_zusatz(tol, tol, 0, 0, 88, 87, "x")                                # e == Toleranz zählt nicht als darunter
    assert k == "success"
    k, t = ev.verdict_zusatz(7e-7, tol, 21, 38, 70, 87, "gespeicherte Messung")
    assert k == "warning" and "**38 Frontpunkte fehlen und 21 Punkte liegen außerhalb der Front**" in t


def test_verdikt_raster_zweige():
    z = {"P": 8, "spanne": 16, "aufrufe": 17, "gefunden": 8, "je_punkt": 17 / 8, "adaptiv": 9, "adaptiv_je_punkt": 9 / 8, "dichte": 8 / 17}
    k, t = ev.verdict_raster(z, 1)
    assert k == "info" and "Spanne/1 abgerundet + 1 = 17 Aufrufe (zuzüglich 2 Randaufrufe für die Spanne 16) für 8 Frontpunkte" in t and "2,1 Aufrufe je Frontpunkt" in t
    assert "gefunden werden 8 von 8" in t and "Adaptiv (Form M): 9 Aufrufe" in t and "kostet aber mehr Aufrufe" in t
    z5 = dict(z, aufrufe=4, gefunden=3)
    k, t = ev.verdict_raster(z5, 5)
    assert k == "warning" and "gefunden werden 3 von 8" in t and "verfehlt 5 Frontpunkte" in t
    k, t = ev.verdict_raster(dict(z, aufrufe=4, gefunden=8), 5)
    assert k == "info" and "Garantie" in t


def test_verdikt_m_drei_zweige_und_lage_zu_2_hoch_53():
    k, t = ev.verdict_m(10 ** 9, 1500, 0, 0, 88, 87, "gespeicherte Messung")
    assert k == "success" and "M = 1·10⁹, M·Σp1 = 1,5·10¹² (unter 2^53 = 9,0·10¹⁵)" in t and "Kein Effekt" in t           # 10^9 · 1500 = 1,5·10^12
    k, t = ev.verdict_m(10 ** 12, 1500, 4, 0, 91, 87, "live gerechnet")
    assert k == "warning" and "**4 zusätzliche Punkte außerhalb der Front**" in t and "unter 2^53" in t and "allein erklärt ihn nicht" in t
    k, t = ev.verdict_m(10 ** 13, 1500, 10, 0, 97, 87, "live gerechnet")
    assert "(über 2^53 = 9,0·10¹⁵)" in t and "auch darunter" in t
    k, t = ev.verdict_m(10 ** 13, 1500, 1, 0, 89, 87, "x")
    assert "**1 zusätzlicher Punkt außerhalb der Front**" in t
    k, t = ev.verdict_m(1355, 1631, 0, 0, 50, 49, "gespeicherte Messung")
    assert "M = 1355, M·Σp1 = 2,2·10⁶" in t                                                                              # kleines M ungerundet
    k, t = ev.verdict_m(10 ** 12, 1500, 21, 38, 70, 87, "x")
    assert k == "warning" and "**38 Frontpunkte fehlen**" in t


def test_b3_regel_zaehlt_ohne_wirkungsprobe_und_nennt_ausnahmen():
    zeilen = [
        {"id": "a", "e_mittel": 1e-7, "tol": 1e-6, "ausserhalb": 3, "fehlend": 0},      # e < tol und Punkte: stimmt
        {"id": "b", "e_mittel": 1e-5, "tol": 1e-6, "ausserhalb": 0, "fehlend": 0},      # e ≥ tol und keine: stimmt
        {"id": "c", "e_mittel": 1e-7, "tol": 1e-9, "ausserhalb": 1, "fehlend": 0},      # e ≥ tol, aber Punkte: Ausnahme
        {"id": "d", "e_mittel": 1e-7, "tol": 1e-6, "ausserhalb": 24, "fehlend": 46},     # Wirkungsprobe: nicht gezählt
    ]
    assert ev.b3_regel(zeilen) == (2, 3, ["c"])


def test_gepoolt_und_median_je_zelle_aus_handgesetzten_instanzen():
    daten = {"b1": {"zellen": [{"fam": "neg", "R": 10, "n": 20, "instanzen": [
        {"seed": 0, "F": 1, "dp_s": 0.01, **{f: {"aufrufe": 2 + (f == "lex"), "punkte": 1, "schwach": 0, "strikt": 0, "fehlend": 0, "sek": 0.1} for f in ("einfach", "lex", "M", "zusatz")}},
        {"seed": 1, "F": 9, "dp_s": 0.01, **{f: {"aufrufe": 10 + 9 * (f == "lex"), "punkte": 9, "schwach": 0, "strikt": 0, "fehlend": 0, "sek": 0.1} for f in ("einfach", "lex", "M", "zusatz")}},
    ]}]}}
    z = ev.b1_zellen(daten)[0]
    assert z["M"]["gepoolt"] == pytest.approx(12 / 10) and z["M"]["median"] == pytest.approx((2.0 + 10 / 9) / 2)     # (2 + 10) / (1 + 9); Median der Verhältnisse 2 und 10/9
    assert z["lex"]["gepoolt"] == pytest.approx(22 / 10)                                                              # (3 + 19) / (1 + 9) mit 2P + 1
    g = ev.b1_gesamt(daten)
    assert g["instanzen"] == 2 and g["F_summe"] == 10 and g["M"]["min"] == pytest.approx(10 / 9) and g["M"]["max"] == 2.0 and g["einfach_aufrufe_minus_F"]["max"] == 1
