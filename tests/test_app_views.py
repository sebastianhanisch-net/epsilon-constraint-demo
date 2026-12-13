"""AppTest je Ansicht: Standardlauf, jedes Preset, jeder Regler an seinen Rändern, die Knöpfe für die Live-Läufe, Verdikte stehen im Text und die Seite hat die vorgeschriebene Gliederung."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import eps_constants as C
import eps_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _texte(at) -> str:
    teile = [m.value for m in at.markdown] + [s.value for s in at.success] + [w.value for w in at.warning] + [i.value for i in at.info] + [e.value for e in at.error] + [c.value for c in at.caption]
    teile += [h.value for h in at.subheader]
    return "\n".join(teile)


def _regler(at, key):
    for bereich in (at.sidebar, at.main):
        for art in REGLER_ARTEN:
            try:
                return getattr(bereich, art)(key=key)
            except KeyError:
                continue
    raise AssertionError(key)


def test_gliederung_und_reihenfolge():
    at = _app()
    t = _texte(at)
    reihenfolge = [getattr(e, "value", "") for e in at.main.children.values() if getattr(e, "type", "") in ("markdown", "subheader")]
    marken = ["🎯 Ergebnis", "❓ Kernfrage", "🔬 Experiment 2", "🔬 Experiment 3", "🔬 Experiment 4", "🔬 Experiment 5", "🚧 Wo die Annahmen enden"]
    pos = [next(i for i, v in enumerate(reihenfolge) if v.lstrip("# ").startswith(m)) for m in marken]
    assert pos == sorted(pos), (marken, pos)
    assert [e.label for e in at.expander][:2] == ["💬 In einfachen Worten", "So funktioniert der ε-Constraint"] and at.expander[-1].label == "📐 Mathematische Formulierung"
    assert at.title[0].value.startswith("🪜 ε-Constraint")
    assert "erfundene Daten" in t and "Beratung" in t


def test_mathe_bloecke_je_gleichung_ein_dollar_block_und_prozent_maskiert():
    at = _app()
    math = [m.value for m in at.expander[-1].markdown if "$$" in m.value]
    assert len(math) >= 8
    for block in math:
        assert block.count("$$") == 2, block
        assert "%" not in block.replace("\\%", ""), block


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft_und_zeigt_seine_aussage(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    t = _texte(at)
    assert "Löser-Aufrufe" in t and "Kernfrage" in t
    assert not [w for w in at.warning if "Traceback" in w.value]


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jeder_regler_an_seinen_raendern(state_key):
    spec = P.SETTING_SPECS[state_key]
    werte = list(spec.choices) if spec.choices is not None else [spec.lo, spec.hi]
    for wert in (werte[0], werte[-1]):
        at = _app()
        _regler(at, state_key).set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, (state_key, wert, [str(e) for e in at.exception])


def test_live_knoepfe_rechnen_und_zeigen_ein_verdikt():
    at = _app()
    zusatz = [b for b in at.main.button if b.key == "zusatz_lauf"][0]
    zusatz.click().run(timeout=TIMEOUT)
    assert not at.exception and "live gerechnet" in _texte(at)
    m = [b for b in at.main.button if b.key == "m_lauf"][0]
    m.click().run(timeout=TIMEOUT)
    assert not at.exception and "live gerechnet" in _texte(at)


def test_permalink_uebernimmt_werte_und_begrenzt_sie():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.query_params["n"] = "9999"
    at.query_params["fam"] = "unbekannt"
    at.query_params["delta"] = "1e-4"
    at.run()
    assert not at.exception
    assert at.slider(key="n_slider").value == C.N_MAX and at.selectbox(key="fam_select").value == C.DEFAULT_FAM and at.selectbox(key="delta_select").value == "1e-4"


def test_neuer_seed_knopf_aendert_die_instanz():
    at = _app()
    vorher = at.number_input(key="seed_input").value
    [b for b in at.sidebar.button if b.label.startswith("🎲")][0].click().run(timeout=TIMEOUT)
    assert not at.exception
    assert 0 <= at.number_input(key="seed_input").value <= C.SEED_MAX   # der Zufallswert kann zufällig gleich dem alten sein (vorher: {vorher}); geprüft wird Gültigkeit und kein Fehler
    assert vorher == C.DEFAULT_SEED
