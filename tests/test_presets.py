"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset zeigt, was sein Name sagt (an der Zählung, bandfest für Löser-Gleichstände)."""

import eps_constants as C
import eps_evaluation as ev
import eps_kern as K
import eps_presets as P
import eps_scenario as S


def _settings(preset):
    return ev.Settings(fam=preset["fam"], n=preset["n"], R=preset["R"], seed=preset["seed"], delta=preset["delta"], norm=preset["norm"], opt=preset["opt"], zi=preset["zi"], s=preset["s"], m=preset["m"])


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name] and C.PRESET_HELP[name] != "TODO"


def test_preset_values_are_inside_the_regler_bounds():
    for name, preset in C.PRESETS.items():
        for key, state_key in P.PRESET_KEYS.items():
            spec = P.SETTING_SPECS[state_key]
            if spec.choices is not None:
                assert preset[key] in spec.choices, (name, key)
            else:
                assert spec.lo <= preset[key] <= spec.hi, (name, key)


def test_default_preset_equals_the_default_settings():
    assert _settings(C.PRESETS[next(iter(C.PRESETS))]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_unterscheiden_sich_paarweise():
    assert len({tuple(sorted(p.items())) for p in C.PRESETS.values()}) == len(C.PRESETS)


def test_ohne_effekt_preset_ist_robust_ohne_effekt():
    """Das Preset „Ohne Effekt“ darf unter keiner Gleichstandswahl des Lösers einen Punkt außerhalb der Front liefern: je ε ist das Optimum der einfachen Form eindeutig."""
    from helpers import BruteSolver

    preset = C.PRESETS["Ohne Effekt: alle vier Formen gleich"]
    inst = S.make_instance(preset["fam"], preset["R"], preset["n"], preset["seed"])
    F = K.front_dp(inst)
    gut = K.eps_front(BruteSolver(inst, "gut"), inst, "einfach")
    schlecht = K.eps_front(BruteSolver(inst, "schlecht"), inst, "einfach")
    assert set(gut.punkte) == set(schlecht.punkte) == set(F) and schlecht.aufrufe == len(F) + 1


def test_falle_presets_zeigen_ihre_falle_in_der_messreihe():
    daten = ev.lade_daten()
    falle = _settings(C.PRESETS["Zusatzterm-Falle (δ/r unter der Toleranz)"])
    gegen = _settings(C.PRESETS["Gegenfall: Toleranz 1e-9 statt 1e-6"])
    z_falle, z_gegen = ev.gespeicherter_zusatz(falle, daten), ev.gespeicherter_zusatz(gegen, daten)
    assert z_falle is not None and z_gegen is not None
    assert z_falle["schwach"] + z_falle["strikt"] > 0 and z_falle["fehlend"] == 0 and z_falle["e"] < ev.toleranz_von(falle.opt)
    assert z_gegen["schwach"] + z_gegen["strikt"] == 0 and z_gegen["e"] >= 0 and ev.toleranz_von(gegen.opt) < z_gegen["e"]
    m_preset = _settings(C.PRESETS["Sehr großes M (10^13)"])
    zm = ev.gespeichertes_m(m_preset, daten)
    assert zm is not None and zm["M_eff"] == 10 ** 13 and zm["schwach"] + zm["strikt"] > 0 and zm["fehlend"] == 0


def test_raster_preset_verfehlt_punkte_auf_der_exakten_front():
    s5 = _settings(C.PRESETS["Raster mit Schrittweite 5"])
    F = K.front_dp(S.make_instance(s5.fam, s5.R, s5.n, s5.seed))
    z = ev.raster_zahlen(F, s5.s)
    assert z["gefunden"] < z["P"] and z["aufrufe"] == z["spanne"] // 5 + 1
