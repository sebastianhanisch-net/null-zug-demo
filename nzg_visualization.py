"""Diagramm (Achsen gesperrt)."""

from __future__ import annotations

import plotly.graph_objects as go

import nzg_constants as C

FARBEN = {"ohne": "#666666", "schutz": "#1f6fb2", "ungeschuetzt": "#c0392b"}
STRICHE = {"ohne": "solid", "schutz": "dot", "ungeschuetzt": "solid"}
MARKER = {"ohne": 13, "schutz": 7, "ungeschuetzt": 9}     # die ersten beiden Linien liegen aufeinander: unterschiedlich große Punkte


def richtige_je_tiefe(zeilen: list[dict]) -> go.Figure:
    """Richtige Züge in den Prüfstellungen je Suchtiefe."""
    fig = go.Figure()
    tiefen = [z["tiefe"] for z in zeilen]
    for art in C.ARTEN:
        fig.add_trace(go.Scatter(
            x=tiefen, y=[z[art] for z in zeilen], mode="lines+markers", name=C.NAMEN[art],
            line=dict(color=FARBEN[art], dash=STRICHE[art]), marker=dict(size=MARKER[art]),
            hovertemplate="Tiefe %{x}: %{y} richtig<extra>" + C.NAMEN[art] + "</extra>",
        ))
    fig.update_layout(height=300, margin=dict(l=8, r=8, t=8, b=8), separators=",.", legend=dict(orientation="h", y=1.2))
    fig.update_xaxes(title="Suchtiefe", fixedrange=True, dtick=1)
    fig.update_yaxes(title="Stellungen mit richtigem Zug", fixedrange=True, range=[180, zeilen[0]["n"]])
    return fig
