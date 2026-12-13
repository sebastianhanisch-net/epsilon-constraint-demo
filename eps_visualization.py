"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import eps_constants as C
import eps_kern as K

ZIEL1 = "Ziel 1: Erlös"
ZIEL2 = "Ziel 2: Pünktlichkeitsgewinn"


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.22), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_front(F, formen):
    """Die exakte Front (grün) und, je Form, die zurückgegebenen Punkte außerhalb der Front (Rauten). Ohne Punkte außerhalb zeigt die Abbildung nur die Front."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[f[0] for f in F], y=[f[1] for f in F], mode="lines+markers", line=dict(color=C.COLOR_FRONT, width=1, dash="dot", shape="hv"),
                             marker=dict(color=C.COLOR_FRONT, size=8), name=f"Front ({len(F)} Punkte)", hovertemplate="Erlös %{x}, Pünktlichkeit %{y}<extra></extra>"))
    front = set(F)
    for form in K.FORMEN:
        extra = sorted(set(formen[form]["punkte"]) - front)
        if extra:
            fig.add_trace(go.Scatter(x=[q[0] for q in extra], y=[q[1] for q in extra], mode="markers", marker=dict(color=C.FORM_FARBEN[form], size=12, symbol="diamond-open", line=dict(width=2)),
                                     name=f"nicht auf der Front: {K.FORMEN_NAMEN[form]}", hovertemplate="Erlös %{x}, Pünktlichkeit %{y}<extra></extra>"))
    fig.update_xaxes(title_text=ZIEL1)
    fig.update_yaxes(title_text=ZIEL2)
    return _base(fig)


def build_aufrufe(P, formen):
    """Löser-Aufrufe je Form gegen die Linien |F|+1 und 2|F|+1."""
    namen = [K.FORMEN_NAMEN[f] for f in K.FORMEN]
    fig = go.Figure(go.Bar(x=namen, y=[formen[f]["aufrufe"] for f in K.FORMEN], marker_color=[C.FORM_FARBEN[f] for f in K.FORMEN],
                           text=[formen[f]["aufrufe"] for f in K.FORMEN], textposition="outside", hovertemplate="%{x}: %{y} Aufrufe<extra></extra>", name="Löser-Aufrufe"))
    fig.add_hline(y=P + 1, line_dash="dot", line_color=C.COLOR_GRAU, annotation_text=f"|F| + 1 = {P + 1}", annotation_position="top left")
    fig.add_hline(y=2 * P + 1, line_dash="dot", line_color=C.COLOR_GRAU, annotation_text=f"2|F| + 1 = {2 * P + 1}", annotation_position="top left")
    fig.update_yaxes(title_text="Löser-Aufrufe", range=[0, 2 * P + 1 + max(3, P // 5)])
    return _base(fig)


def build_je_punkt(instanzen):
    """Aufrufe gegen die Zahl der Frontpunkte je Instanz und Form (eingefroren) mit den Geraden |F|+1 und 2|F|+1. `instanzen`: Liste der Instanz-Zeilen aus B1."""
    fig = go.Figure()
    fmax = max(i["F"] for i in instanzen)
    xs = [1, fmax]
    fig.add_trace(go.Scatter(x=xs, y=[x + 1 for x in xs], mode="lines", line=dict(color=C.COLOR_GRAU, dash="dot"), name="|F| + 1", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=xs, y=[2 * x + 1 for x in xs], mode="lines", line=dict(color=C.COLOR_GRAU, dash="dash"), name="2|F| + 1", hoverinfo="skip"))
    for form in K.FORMEN:
        fig.add_trace(go.Scatter(x=[i["F"] for i in instanzen], y=[i[form]["aufrufe"] for i in instanzen], mode="markers",
                                 marker=dict(color=C.FORM_FARBEN[form], size=7, opacity=0.75), name=K.FORMEN_NAMEN[form], hovertemplate="|F| = %{x}: %{y} Aufrufe<extra></extra>"))
    fig.update_xaxes(title_text="Frontpunkte |F| der Instanz")
    fig.update_yaxes(title_text="Löser-Aufrufe der Instanz")
    return _base(fig)


def build_zeiten(zeilen):
    """Wanduhr-Median je Zelle: DP gegen Form M gegen alle vier Formen (logarithmisch; nur Größenordnung)."""
    namen = [f"{z['fam']} R={z['R']} n={z['n']}" for z in zeilen]
    fig = go.Figure()
    for schl, name, farbe in (("dp_median", "DP (exakte Front)", C.COLOR_FRONT), ("m_median", "ε-Schleife, Form M", C.COLOR_LINE), ("vier_median", "ε-Schleifen aller vier Formen", C.FORM_FARBEN["zusatz"])):
        fig.add_trace(go.Bar(x=namen, y=[z[schl] for z in zeilen], name=name, marker_color=farbe, hovertemplate="%{x}: %{y:.3f} s<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Sekunden je Instanz (Median, logarithmisch)", type="log")
    return _base(fig)


def build_zusatz(zeilen):
    """Zusätzliche Punkte außerhalb der Front gegen e = δ/r je Konfiguration (Messreihe), mit den Toleranzen als senkrechte Linien."""
    fig = go.Figure()
    for tol in sorted({z["tol"] for z in zeilen}):
        fig.add_vline(x=tol, line_dash="dot", line_color=C.COLOR_GRAU, annotation_text=f"Toleranz {tol:.0e}", annotation_position="top")
    normal = [z for z in zeilen if z["fehlend"] == 0]
    fig.add_trace(go.Scatter(x=[z["e_mittel"] for z in normal], y=[z["ausserhalb"] for z in normal], mode="markers", marker=dict(size=11, color=C.FORM_FARBEN["zusatz"]),
                             text=[z["id"] for z in normal], name="Konfiguration (ohne Wirkungsprobe)", hovertemplate="%{text}<br>e = %{x:.1e}: %{y} zusätzliche Punkte<extra></extra>"))
    sonst = [z for z in zeilen if z["fehlend"] > 0]
    if sonst:
        fig.add_trace(go.Scatter(x=[z["e_mittel"] for z in sonst], y=[z["ausserhalb"] for z in sonst], mode="markers", marker=dict(size=13, color=C.COLOR_AUSSERHALB, symbol="x"),
                                 text=[z["id"] for z in sonst], name="Wirkungsprobe mip_abs_gap = 10", hovertemplate="%{text}<br>e = %{x:.1e}: %{y} zusätzliche Punkte<extra></extra>"))
    fig.update_xaxes(title_text="e = δ/r im Mittel der 6 Instanzen (logarithmisch)", type="log")
    fig.update_yaxes(title_text="Punkte außerhalb der Front (Summe, 6 Instanzen)")
    return _base(fig)


def build_raster(F, s, gefunden):
    """Front, grün die vom Raster gefundenen, grau die verfehlten Punkte; die Raster-Werte ε als waagerechte Linien (bis 40 Linien)."""
    gef = set(gefunden)
    fig = go.Figure()
    b = sorted(f[1] for f in F)
    eps = list(range(b[0], b[-1] + 1, s))
    if len(eps) <= 40:
        for e in eps:
            fig.add_hline(y=e, line_width=0.7, line_color="rgba(76,120,168,0.35)")
    for punkte, name, farbe in (([f for f in F if f in gef], "vom Raster gefunden", C.COLOR_FRONT), ([f for f in F if f not in gef], "vom Raster verfehlt", C.COLOR_AUSSERHALB)):
        if punkte:
            fig.add_trace(go.Scatter(x=[q[0] for q in punkte], y=[q[1] for q in punkte], mode="markers", marker=dict(size=9, color=farbe), name=f"{name} ({len(punkte)})",
                                     hovertemplate="Erlös %{x}, Pünktlichkeit %{y}<extra></extra>"))
    fig.update_xaxes(title_text=ZIEL1)
    fig.update_yaxes(title_text=ZIEL2 + (" (blau: Raster-Werte ε)" if len(eps) <= 40 else ""))
    return _base(fig)


def build_m(zeilen):
    """Zusätzliche Punkte außerhalb der Front je M (Messreihe, 6 Instanzen)."""
    namen = ["Σp2 + 1" if z["M"] is None else f"{z['M']:.0e}" for z in zeilen]
    fig = go.Figure(go.Bar(x=namen, y=[z["ausserhalb"] for z in zeilen], marker_color=[C.COLOR_AUSSERHALB if z["ausserhalb"] else C.COLOR_FRONT for z in zeilen],
                           text=[z["ausserhalb"] for z in zeilen], textposition="outside", hovertemplate="M = %{x}: %{y} Punkte außerhalb<extra></extra>"))
    fig.update_xaxes(title_text="Gewicht M auf Ziel 1")
    fig.update_yaxes(title_text="Punkte außerhalb der Front (Summe, 6 Instanzen)")
    return _base(fig, height=320)
