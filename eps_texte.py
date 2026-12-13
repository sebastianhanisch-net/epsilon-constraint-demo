"""Feste Texte der App (ohne Messzahlen: jede Zahl, die ein Befund ist, wird in app.py aus der Rechnung oder den eingefrorenen Tabellen gebildet)."""

EINLEITUNG = """
Ein Lkw soll Sendungen laden. Jede Sendung hat ein Ladevolumen, bringt einen **Erlös** (Ziel 1) und einen **Pünktlichkeitsgewinn** (Ziel 2); beide Ziele sollen groß sein, und beide
Zahlen sind **erfunden**. Es gibt keine beste Ladung, sondern die **Front** (Pareto-Front): alle Ladungen, zu denen es keine andere gibt, die in keinem Ziel schlechter und in einem besser ist. Der **ε-Constraint**
findet sie, indem er ein Ziel maximiert und für das andere eine Untergrenze ε setzt, mit **einem Aufruf des Lösers** je ε (die lexikographische Form braucht zwei). Diese Demo **zählt die Löser-Aufrufe** je Variante,
zeigt zwei **Fallen**, bei denen der Löser in der Messung Punkte außerhalb der Front lieferte (Zusatzterm bei kleinem δ/r, Form M bei sehr großem M), und was ein **festes ε-Raster** kostet. Zum Einstieg gibt es den Expander **💬 In einfachen Worten** (ohne Fachwörter). Unten: die Experimente, **🚧 Wo die Annahmen enden** und
der Expander **📐 Mathematische Formulierung**. Anwendungsbeispiel: welche Ladungen eines Lkw sind bei Erlös und Pünktlichkeit zugleich sinnvoll, ohne dass jemand die beiden Ziele
gegeneinander gewichten muss. Kein Beratungsangebot.
"""

SO_FUNKTIONIERT = """
1. **Ein Ziel wird zur Nebenbedingung.** Maximiere den Erlös unter der Bedingung „Pünktlichkeitsgewinn ≥ ε“. Mit ε = 0 liefert der erste Aufruf eine Ladung mit dem größten Erlös (bei Form M und lexikographisch der erste Frontpunkt, bei der einfachen Form bei Gleichstand eventuell ein schwach effizienter Punkt).
2. **ε wandert adaptiv.** Bei ganzzahligen Zielen setzt man ε auf den Pünktlichkeitsgewinn des letzten Punktes **plus 1** und ruft den Löser wieder auf, bis er „unzulässig“ meldet. Dieser letzte Aufruf zählt mit.
3. **Vier Formen des Aufrufs** (gleiche Schleife, andere Zielfunktion): die **einfache** Form maximiert nur den Erlös. Die **lexikographische** Form maximiert danach bei festem Erlös den Pünktlichkeitsgewinn (zwei Aufrufe je Punkt).
   Die **Form M** maximiert in **einem** Aufruf M·Erlös + Pünktlichkeit mit einem großen M. Der **Zusatzterm** (Mavrotas-artig, in einem Aufruf) maximiert Erlös + δ/r·Pünktlichkeit mit einem kleinen δ.
4. **Warum nicht immer die einfache Form?** Bei gleichem Erlös kann der Löser eine Ladung mit **kleinerem** Pünktlichkeitsgewinn zurückgeben. Dieser Punkt ist **schwach effizient**: er ist dominiert (ein Frontpunkt hat denselben Erlös und mehr Pünktlichkeit),
   aber nie in **beiden** Zielen schlechter. Die anderen drei Formen sollen das vermeiden; die zwei schnellen unter ihnen verlassen sich darauf, dass der Löser die kleine Zusatzgröße berücksichtigt, und lieferten in der Messung unter bestimmten Bedingungen trotzdem Punkte außerhalb der Front (Experimente 3 und 5).
5. **Was gezählt wird.** Zähleinheit ist der **Löser-Aufruf**. Daneben stehen getrennt die Skalarisierungen (verschiedene ε), die Punkte der Front und Sekunden. „Aufrufe je Frontpunkt“ steht nie ohne Zähler, Nenner, Verfahren und Maß:
   **gepoolt** heißt Summe der Aufrufe geteilt durch Summe der Frontpunkte, **Instanz-Median** heißt Median der Verhältnisse Aufrufe ÷ |F| je Instanz.

| Form | Skalarisierungen (ε-Werte) | Löser-Aufrufe (adaptiv, ganzzahlig) | Bemerkung |
|---|---|---|---|
| Form M | P + 1 | **P + 1** | ein Aufruf je Skalarisierung |
| lexikographisch | P + 1 | **2P + 1** | zwei Aufrufe je zulässiges ε, der abschließende unzulässige Aufruf nur einer |
| einfach | P + a + 1 | **P + a + 1** | a = Punkte außerhalb der Front (Gleichstandswahl des Lösers) |
| Zusatzterm | P + a + 1 | **P + a + 1** | a > 0 trat in den Messungen (HiGHS) nur auf, wenn δ/r unter der Toleranz lag |
| festes ε-Raster, Schrittweite s, Form M | ⌊Spanne/s⌋ + 1 | ⌊Spanne/s⌋ + 1 | ohne die 2 Randaufrufe, die die Spanne erst liefern |

P ist die Zahl der Frontpunkte, **a** die Zahl der zurückgegebenen Punkte außerhalb der Front.
"""

BEGRIFFE = """
**Begriffe.** *Front* (Pareto-Front): die verschiedenen nicht dominierten Zielvektoren; gleiche Vektoren zählen einmal. *Dominiert* ist ein Vektor, wenn ein anderer in beiden Zielen mindestens gleich gut und in einem besser ist.
*Schwach effizient*: nicht auf der Front, aber kein Frontpunkt ist in **beiden** Zielen echt besser. *Löser-Aufruf*: eine Lösung eines ganzzahligen Programms (HiGHS über `scipy.optimize.milp`, `mip_rel_gap = 0`).
*Toleranz* (`mip_feasibility_tolerance`, Voreinstellung 1·10⁻⁶): in der HiGHS-Dokumentation die Toleranz für Ganzzahligkeit und Zulässigkeit; ob sie auch den Vergleich der Zielfunktionswerte beeinflusst, ist hier nur eine Deutung aus der Messung.
"""

GRENZEN_TABELLE = """
| Annahme | Was passiert, wenn sie verletzt ist | Wo gemessen oder offen |
|---|---|---|
| **Ganzzahlige Ziele, ε := Ziel 2 + 1** | Bei reellen Zielen gibt es keinen „nächsten“ Wert; ein festes Raster kann Punkte verfehlen, und ein zu feines kostet viele Aufrufe. | Raster auf ganzen Zahlen: Experiment 4. Reelle Ziele: **nicht gemessen**. |
| **Der Löser löst die Zielfunktion auf** (Zusatzterm, großes M) | Zusätzliche Punkte außerhalb der Front; fehlende Frontpunkte traten außer in der Wirkungsprobe nie auf. | Experimente 3 und 5, nur HiGHS, nur die Messzelle (negativ korreliert, R = 100, n = 30). |
| **Gleichstände in Ziel 1 werden zugunsten von Ziel 2 aufgelöst** (einfache Form) | Punkte außerhalb der Front (schwach effizient, in den Messungen nie strikt dominiert). | Experimente 1 und 2; Löserabhängigkeit: HiGHS mit fünf Zufalls-Seeds des Lösers, CP-SAT. |
| **Gemessene Instanzfamilien und Größen** | Andere Familien, Größen (n über 30), Wertebereiche (R über 100 außer beim Raster) und Gewichte ändern die Zahlen. | Die Instanzfamilie ist ein Regler; was nicht gemessen ist, ist nicht „kein Fall“. |
| **Zwei Ziele** | Bei drei und mehr Zielen wird aus einem ε eine Schranke je Ziel, und die Aufrufzahl wächst anders. | Nicht hier: die Demo `mehrere-ziele-demo` der Linie. |
| **Der Strahl je Gewicht** (gewichtete Tschebyscheff-Norm) | Ein anderes Verfahren mit anderer Zählung (und einer eigenen Fehlerfalle des Lösers). | Nicht hier: die Demo `tschebyscheff-demo` der Linie. |
"""

BEKANNTE_PROBLEME = """
**Annahmen:** erfundene Daten (Sendungen, Erlös und Pünktlichkeitsgewinn); Gewichte 1 bis 20, Kapazität die Hälfte der Gesamtvolumina; Ziele ganze Zahlen 1 bis R mit R = 10 oder 100.
**Grenzen:** Aussagen über Löser gelten nur für HiGHS (Zusatzterm, großes M) und CP-SAT (einfache Form); der Löserquelltext wurde nicht gelesen, die Erklärung „e liegt unter der Toleranz“ ist eine **Deutung aus Messung**.
**Bekannte Probleme und Unsicherheiten:** Laufzeiten in der Streamlit Cloud sind nicht gemessen; Zeiten der eingefrorenen Tabellen stammen von einem belasteten Entwicklungsrechner und gelten nur als Größenordnung.
Löser-Läufe können sich auf anderer Plattform und mit anderer scipy-Version bei Gleichständen unterscheiden (die Tests prüfen darum Bänder und Mengen, keine Zeiten). Die Seite wurde nur mit AppTest geprüft, **nicht mit echten Mausklicks im Browser**.
"""
