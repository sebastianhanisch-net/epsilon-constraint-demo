# ε-Constraint: Löser-Aufrufe und Fallen – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-epsilon-constraint-demo.streamlit.app/)**

Stück der Linie **mehrziel** in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Linie zeigt, wie man bei mehreren Zielen die ganze Menge der nicht dominierten Lösungen (die Front) findet. Diese Demo behandelt ein Verfahren dafür, den **ε-Constraint**, und zählt, wie viele Löser-Aufrufe er braucht. Die Zielkonflikt-Grundlagen stehen in den bereits veröffentlichten Demos `zwei-kriterien-demo`, `multicriteria-demo`, `lexikographisch-demo` und `ziel-lernen-demo`; weitere Stücke der Linie (`pareto-rucksack-demo`, `tschebyscheff-demo`, `exakt-gegen-evolution-demo`, `mehrere-ziele-demo`) sind nur dem Namen nach genannt.

Vehikel: ein biobjektiver 0/1-Rucksack. Sendungen mit Ladevolumen (ganze Zahlen 1 bis 20) kommen auf einen Lkw mit der halben Gesamtkapazität; Ziel 1 ist der Erlös, Ziel 2 der Pünktlichkeitsgewinn (ganze Zahlen 1 bis R), beide werden maximiert. **Alle Daten sind erfunden.** Die Demo ist eine Konzeptdemo, keine Beratung und keine Entscheidungsgrundlage.

## Warum dieses Problem

Wer zwei Ziele hat, bekommt keine einzige beste Lösung, sondern eine Front. Der ε-Constraint macht daraus eine Folge gewöhnlicher Optimierungsaufrufe: maximiere Ziel 1 unter der Bedingung, dass Ziel 2 mindestens ε beträgt, und setze ε danach neu. Die Kernfrage der Demo: **Wie viele Löser-Aufrufe braucht das je Frontpunkt, und in welchen Formen liefert er Falsches, ohne dass der Löser einen Fehler meldet?**

## Modell

Maximiere $z_1(x) = \sum p^1_j x_j$ und $z_2(x) = \sum p^2_j x_j$ über $x \in \{0,1\}^n$ mit $\sum w_j x_j \le C$, $C = \lfloor \sum w_j / 2 \rfloor$. Die Front $F$ ist die Menge der verschiedenen nicht dominierten Zielvektoren. Vier Formen des ε-Constraints, jeweils adaptiv ganzzahlig fortgesetzt ($\varepsilon \leftarrow z_2(\text{letzter Punkt}) + 1$, Ende beim ersten unzulässigen Aufruf):

* **einfach:** $\max z_1$ unter $z_2 \ge \varepsilon$; liefert, wenn der Löser den Optimalwert findet, nie einen strikt dominierten Punkt, aber bei Gleichstand in $z_1$ womöglich einen schwach effizienten (kleineres $z_2$).
* **lexikographisch:** zwei Aufrufe je ε (erst $z_1$, dann $z_2$ bei festem $z_1$), also $2|F| + 1$ Aufrufe.
* **Form M:** ein Aufruf mit $\max M z_1 + z_2$, $M = \sum p^2_j + 1$; hinreichend, Beweis im 📐-Expander der App; $|F| + 1$ Aufrufe.
* **Zusatzterm:** ein Aufruf mit $\max z_1 + (\delta/r)\, z_2$; $r$ ist die Summe aller $p^2_j$ oder die Spanne der Front in Ziel 2.

Die Zähleinheit ist **der Löser-Aufruf**. „Je Frontpunkt“ steht immer mit Zähler, Nenner und Verfahren: *gepoolt* = Summe der Aufrufe / Summe der Frontpunkte über alle Instanzen, *Instanz-Median* = Median der Verhältnisse Aufrufe / Frontpunkte je Instanz. Die Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

* **Wahrheit:** die Front kommt aus der dynamischen Programmierung (Nemhauser–Ullmann); für n ≤ 20 stimmt sie mit der Aufzählung aller Teilmengen überein (Test).
* **Löser:** HiGHS über `scipy.optimize.milp` mit `mip_rel_gap = 0`; „Status optimal“ gilt nicht als Beweis, jeder Aufruf geht durch einen Prüfer (Status, Binärität, Kapazität, Rückrechnung des Zielvektors, ε, exakter Zielwert gegen die Front in Brüchen). CP-SAT (OR-Tools, nur in Tests und im Messskript) ist das zweite Verfahren.
* **Messreihen** (`tools/eps_make_tables.py`, Ergebnis `daten/eps_tabellen.json`): B1 9 Zellen × 6 Instanzen (Zufalls-Seeds 0 bis 5), B2 Löser gegen Löser, B3 Zusatzterm und Toleranz, B4 Größe von M, B6 festes Raster (nur DP, kein Löser). Die Entscheidungskriterien K1 bis K8 stehen vor dem ersten Lauf im Kopf des Skripts.
* Löser-abhängige Größen (zusätzliche Punkte der einfachen Form, des Zusatzterms, bei großem M) hängen an der Gleichstandswahl des Lösers und stehen als eingefrorene Messung; die Tests prüfen daran nur Bänder und Eigenschaften, nie Zeit oder Bitgleichheit eines Löserlaufs.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen: Löser HiGHS (scipy 1.18.1), erfundene Instanzen mit dem Erzeuger dieser Demo, `tests/test_claims.py` prüft jede Zahl gegen die eingefrorene Messdatei; die Löserläufe selbst rechnet `tools/eps_make_tables.py --check --solver` nach.

| Frage | Befund |
|---|---|
| Aufrufe je Frontpunkt, 54 Instanzen (9 Zellen × 6; Σ\|F\| = 1156), gepoolt / Instanz-Median | Form M 1,047 / 1,074; lexikographisch 2,047 / 2,074; Zusatzterm 1,048 / 1,074; einfach 1,120 / 1,167. Form M braucht in jeder der 54 Instanzen genau \|F\| + 1, die lexikographische genau 2\|F\| + 1. |
| Ohne die Gegenprobe (positiv korreliert), 48 Instanzen | M 1,042 / 1,067; lexikographisch 2,042 / 2,067; einfach 1,117 / 1,131 |
| Einfache Form: Punkte außerhalb der Front | 85 Punkte in 30 von 54 Instanzen, alle schwach effizient (0 strikt dominiert), kein Frontpunkt fehlt; nach dem Filtern auf nicht dominierte Punkte war die Front in allen Läufen vollständig. Aufrufe − \|F\| je Instanz: Mittel 2,6, Median 2, Maximum 9. |
| … und der Wertebereich? | R = 10: 19 von 24 Instanzen betroffen (Zellen unkorreliert und negativ); R = 100: 11 von 30 (darunter 6 Instanzen der Gegenprobe ohne Treffer). Der Unterschied ist mit der Familie vermischt; Gleichstände sind als Mechanismus plausibel, aber nicht gezählt. Nur diese beiden Stichproben; keine Aussage für andere R. |
| Hängt das am Löser? (Zelle negativ, R = 100, n = 20; HiGHS `random_seed` 0 bis 4) | 7, 7, 7, 7 und 8 Punkte außerhalb; CP-SAT (1 Worker) einfach 7, lexikographisch 0. In zwei weiteren Zellen (unkorreliert R = 10, n = 30: CP-SAT 12 gegen 0; negativ R = 10, n = 30: 28 gegen 0) ebenso. Fehlende oder strikt dominierte Punkte: nie. |
| Zusatzterm in der Hauptreihe (δ = 10⁻³, r = Σp², Standardtoleranz) | 1 zusätzlicher Punkt in 1 von 54 Instanzen |
| Zusatzterm und Toleranz (Zelle negativ, R = 100, n = 30, Instanzen 0 bis 5) | Regel „zusätzliche Punkte in mindestens einer Instanz ⇔ e = δ/r unter `mip_feasibility_tolerance`“ stimmt in 9 von 9 Konfigurationen (und in 3 von 3 an den Instanzen 6 bis 11), z. B. e = 7,2·10⁻⁸ bei Toleranz 10⁻⁶: 6 zusätzliche Punkte in 4 von 6 Instanzen; dieselbe Konfiguration mit Toleranz 10⁻⁹: 0. Deutung aus der Messung, der Löserquelltext wurde nicht gelesen. |
| Erklärt die absolute Lückentoleranz die Zusatzpunkte? | Nein: `mip_abs_gap = 0` ändert nichts (1 gegen 1 Punkt). Die Wirkungsprobe `mip_abs_gap = 10` stört dagegen: 24 Zusatzpunkte und 46 fehlende Frontpunkte, die einzigen fehlenden Frontpunkte der ganzen Messung. |
| Form M mit sehr großem M (Zelle negativ, R = 100, n = 30, 6 Instanzen) | Zusatzpunkte bei M = 10¹⁰ (2 Punkte in 1 Instanz), 10¹² (1 in 1) und 10¹³ (7 in 5), bei Σp² + 1, 10⁶, 10⁹ und 10¹¹ keine; also nicht monoton. Kleinstes M·Σp¹ mit Fehler: 1,5·10¹³, rund 590-mal unter 2⁵³: die Doppelgenauigkeit erklärt die Fälle darunter nicht. |
| Festes ε-Raster, Schrittweite 1 (nur DP; Zähler Spanne + 1, Nenner \|F\|, Median der Instanz-Verhältnisse, 10 Instanzen je Zelle) | negativ R = 10: 2,0 (n = 20) und 1,8 (n = 30); negativ R = 100: 9,3 und 7,3; unkorreliert R = 1000: 156,7 und 142,8 Aufrufe je Frontpunkt. Adaptiv (Form M) braucht in jeder Instanz (\|F\| + 1)/\|F\| Aufrufe je Frontpunkt, also in den Instanzen dieser Zellen (\|F\| von 4 bis 161) etwa 1,01 bis 1,25; ein einzelner Zellenwert ist das nicht. |
| Raster mit Schrittweite > 1 | findet nicht garantiert die ganze Front; mittlerer gefundener Anteil bei Schrittweite 5: 0,37 (negativ R = 10, n = 30), 0,75 (negativ R = 100, n = 30), 0,996 (unkorreliert R = 1000, n = 30; also nicht 1: in 1 von 10 Instanzen fehlt ein Punkt) |
| DP gegen ε-Schleife (Wanduhr, belasteter Rechner, nur Größenordnung) | In allen 54 Instanzen (n = 20 und 30) war die DP schneller als die ε-Schleife der Form M und als alle vier Formen zusammen. Keine Aussage über größere n und keine über die Evolution. |

## Befunde und Korrekturen

Die Vormessung (PLAN-02, anderer Erzeuger und andere Zufallsfolge) und diese Demo (eigener Erzeuger `eps_scenario.py`, eigene DP-Kopie) rechnen auf **verschiedenen Instanzen**; die Zahlen der Vormessung waren Erwartungen, keine Vorgaben. Abweichungen:

* **Einfache Form:** Vormessung gepoolt 1,157, hier 1,120; Punkte außerhalb 122 in 39 von 54 Instanzen, hier 85 in 30. Die Aussage „kommt vor und hängt am Löser“ bleibt; das Ausmaß ist instanz- und löserabhängig.
* **Form M und lexikographisch:** wie erwartet (1,048 und 2,048 gegen 1,047 und 2,047); es sind Konstruktionsgrößen.
* **Zusatzterm in der Hauptreihe:** Vormessung 2 Instanzen mit zusätzlichen Punkten, hier 1.
* **Raster (B6):** Vormessung 2,22 / 2,36 (unkorreliert R = 10), 16,25 / 14,90 (R = 100), 145,77 / 114,93 (R = 1000), 2,22 / 2,11, 10,54 / 9,29, 90,64 / 60,99 (negativ); hier 2,6 / 2,2, 15,9 / 12,4, 156,7 / 142,8, 2,0 / 1,8, 9,3 / 7,3, 79,65 / 80,02. Gleiche Größenordnung, andere Instanzen.
* **Große M:** die Vormessung sah Zusatzpunkte ab M = 10¹¹; hier erscheinen sie schon bei 10¹⁰ in einer Instanz, fehlen bei 10¹¹ und treten bei 10¹³ in 5 von 6 Instanzen auf. Die Aussage lautet deshalb nicht „ab M = …“, sondern „bei sehr großem M kommt es vor, nicht monoton“.
* **`mip_abs_gap`:** Die Hypothese „die absolute Lückentoleranz erklärt die Zusatzpunkte“ wurde geprüft und verworfen (siehe Befund). Die Wirkungsprobe `mip_abs_gap = 10` stört den Zusatzterm; die Form M mit der Standard-Wahl M = Σp² + 1 blieb in der Probe an einer Instanz unberührt (kein Aufruf auffällig; ein Einzeltest, kein Beleg für andere Instanzen).
* **Preset-Ort:** Der Bauauftrag nennt die Presets „Hauptfläche“, das Gerüst und DEMO-PLAYBOOK §2 die Seitenleiste; gebaut ist die Seitenleiste.

## Ehrliche Grenzen

* Eine Familie von Instanzen (0/1-Rucksack, zwei Ziele, ganze Zahlen), n bis 30 gemessen (n bis 24 als Regler, n = 30 nur in den eingefrorenen Messreihen und in den zwei Live-Knöpfen der Messzelle); keine Aussage für mehr als zwei Ziele, andere Problemarten oder andere Löser außer CP-SAT als Gegenprobe.
* Der Zusammenhang zwischen e und der Toleranz ist eine Deutung aus Messungen, nicht aus dem Löserquelltext; die Ursache der Zusatzpunkte bei sehr großem M ist nicht isoliert.
* Löserläufe können sich zwischen Windows und Linux, zwischen Löserversionen und Einstellungen bei Gleichständen unterscheiden; die Tests prüfen darum Bänder und Eigenschaften.
* Zeiten sind Wanduhr auf einem belasteten Entwicklungsrechner, nie in einem Test; in der Streamlit Cloud nicht gemessen.
* Nicht geprüft: Verhalten in der Cloud, echte Klicks im Browser (nur AppTest), Zusatzterm bei R = 1000.
* Die Status-4-Falle (schlecht skalierte Zeile in der Tschebyscheff-Form) gehört zu einem anderen Stück der Linie; in den ε-Formen trat kein Statusfehler auf.

## Verifikation

Die Suite umfasst 167 Tests.

* **Kern:** Handbeispiel (8 Sendungen, Kapazität 19, 132 zulässige Teilmengen, Front (10, 30), (14, 29), (18, 27), (19, 22)) von Hand gerechnet; Brute-Force-Löser nach der Definition; Front dreifach (Definition, DP, Aufzählung); M\* = 22 von Hand, M = 23 genügt; Aufrufzahlen 5 (Form M), 9 (lexikographisch); Randfälle (n = 1, Kapazität 0, alle Werte gleich, Front mit einem Punkt, Endlosschleife per `max_punkte`).
* **Orakel:** `tests/test_oracle_epsilon_constraint.py`: 24 kleine Instanzen, alle vier Formen mit HiGHS gegen die Front nach Definition, Aufrufzahlen als Konstruktion, CP-SAT als dritter Weg (übersprungen, wenn OR-Tools fehlt).
* **Löser-Hülle und Prüfer:** absichtlich eingebaute Fehler (Status 4, Kapazität verletzt, Zielwert unter dem Optimum, falscher Zielvektor, ε verletzt, nicht binär, falsches „unzulässig“) werden gefunden; Wirkungsprobe zeigt, dass durchgereichte Optionen den Löser erreichen.
* **Raster:** Orakel auf der Front gegen ein Brute-Force-Raster nach Definition und gegen echte Löserläufe.
* **Aussagen:** `tests/test_claims.py` rechnet jede Zahl dieses README und der App aus `daten/eps_tabellen.json` neu; `tools/eps_make_tables.py --check` rechnet den Löser-freien Teil (DP, Raster, |F|) exakt neu, mit `--solver` auch die Löser-Teile (Konstruktion exakt, Zusatzpunkte als Band).
* **Verdikte:** reine Funktionen, jeder Zweig an von Hand gesetzten Werten (`tests/test_verdicts.py`); Presets zeigen, was ihr Name sagt (`tests/test_presets.py`).
* **Oberfläche:** AppTest für Standardlauf, jedes Preset, jeden Regler an den Rändern, die Live-Knöpfe, Permalink; Layout (Schnellstart in der Seitenleiste, fester Kopf, Hervorhebung des aktiven Presets) und Footer.
* **Eigenständigkeit:** `eps_rng.py` ist eine Kopie der Vorlage SplitMix64 (Kopier-Test mit gespeichertem Hash); kein Import aus anderen Demos.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App (Gerüst nach DEMO-PLAYBOOK §2) |
| `daten/eps_tabellen.json` | eingefrorene Messreihen B1 bis B6 (Erzeuger `tools/eps_make_tables.py`) |
| `eps_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `eps_evaluation.py` | Kennzahlen, Verdikte als reine Funktionen, Auswertung der eingefrorenen Daten |
| `eps_kern.py` | Kern: Front (DP, Aufzählung), vier ε-Formen, Aufrufzählung, Klassifikation |
| `eps_layout.py` | Fester Kopf (Stylesheet) |
| `eps_presets.py` | Permalink, Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `eps_raster.py` | festes ε-Raster: Aufrufzahl, Orakel auf der Front, Löserlauf |
| `eps_rng.py` | SplitMix64 (Kopie der Vorlage) |
| `eps_scenario.py` | Instanzerzeuger (Sendungen, drei Familien) |
| `eps_solver.py` | scipy-`milp`-Hülle (HiGHS) und Prüfer je Aufruf |
| `eps_texte.py` | statische Erklärtexte der App (ohne Messzahlen) |
| `eps_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `requirements-dev.txt` | Laufzeit plus pytest und OR-Tools (nur Tests) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tools/eps_make_tables.py` | Messreihen erzeugen, zusammenführen, prüfen |
| `tests/` | Mini-Instanz und Brute-Force-Löser, Orakel, Löser-Hülle, Raster, Randfälle, Verdikte, Aussagen, Presets, Layout, AppTest, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* Drei oder mehr Ziele (eigenes Stück der Linie), die Tschebyscheff-Skalarisierung und der Vergleich mit Evolutionsverfahren (andere Stücke der Linie).
* Weitere Löser und Löserversionen; AUGMECON2 mit Schlupfvariablen und Raster-Umgehung nur als Literaturverweis (die adaptive ganzzahlige Fortsetzung ist hier die einfache Variante).
* Regler für R = 1000 und n = 30: nur als eingefrorene Messung, damit die Live-Läufe in wenigen Sekunden bleiben.

## Quellen

Aus der Literatur, nur Zusammenfassung oder Sekundärquelle gelesen (vor Veröffentlichung am Original zu prüfen): Haimes, Lasdon, Wismer (1971), IEEE Trans. SMC 1, 296–297; Laumanns, Thiele, Zitzler (2005), Dagstuhl Seminar Proceedings 04461; Mavrotas (2009), Appl. Math. Comput. 213; Mavrotas, Florios (2013), Appl. Math. Comput. 219; Ehrgott, Ruzika (2008), JOTA 138, 375–396; Kirlik, Sayın (2014), EJOR 232, 479–488. Alle Zahlen dieser README sind eigene Messungen.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
