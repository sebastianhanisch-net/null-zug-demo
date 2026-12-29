"""Orakel: die Rückwärtsrechnung König und Bauer gegen König (dazu Dame und Turm für die Umwandlung).

1. Die gespeicherten Tabellen werden neu gerechnet und verglichen.
2. Ein zweiter Zuggenerator (`schach_ref`, Brett als Wörterbuch) prüft an zufälligen Stellungen die Regel selbst: gewonnen bei Weiß am Zug
   genau dann, wenn ein Zug in eine gewonnene Stellung führt; bei Schwarz am Zug genau dann, wenn er matt ist oder jeder Zug dorthin führt.
   Der Rang (die Runde der Erkennung) darf dabei bei Schwarz am Zug nicht wachsen und sinkt bei Weiß am Zug (Dame, Turm) durch einen
   gewinnenden Zug: So kann sich dort kein Kreis selbst als Gewinn bestätigen. Bei der Bauerntabelle ist er für Weiß am Zug nicht geprüft.
3. Ein Matt, das die Demo behauptet, wird mit dem Mattlöser aus `schach_ref` nachgerechnet."""

import numpy as np
import pytest

import nzg_algorithm as A
import nzg_constants as C
import schach_ref as R
from tools import kpk, messen

SYMBOL = {"P": "P", "R": "R", "Q": "Q"}


@pytest.fixture(scope="module")
def tabellen():
    return kpk.alle_tabellen()


def test_gespeicherte_tabellen_sind_neu_gerechnet_dieselben(tabellen):
    gespeichert = A._tabellen()
    for art, t in tabellen.items():
        for seite in ("w", "b"):
            assert np.array_equal(gespeichert[f"{art}_{seite}"][: kpk.N], t[seite]), (art, seite)


def test_zaehlungen(tabellen):
    p = tabellen["P"]
    assert int(p["legal_w"].sum() + p["legal_b"].sum()) == 331_352
    assert int(p["w"].sum() + p["b"].sum()) == 222_564
    assert int((p["b"] & p["legal_w"] & ~p["w"]).sum()) == 160     # Zugzwang: Schwarz verliert nur, weil er ziehen muss


def _nummer(feld):
    return feld[1] * 8 + feld[0]


def _stellung(art, wk, bk, x, weiss):
    brett = {(wk % 8, wk // 8): "K", (bk % 8, bk // 8): "k", (x % 8, x // 8): SYMBOL[art]}
    return R.Stellung(brett, weiss, "-", None, 0)


def _stand_danach(tabellen, neu):
    """(gewonnen, Rang) der Stellung nach einem Zug, mit dem anderen Zugrecht."""
    figuren = {p: f for f, p in neu.brett.items()}
    rest = [p for p in figuren if p not in "Kk"]
    if not rest or rest[0] in "BN":
        return False, 0
    art = rest[0]
    seite = "w" if neu.weiss else "b"
    i = _nummer(figuren["K"]) * 4096 + _nummer(figuren["k"]) * 64 + _nummer(figuren[art])
    return bool(tabellen[art][seite][i]), int(tabellen[art][f"rang_{seite}"][i])


@pytest.mark.parametrize("art, weiss, anzahl", [("P", True, 500), ("P", False, 500), ("Q", True, 100), ("Q", False, 150),
                                                ("R", True, 100), ("R", False, 150)])
def test_regel_mit_dem_zweiten_zuggenerator(tabellen, art, weiss, anzahl):
    t = tabellen[art]
    seite = "w" if weiss else "b"
    zufall = messen.splitmix64(2026 + anzahl + weiss)
    kandidaten = np.flatnonzero(t[f"legal_{seite}"])
    gewonnen_gesehen = 0
    for _ in range(anzahl):
        i = int(kandidaten[zufall() % len(kandidaten)])
        st = _stellung(art, i >> 12, (i >> 6) & 63, i & 63, weiss)
        folgen = [_stand_danach(tabellen, neu) for _, neu in R.legale(st, rochade=False, en_passant=False)]
        rang = int(t[f"rang_{seite}"][i])
        if weiss:
            erwartet = any(g for g, _ in folgen)
            # Umwandlung in Dame oder Turm liegt in einer anderen Tabelle (schon fertig gerechnet), dort zählt der Rang nicht
            fortschritt = any(g and (r < rang or art == "P") for g, r in folgen)
        else:
            erwartet = all(g for g, _ in folgen) if folgen else R.im_schach(st)
            fortschritt = all(r <= rang for _, r in folgen)     # Weiß derselben Runde ist schon fertig
        assert bool(t[seite][i]) == erwartet, (art, seite, i)
        if erwartet:
            gewonnen_gesehen += 1
            assert fortschritt, (art, seite, i)
    assert gewonnen_gesehen > 10


def test_umwandlung_in_laeufer_oder_springer_ist_remis():
    fen = "8/4P1k1/8/8/8/8/8/4K3 w - - 0 1"
    assert A.urteil(fen) == "gewonnen"
    assert A.haelt(fen, "e7e8q") and not A.haelt(fen, "e7e8b") and not A.haelt(fen, "e7e8n")


def test_urteil_ausserhalb_der_rechnung_ist_none():
    assert A.urteil(C.START) is None and A.urteil(C.STELLUNGEN["laeufer"][1]) is None
    assert A.urteil("8/8/3k4/8/8/2K2p2/8/8 w - - 0 1") is None     # schwarzer Bauer
    assert A.urteil("8/8/3k4/8/8/2K5/8/8 w - - 0 1") == "remis"


def test_matt_in_drei_mit_dem_eigenen_mattloeser():
    st = R.Stellung.aus_fen(C.STELLUNGEN["laeufer"][1])
    assert R.mattzug(st, 2) == []
    assert R.mattzug(st, 3) == ["g4f3"]
