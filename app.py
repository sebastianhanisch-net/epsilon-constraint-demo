"""ε-Constraint: Löser-Aufrufe und Fallen - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Biobjektiver 0/1-Rucksack (Sendungen auf einem Lkw, erfundene Daten): der ε-Constraint in vier Formen, gezählt in Löser-Aufrufen, mit zwei Fallen (Zusatzterm und
Toleranz, großes M) und den Kosten eines festen ε-Rasters. Aufbau nach DEMO-PLAYBOOK §2; teure Messreihen sind eingefroren (daten/eps_tabellen.json,
Erzeuger tools/eps_make_tables.py), live rechnen nur die Experimente 1, 3 und 5 (3 und 5 erst auf Knopfdruck).

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import eps_constants as C
import eps_evaluation as ev
import eps_kern as K
import eps_raster as R
import eps_scenario as S
import eps_texte as T
from eps_evaluation import Settings
from eps_layout import dunkles_design, kopf_css
from eps_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from eps_visualization import build_aufrufe, build_front, build_je_punkt, build_m, build_raster, build_zeiten, build_zusatz

st.set_page_config(page_title="ε-Constraint – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _formen(fam, R_, n, seed):
    return ev.rechne_formen(fam, R_, n, seed)


@st.cache_data(show_spinner=False)
def _front(fam, R_, n, seed):
    return tuple(K.front_dp(S.make_instance(fam, R_, n, seed)))


@st.cache_data(show_spinner=False)
def _zusatz(settings):
    return ev.rechne_zusatz(settings)


@st.cache_data(show_spinner=False)
def _m(settings):
    return ev.rechne_m(settings)


def tabelle(zeilen):
    st.dataframe(zeilen, hide_index=True, width="stretch")


def melde(art_text):
    kind, text = art_text
    getattr(st, kind)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in eps_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🪜 ε-Constraint: Löser-Aufrufe und Fallen")
st.markdown(T.EINLEITUNG)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/epsilon-constraint-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Ein Lkw soll Sendungen laden, und jede Beladung bringt Erlös und Pünktlichkeit. Statt beide Ziele zu einer Punktzahl zu verrechnen, legt der ε-Constraint für die Pünktlichkeit eine Latte fest (mindestens so pünktlich) und sucht darüber den größten Erlös. Dann wird die Latte angehoben, und die nächste Frage liefert den nächsten guten Kompromiss. Jede Frage ist ein Aufruf eines Rechenprogramms, des Lösers. Die Demo zählt diese Aufrufe und zeigt, wo der Löser ohne Fehlermeldung Punkte liefert, die keine guten Kompromisse sind: bei Gleichstand im Erlös, bei einem zu kleinen Aufschlag auf die Pünktlichkeit und bei einem sehr großen Faktor. Alle Daten sind erfunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/epsilon-constraint-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert der ε-Constraint", expanded=True):
    st.markdown(T.SO_FUNKTIONIERT)
    st.markdown(T.BEGRIFFE)

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Instanz (Experimente 1, 2 und 4)**")
    fam = st.selectbox("Familie der Zielwerte", C.FAMILIEN, key="fam_select", format_func=lambda f: S.NAMEN[f],
                       help="Wie Erlös und Pünktlichkeitsgewinn zusammenhängen. „Gegenläufig“: wer viel Erlös bringt, ist selten pünktlich. Die positiv korrelierte Familie ist nur die Gegenprobe: ihre Front ist sehr kurz.")
    n = st.slider("Sendungen n", *bounds("n_slider"), key="n_slider", help="Zahl der Sendungen. Mehr Sendungen bedeuten eine längere Front und mehr Löser-Aufrufe (in den Tests wird bis n = 20 gegen die Aufzählung aller Teilmengen geprüft).")
    R_ = st.select_slider("Wertebereich R der Ziele", C.R_WERTE, key="r_select", help="Erlös und Pünktlichkeitsgewinn je Sendung sind ganze Zahlen von 1 bis R.")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed)
    st.markdown("**Messreihe (Experimente 3 und 5)**")
    zi = st.slider("Instanz der Messreihe", *bounds("zi_slider"), key="zi_slider",
                   help="Eine der 6 festen Instanzen der Zelle „negativ korreliert, R = 100, n = 30“, an der die Fallen gemessen sind (Zufalls-Seeds 0 bis 5).")

# ---------------------------------------------------------------------------------------------------------------------------------------
# Ergebnis = Experiment 1: eine Instanz, vier Formen (live)
# ---------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis: eine Instanz, vier Formen des ε-Constraints")
st.caption(f"Instanz: {S.NAMEN[fam]}, n = {n} Sendungen, Ziele 1 bis {R_}, Zufalls-Seed {seed}. Die Front kommt aus der dynamischen Programmierung (in den Tests und beim Erzeugen der Messreihen bei n ≤ 20 zusätzlich gegen die Aufzählung aller Teilmengen geprüft), die vier Formen rechnen mit HiGHS.")
with st.spinner(f"Vier ε-Formen mit HiGHS rechnen (je nach Größe der Front einige Sekunden; gemessen bis 6 s bei n = 24, R = 100, Entwicklungsrechner) ..."):
    erg = _formen(fam, int(R_), int(n), int(seed))
F = erg["F"]
P = len(F)
formen = erg["formen"]

kopf = st.columns(5)
kopf[0].metric("Frontpunkte |F|", P, delta="Wahrheit: DP", delta_color="off")
for spalte, form in zip(kopf[1:], K.FORMEN):
    # Delta immer als „mein Wert minus Referenz“ (Referenz: |F| + 1); die Farbe regelt delta_color="inverse".
    spalte.metric(f"Aufrufe: {K.FORMEN_NAMEN[form].split(' (')[0]}", formen[form]["aufrufe"], delta=f"{formen[form]['aufrufe'] - (P + 1):+d} gegen |F| + 1", delta_color="inverse")

links, rechts = st.columns(2)
with links:
    st.plotly_chart(build_front(list(F), formen), width="stretch", key="front_chart")
    st.caption("Grün: die exakte Front (Maximierung, rechts oben ist besser). Orange Rauten: Punkte, die eine Form außerdem zurückgab, obwohl sie nicht auf der Front liegen.")
with rechts:
    st.plotly_chart(build_aufrufe(P, formen), width="stretch", key="aufrufe_chart")
    st.caption("Löser-Aufrufe je Form (Zähleinheit); die gestrichelten Linien sind |F| + 1 und 2|F| + 1.")

tabelle([{
    "Form": K.FORMEN_NAMEN[f], "Löser-Aufrufe": formen[f]["aufrufe"], "Zurückgegebene Punkte (verschieden)": len(formen[f]["punkte"]),
    "davon auf der Front": formen[f]["auf_front"], "davon nicht auf der Front": formen[f]["schwach"] + formen[f]["strikt"],
    "davon strikt dominiert": formen[f]["strikt"], "Front nach Filtern vollständig": "ja" if formen[f]["front_vollstaendig"] else "nein",
} for f in K.FORMEN])
st.caption("„Nicht auf der Front“ heißt hier fast immer „schwach effizient“: gleicher Erlös wie ein Frontpunkt, aber kleinerer Pünktlichkeitsgewinn. Spalte „davon strikt dominiert“: der Beweis in 📐 sagt, dass die einfache Form, wenn der Löser den Optimalwert findet, nie einen solchen Punkt liefert.")

st.markdown("## ❓ Kernfrage: Wie viele Löser-Aufrufe braucht der ε-Constraint je Frontpunkt, und wann liefert er Falsches?")
melde(ev.verdict_formen(P, formen))
daten = ev.lade_daten()
g_alle, g_ohne = ev.b1_gesamt(daten), ev.b1_gesamt(daten, ohne_pos=True)
melde(ev.verdict_je_punkt(g_alle, g_ohne))

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 2: Aufrufe je Frontpunkt (eingefroren)
# ---------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Aufrufe je Frontpunkt (eingefroren)")
st.caption(f"Messreihe `tools/eps_make_tables.py`: 9 Zellen × 6 Instanzen = {g_alle['instanzen']} Instanzen (Zufalls-Seeds 0 bis 5), n = 20 und 30, Löser HiGHS, adaptive ganzzahlige Fortsetzung. "
           "Beide Maße stehen nebeneinander, weil die Frontgrößen schief verteilt sind (Mittel "
           f"{ev.zahl(g_alle['F_mittel'], 1)}, Median {ev.zahl(g_alle['F_median'], 1)} Punkte): gepoolt zählt die große Front stärker, der Instanz-Median zählt jede Instanz gleich.")
zellen = ev.b1_zellen(daten)
tabelle([{
    "Zelle (6 Instanzen)": f"{S.NAMEN[z['fam']].split(' (')[0]}, R = {z['R']}, n = {z['n']}" + (" (Gegenprobe)" if z["fam"] == "pos" else ""), "|F| im Mittel": ev.zahl(z["F_mittel"], 1),
    **{f"{K.FORMEN_NAMEN[f].split(' (')[0]}: gepoolt / Instanz-Median": f"{ev.zahl(z[f]['gepoolt'])} / {ev.zahl(z[f]['median'])}" for f in ("einfach", "lex", "M", "zusatz")},
    "Instanzen mit Punkt außerhalb: einfach / Zusatzterm": f"{z['inst_aus_einfach']} / {z['inst_aus_zusatz']}",
} for z in zellen] + [{
    "Zelle (6 Instanzen)": f"**alle {g_alle['instanzen']}**", "|F| im Mittel": ev.zahl(g_alle["F_mittel"], 1),
    **{f"{K.FORMEN_NAMEN[f].split(' (')[0]}: gepoolt / Instanz-Median": f"{ev.zahl(g_alle[f]['gepoolt'], 3)} / {ev.zahl(g_alle[f]['median'])}" for f in ("einfach", "lex", "M", "zusatz")},
    "Instanzen mit Punkt außerhalb: einfach / Zusatzterm": f"{g_alle['einfach']['instanzen_aus']} / {g_alle['zusatz']['instanzen_aus']}",
}])
aus_e = g_alle["einfach"]
st.markdown(
    f"**Einfache Form:** {aus_e['punkte']} zurückgegebene Punkte, davon {aus_e['ausserhalb']} nicht auf der Front (alle schwach effizient, {aus_e['strikt']} strikt dominiert) in {aus_e['instanzen_aus']} von {g_alle['instanzen']} Instanzen; "
    f"„Aufrufe − |F|“ je Instanz im Mittel {ev.zahl(g_alle['einfach_aufrufe_minus_F']['mittel'], 1)}, im Median {ev.zahl(g_alle['einfach_aufrufe_minus_F']['median'], 0)}, im Maximum {g_alle['einfach_aufrufe_minus_F']['max']}. "
    f"Nach dem Filtern auf nicht dominierte Punkte war die Front in allen {g_alle['instanzen']} × 4 Läufen gleich der DP-Front."
)
alle_inst = [i for zz in daten["b1"]["zellen"] for i in zz["instanzen"]]
st.plotly_chart(build_je_punkt(alle_inst), width="stretch", key="je_punkt_chart")
st.caption("Jeder Punkt ist eine Instanz (54 insgesamt). Form M liegt in allen Instanzen auf |F| + 1, der Zusatzterm in 53 von 54 (eine Instanz darüber), die lexikographische Form auf 2|F| + 1, die einfache Form darüber, wo sie Punkte außerhalb der Front lieferte.")

st.markdown("**Zeit: DP gegen ε-Schleife (nur Größenordnung, nie im Test).**")
zeiten = ev.b1_zeiten(daten)
st.plotly_chart(build_zeiten(zeiten), width="stretch", key="zeiten_chart")
st.caption(
    f"Wanduhr auf einem belasteten Entwicklungsrechner, ein Lauf je Instanz (DP: bester von 3). Die DP war in {sum(z['dp_schneller_als_m'] for z in zeiten)} von {sum(z['k'] for z in zeiten)} Instanzen schneller als die ε-Schleife der Form M "
    f"und in {sum(z['dp_schneller_als_vier'] for z in zeiten)} von {sum(z['k'] for z in zeiten)} schneller als alle vier Formen zusammen. Das gilt für n = 20 und 30 in diesen Zellen; es ist keine Aussage über größere n oder über die Evolution."
)
st.markdown("**Löserabhängigkeit der einfachen Form.** Ob und wie viele Punkte außerhalb der Front entstehen, hängt von der Gleichstandswahl des Lösers ab:")
b2 = ev.b2_zeilen(daten)
tabelle([{"Löser": z["loeser"], "Einstellung": z["einstellung"], "Zelle": f"{z['fam']}, R = {z['R']}, n = {z['n']}", "Punkte außerhalb (Summe, 6 Instanzen)": z["ausserhalb"],
          "Instanzen mit mindestens einem": f"{z['instanzen_aus']} von {z['instanzen']}", "strikt dominiert": z["strikt"], "fehlende Frontpunkte": z["fehlend"]} for z in b2])
st.caption("HiGHS: Zufalls-Seed des Lösers (`random_seed`) 0 bis 4 verändert die Zahlen, nicht das Muster. CP-SAT (1 Worker): einfache Form und lexikographische Form (die lexikographische Form lieferte keinen Punkt außerhalb). Der Fehler liegt also nicht an HiGHS allein: er liegt an der Gleichstandswahl der einfachen Form.")

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 3: Falle Zusatzterm und Toleranz
# ---------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Falle Zusatzterm und Toleranz")
st.markdown(
    "Der Zusatzterm maximiert **Erlös + δ/r · Pünktlichkeit** in einem Aufruf; r ist die Normierung (Summe aller Pünktlichkeitsgewinne oder die Spanne der Front). "
    "Ein Pünktlichkeits-Schritt von 1 ist dem Löser also nur **e = δ/r** wert. War e kleiner als die Toleranz `mip_feasibility_tolerance` (1·10⁻⁶), gab HiGHS in der Messung teils Punkte außerhalb der Front zurück (nicht in jeder Instanz). "
    "Dass die Toleranz die Ursache ist, ist eine **Deutung aus der Messung**; der Löserquelltext wurde nicht gelesen. **Zusätzliche Punkte** außerhalb der Front sind etwas anderes als **fehlende Frontpunkte**: Letztere traten in keiner Messung auf, außer in der Wirkungsprobe."
)
e1, e2, e3 = st.columns(3)
delta = e1.selectbox("δ (Gewicht des Zusatzterms)", C.DELTA_WERTE, key="delta_select")
norm = e2.selectbox("Normierung r", C.NORM_WERTE, key="norm_select", format_func=lambda x: {"summe": "Summe aller Pünktlichkeitsgewinne", "spanne": "Spanne der Front in Ziel 2"}[x],
                    help="Die Spanne braucht in der Praxis zwei Vorlauf-Aufrufe; hier aus der exakten Front genommen und nicht mitgezählt.")
opt = e3.selectbox("Löser-Einstellung", C.OPT_WERTE, key="opt_select", format_func=lambda x: C.OPT_NAMEN[x],
                   help="Optionen, die scipy an HiGHS durchreicht. Die Wirkungsprobe (mip_abs_gap = 10) zeigt, dass eine durchgereichte Option den Löser erreicht: sie stört absichtlich die Ergebnisse.")
st_zus = Settings(zi=int(zi), delta=delta, norm=norm, opt=opt)  # nur die Felder, von denen der Lauf abhängt (Cache-Schlüssel)
gespeichert = ev.gespeicherter_zusatz(st_zus, daten)
lauf_key = (st_zus.zi, delta, norm, opt)
knopf = st.button("🧮 Diesen Lauf jetzt rechnen (Löser, einige Sekunden)", key="zusatz_lauf")
if knopf:
    with st.spinner("Zusatzterm-Form auf der Instanz der Messreihe (n = 30) rechnen, einige Sekunden ..."):
        st.session_state["zusatz_ergebnis"] = (lauf_key, _zusatz(st_zus))
live = st.session_state.get("zusatz_ergebnis")
if live and live[0] == lauf_key:
    z = live[1]
    herkunft = "live gerechnet"
elif gespeichert is not None:
    z = gespeichert
    herkunft = "gespeicherte Messung"
else:
    z = None
if z is None:
    st.info("Für diese Kombination liegt keine gespeicherte Messung vor; „Diesen Lauf jetzt rechnen“ rechnet sie live.")
else:
    melde(ev.verdict_zusatz(z["e"], ev.toleranz_von(opt), z["schwach"] + z["strikt"], z["fehlend"], z["aufrufe"], z["F"], herkunft))
zeilen3 = ev.b3_zeilen(daten, "erste")
stimmt, gesamt, ausnahmen = ev.b3_regel(zeilen3)
st.markdown(f"**Messreihe: Zelle negativ korreliert, R = 100, n = 30, Instanzen 0 bis 5** (6 Instanzen; `mip_abs_gap` wirkt nach dieser Messung nicht auf die Zusatzpunkte, siehe unten). e = δ/r im Mittel der 6 Instanzen.")
tabelle([{
    "Konfiguration": z["id"], "e im Mittel": ev.pot(z["e_mittel"]), "Toleranz": ev.pot(z["tol"], 0), "zusätzliche Punkte außerhalb": z["ausserhalb"],
    "Instanzen mit": f"{z['instanzen_aus']} von {z['k']}", "fehlende Frontpunkte": z["fehlend"], "Mehraufrufe gegen |F| + 1 (Summe)": z["mehraufrufe"],
} for z in zeilen3])
st.plotly_chart(build_zusatz(zeilen3), width="stretch", key="zusatz_chart")
st.caption(
    f"Die Regel „zusätzliche Punkte in mindestens einer Instanz ⇔ e < Toleranz“ stimmt in {stimmt} von {gesamt} Konfigurationen ohne die Wirkungsprobe (Konfigurationen, nicht unabhängige Messungen: mehrere teilen Instanzen)"
    + (f"; Ausnahme: {', '.join(ausnahmen)}." if ausnahmen else ".")
)
zeilen3b = ev.b3_zeilen(daten, "zweite")
if zeilen3b:
    st.markdown("**Weitere Instanzen 6 bis 11 derselben Zelle** (andere Stichprobe, getrennt von den 6 oben):")
    tabelle([{
        "Konfiguration": z["id"], "e im Mittel": ev.pot(z["e_mittel"]), "Toleranz": ev.pot(z["tol"], 0), "zusätzliche Punkte außerhalb": z["ausserhalb"],
        "Instanzen mit": f"{z['instanzen_aus']} von {z['k']}", "fehlende Frontpunkte": z["fehlend"],
    } for z in zeilen3b])
st.info("**Ehrlicher Negativbefund.** Die erste Deutung, die absolute Lückentoleranz (`mip_abs_gap`, 1·10⁻⁶) erkläre die falschen Punkte, hielt nicht: `mip_abs_gap = 0` ändert die Zahlen nicht (Zeilen mit „gap0“). "
        "Die Wirkungsprobe `mip_abs_gap = 10` stört dagegen die Ergebnisse (Zeile „gap10“): die Option erreicht den Löser, nur wirkt die kleine Lücke nicht als Ursache.")

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 4: Raster oder adaptiv?
# ---------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Festes ε-Raster oder adaptive Fortsetzung?")
st.markdown(
    "Ein **festes Raster** fragt ε = q₀, q₀ + s, q₀ + 2s, ... bis zum größten Pünktlichkeitsgewinn der Front und wartet nicht ab, was der Löser findet. "
    "Ein Raster-Aufruf liefert den Frontpunkt mit dem kleinsten Pünktlichkeitsgewinn ≥ ε. Die Zahl der Aufrufe ist ⌊Spanne/s⌋ + 1; bei Schrittweite 1 ist die Front vollständig, bei größerem s nur vielleicht. "
    "Hier wird das Raster auf der exakten Front nachgezählt (Orakel, kein Löserlauf); die Tests vergleichen es mit echten Löserläufen auf kleinen Instanzen."
)
s = st.slider("Schrittweite s des Rasters", *bounds("s_slider"), key="s_slider")
Fr = list(_front(fam, int(R_), int(n), int(seed)))
rz = ev.raster_zahlen(Fr, int(s))
r1, r2, r3 = st.columns(3)
r1.metric("Raster-Aufrufe", rz["aufrufe"], delta=f"{rz['aufrufe'] - rz['adaptiv']:+d} gegen adaptiv (Form M, {rz['adaptiv']})", delta_color="inverse")
r2.metric("Gefundene Frontpunkte", f"{rz['gefunden']} von {rz['P']}")
r3.metric("Aufrufe je Frontpunkt (Raster, Form M)", ev.zahl(rz["je_punkt"], 1), delta=f"adaptiv: {ev.zahl(rz['adaptiv_je_punkt'], 2)}", delta_color="off")
st.plotly_chart(build_raster(Fr, int(s), R.raster_gefunden(Fr, int(s))), width="stretch", key="raster_chart")
melde(ev.verdict_raster(rz, int(s)))
st.markdown("**Eingefroren: Aufrufe je Frontpunkt bei Schrittweite 1** (Zähler Spanne + 1, Nenner |F|, Verfahren Raster, Form M, ohne die 2 Randaufrufe; **Median der Instanz-Verhältnisse** je Zelle, 10 Instanzen je Zelle, DP-Front, kein Löser). "
            "Nicht in derselben Spalte wie die adaptiven Zahlen aus Experiment 2.")
b6 = ev.b6_zellen(daten)
tabelle([{
    "Zelle (10 Instanzen)": f"{S.NAMEN[z['fam']].split(' (')[0]}, R = {z['R']}, n = {z['n']}", "|F| im Mittel": ev.zahl(z["F_mittel"], 1), "Aufrufe je Punkt (Median)": ev.zahl(z["median"], 1),
    "kleinster bis größter Wert": f"{ev.zahl(z['min'], 1)} bis {ev.zahl(z['max'], 1)}", "Dichte |F| / (Spanne + 1) (Median)": ev.zahl(z["dichte_median"], 3),
    **{f"gefundener Anteil s = {sch}": ev.zahl(z[f"anteil_s{sch}"], 3) for sch in (2, 5, 10)},
} for z in b6])
st.caption("Eine Schrittweite, die immer genügt, gibt es nur bei 1 (die „größte vollständige Schrittweite“ ist nicht monoton und wird nicht berichtet). R = 1000 gibt es nur in dieser eingefrorenen Tabelle, nicht als Regler.")

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------
# Experiment 5: Skalierung von M und Löser-Hülle
# ---------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Skalierung von M und Prüfer für jeden Löser-Aufruf")
st.markdown(
    "Die Form M braucht ein **M**, das groß genug ist (M = Σ Pünktlichkeit + 1 genügt, siehe 📐). Wird M sehr groß, lieferte HiGHS in der Messung bei einzelnen Instanzen Punkte außerhalb der Front; die Ursache ist nicht isoliert. "
    "Gemessen wird wieder nur die Zelle negativ korreliert, R = 100, n = 30; Instanz wie in der Seitenleiste."
)
m_sel = st.select_slider("Gewicht M auf Ziel 1", C.M_WERTE, key="m_select", format_func=lambda x: "Σp2 + 1" if x == "summe" else x)
st_m = Settings(zi=int(zi), m=m_sel)
gesp_m = ev.gespeichertes_m(st_m, daten)
m_key = (st_m.zi, m_sel)
if st.button("🧮 Diesen Lauf jetzt rechnen (Löser, einige Sekunden)", key="m_lauf"):
    with st.spinner("Form M auf der Instanz der Messreihe (n = 30) rechnen, einige Sekunden ..."):
        st.session_state["m_ergebnis"] = (m_key, _m(st_m))
live_m = st.session_state.get("m_ergebnis")
zm, herkunft_m = (live_m[1], "live gerechnet") if (live_m and live_m[0] == m_key) else ((gesp_m, "gespeicherte Messung") if gesp_m else (None, ""))
if zm is None:
    st.info("Für diese Kombination liegt keine gespeicherte Messung vor; „Diesen Lauf jetzt rechnen“ rechnet sie live.")
else:
    M_eff = zm["M_eff"] if "M_eff" in zm else None
    melde(ev.verdict_m(M_eff, zm["summe_p1"], zm["schwach"] + zm["strikt"], zm["fehlend"], zm["aufrufe"], zm["F"], herkunft_m))
b4 = ev.b4_zeilen(daten)
st.plotly_chart(build_m(b4), width="stretch", key="m_chart")
tabelle([{
    "M": "Σp2 + 1" if z["M"] is None else ev.pot(z["M"], 0), "zusätzliche Punkte außerhalb (6 Instanzen)": z["ausserhalb"], "Instanzen mit": f"{z['instanzen_aus']} von {z['k']}",
    "fehlende Frontpunkte": z["fehlend"], "Mehraufrufe gegen |F| + 1": z["mehraufrufe"], "kleinstes M·Σp1 mit Fehler": "–" if z["kleinstes_m_mal_p1"] is None else ev.pot(z["kleinstes_m_mal_p1"]),
} for z in b4])
fehler_m = [z for z in b4 if z["ausserhalb"] > 0]
kleinstes = min(z["kleinstes_m_mal_p1"] for z in fehler_m)
st.caption(
    "Zusätzliche Punkte außerhalb der Front gab es bei M = " + ", ".join(ev.pot(z["M"], 0) + f" (in {z['instanzen_aus']} von {z['k']} Instanzen)" for z in fehler_m)
    + f"; bei den übrigen M der Reihe in keiner. Die Abhängigkeit von M ist also nicht monoton. Fehlende Frontpunkte gab es nie (Summe {sum(z['fehlend'] for z in b4)}). "
    f"Das kleinste M·Σp1 mit Fehler ist {ev.pot(kleinstes)}, das sind rund {ev.zahl(2.0 ** 53 / kleinstes, 0)}-mal weniger als 2^53 = {ev.pot(2.0 ** 53)}: "
    "die Doppelgenauigkeit erklärt die Fälle unterhalb nicht. Die Schwelle hängt an der Instanz und am Generator; die Ursache ist nicht isoliert."
)

st.markdown("**Prüfer für jeden Löser-Aufruf.** Jeder Aufruf der vier Formen oben wird unabhängig vom Löser geprüft: Status 0 oder 2, binär, Kapazität, Rückrechnung des Zielvektors, ε, und der Zielwert gegen die exakte Front (in Brüchen).")
auffaellig = [(f, nr, b) for f in K.FORMEN for nr, b in formen[f]["pruefer"]]
n_aufrufe = sum(formen[f]["aufrufe"] for f in K.FORMEN)
melde(ev.verdict_pruefer(n_aufrufe, auffaellig))
if auffaellig:
    tabelle([{"Form": K.FORMEN_NAMEN[f], "Aufruf Nr.": nr, "Befunde": "; ".join(b)} for f, nr, b in auffaellig])
st.caption("Ein Statuswert „optimal“ ist kein Beweis: der Prüfer rechnet den Zielwert des Aufrufs gegen die exakte Front nach. Die **Status-4-Falle** einer schlecht skalierten Zeile in der gewichteten Tschebyscheff-Form gehört nicht hierher, sondern zur Demo `tschebyscheff-demo` der Linie; in den ε-Formen trat kein Statusfehler auf.")

st.markdown("---")

# ---------------------------------------------------------------------------------------------------------------------------------------
# Grenzen
# ---------------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(T.GRENZEN_TABELLE)
st.markdown(T.BEKANNTE_PROBLEME)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/epsilon-constraint-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind $n$ Sendungen mit Ladevolumen, Erlös und Pünktlichkeitsgewinn (ganze Zahlen) und die Kapazität $C$. Gesucht ist die Front der Zielvektoren über allen zulässigen Ladungen $x$.

| Symbol | Bedeutung |
|---|---|
| $x_j \in \{0,1\}$ | Sendung $j$ wird geladen |
| $w_j$, $C$ | Ladevolumen (ganze Zahl 1 bis 20), Kapazität $C = \lfloor \tfrac12 \sum_j w_j \rfloor$ |
| $p^1_j$, $p^2_j$ | Erlös und Pünktlichkeitsgewinn der Sendung $j$ (ganze Zahlen 1 bis $R$) |
| $z_k(x)$ | $\sum_j p^k_j x_j$, Zielwert $k$ der Ladung $x$ |
| $F$, $P = \lvert F \rvert$ | Front (verschiedene nicht dominierte Zielvektoren), Zahl ihrer Punkte |
| $\varepsilon$ | Untergrenze für Ziel 2 im Aufruf |
| $M$, $\delta$, $r$ | Gewicht der Form M; Gewicht und Normierung des Zusatzterms |
| $s$ | Schrittweite des festen Rasters |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/epsilon-constraint-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown("**Modell.** Beide Ziele werden maximiert über den zulässigen Ladungen:")
    st.markdown(r"""
$$X = \Big\{ x \in \{0,1\}^n : \sum_{j} w_j x_j \le C \Big\}, \qquad z_k(x) = \sum_{j} p^k_j x_j \quad (k = 1, 2).$$
""")
    st.markdown("**Front.** Ein Vektor $z$ **dominiert** $z'$, wenn $z \\ge z'$ in beiden Zielen und $z \\ne z'$ gilt; die Front $F$ ist die Menge der verschiedenen nicht dominierten Zielvektoren:")
    st.markdown(r"""
$$F = \big\{ z(x) : x \in X,\ \nexists\, x' \in X \text{ mit } z(x') \ge z(x),\ z(x') \ne z(x) \big\}.$$
""")
    st.markdown("**ε-Constraint, einfach.** Für ε wird Ziel 1 unter einer Untergrenze für Ziel 2 maximiert:")
    st.markdown(r"""
$$\max\ z_1(x) \quad \text{u.\,d.\,N.} \quad x \in X,\ z_2(x) \ge \varepsilon.$$
""")
    st.markdown("**Adaptive Fortsetzung** (ganzzahlige Ziele): mit $\\varepsilon_0 = 0$ und dem Punkt $q_k$ des Aufrufs $k$ gilt")
    st.markdown(r"""
$$\varepsilon_{k+1} = q_{k,2} + 1.$$
""")
    st.markdown("Das Verfahren endet beim ersten unzulässigen Aufruf. Die einfache Form liefert, wenn der Löser den Optimalwert findet, **nie einen strikt dominierten Punkt**: ein Punkt $z(x')$ mit $z(x') > z(x)$ in beiden Zielen wäre für dasselbe ε zulässig und besser in Ziel 1, im Widerspruch zur Optimalität. "
                "Schwach effiziente Punkte (gleiches $z_1$, kleineres $z_2$) kann sie liefern.")
    st.markdown("**Lexikographisch** (zwei Aufrufe je ε): nach dem ersten Aufruf mit Wert $v$ wird bei festem $z_1 \\ge v$ das Ziel 2 maximiert:")
    st.markdown(r"""
$$\max\ z_2(x) \quad \text{u.\,d.\,N.} \quad x \in X,\ z_2(x) \ge \varepsilon,\ z_1(x) \ge v.$$
""")
    st.markdown("**Form M** (ein Aufruf):")
    st.markdown(r"""
$$\max\ M\, z_1(x) + z_2(x) \quad \text{u.\,d.\,N.} \quad x \in X,\ z_2(x) \ge \varepsilon.$$
""")
    st.markdown("Sie wählt dieselben Punkte wie die lexikographische Form, wenn $M$ größer ist als jedes Verhältnis $(u_2 - v_2)/(v_1 - u_1)$ über Paare $u, v$ zulässiger Vektoren mit $u_1 < v_1$. "
                "$M = \\sum_j p^2_j + 1$ genügt: es gilt $u_2 - v_2 \\le \\sum_j p^2_j$ und $v_1 - u_1 \\ge 1$ (ganzzahlige Ziele).")
    st.markdown("**Zusatzterm** (ein Aufruf, Mavrotas-artig; ohne Schlupfvariablen und ohne Raster):")
    st.markdown(r"""
$$\max\ z_1(x) + \frac{\delta}{r}\, z_2(x) \quad \text{u.\,d.\,N.} \quad x \in X,\ z_2(x) \ge \varepsilon.$$
""")
    st.markdown("Zwei Ladungen mit gleichem $z_1$ unterscheiden sich im Zielwert um genau $\\tfrac{\\delta}{r}$ je Schritt in $z_2$. Ist dieser Wert $e = \\delta / r$ kleiner als die Toleranz des Lösers, ist der Unterschied nach der Deutung aus der Messung nicht mehr sicher aufgelöst.")
    st.markdown("**Zählung.** Mit $P = \\lvert F \\rvert$ Frontpunkten und $a$ zurückgegebenen Punkten außerhalb der Front: Form M $P + 1$, lexikographisch $2P + 1$, einfach und Zusatzterm $P + a + 1$ Löser-Aufrufe.")
    st.markdown("**Festes Raster.** Mit den Pünktlichkeitswerten $b_1 < \\dots < b_P$ der Front und Schrittweite $s$:")
    st.markdown(r"""
$$\varepsilon_i = b_1 + i\,s,\quad i = 0, \dots, \Big\lfloor \tfrac{b_P - b_1}{s} \Big\rfloor, \qquad \text{Aufrufe} = \Big\lfloor \tfrac{b_P - b_1}{s} \Big\rfloor + 1.$$
""")
    st.markdown("Ein Aufruf mit $\\varepsilon$ liefert den Frontpunkt mit dem kleinsten $z_2 \\ge \\varepsilon$; der Punkt $j$ wird genau dann gefunden, wenn ein $\\varepsilon_i$ in $(b_{j-1}, b_j]$ liegt. Bei $s = 1$ sind das alle.")
    st.markdown("**Literatur** (Lesestufe: nur Zusammenfassung oder Sekundärquelle gelesen, vor Veröffentlichung am Original zu prüfen): Haimes, Lasdon, Wismer (1971), IEEE Trans. SMC 1, 296–297 (ε-Constraint); "
                "Laumanns, Thiele, Zitzler (2005), Dagstuhl Seminar Proceedings 04461 (adaptive Fassung); Mavrotas (2009), Appl. Math. Comput. 213 (augmentierte Fassung); "
                "Mavrotas, Florios (2013), Appl. Math. Comput. 219 (AUGMECON2); Ehrgott, Ruzika (2008), JOTA 138, 375–396; Kirlik, Sayın (2014), EJOR 232, 479–488. "
                "Dass der adaptive Schritt bei ganzzahligen Zielen dem Umgehungskoeffizienten von AUGMECON2 mit Schrittweite 1 entspricht, ist eine eigene Ableitung. Alle Zahlen dieser Seite sind eigene Messungen.")

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)

sync_query_params({"fam_select": fam, "n_slider": int(n), "r_select": int(R_), "seed_input": int(seed), "delta_select": delta, "norm_select": norm, "opt_select": opt,
                   "zi_slider": int(zi), "s_slider": int(s), "m_select": m_sel})
