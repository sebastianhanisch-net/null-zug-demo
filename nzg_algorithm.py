"""Suche mit und ohne Null-Zug über den Rechenkern `schachkern` (Rust) und das richtige Urteil aus der Rückwärtsrechnung.

Die Tabellen in messung/kpk_tabellen.npz rechnet `tools/kpk.py`; hier werden sie nur nachgeschlagen."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import schachkern

import nzg_constants as C
from schach_brett import lies_fen

TABELLEN = Path(__file__).resolve().parent / "messung" / "kpk_tabellen.npz"


def einstellung(art: str) -> str:
    return C.EINSTELLUNG[art]


def stand(stellung: str, zuege: tuple = ()) -> dict:
    return schachkern.stand(C.STELLUNGEN[stellung][1], list(zuege))


def stand_von(fen: str, zuege: tuple = ()) -> dict:
    """Brett, legale Züge, Schach und Partieende nach den Zügen `zuege` ab `fen`."""
    return schachkern.stand(fen, list(zuege))


def suche(fen: str, art: str, tiefe: int, zuege: tuple = ()) -> dict:
    """Beste Folge ab `fen` nach den Zügen `zuege`, mit schrittweisem Vertiefen bis `tiefe`."""
    return schachkern.suche(fen, einstellung(art), tiefe, 0, list(zuege))


def verlauf_je_tiefe(ergebnis: dict, bis: int) -> list[tuple]:
    """(Zug, Wert, Knoten) für die Tiefen 1 bis `bis`; ein gefundenes Matt beendet die Suche früher und gilt dann weiter."""
    reihe = [(v[1], v[2], v[3]) for v in ergebnis["verlauf"]]
    return reihe + [reihe[-1]] * (bis - len(reihe))


# ---------- Das richtige Urteil ----------


@lru_cache(maxsize=1)
def _tabellen() -> dict:
    with np.load(TABELLEN) as daten:
        return {name: np.unpackbits(daten[name]).astype(bool) for name in daten.files}


def _nummer(feld: str) -> int:
    return (int(feld[1]) - 1) * 8 + "abcdefgh".index(feld[0])


def urteil(fen: str) -> str | None:
    """"gewonnen" oder "remis" aus Sicht von Weiß, wenn Weiß König und höchstens eine Figur hat und Schwarz nur den König; sonst None."""
    figuren = lies_fen(fen)
    rest = [(f, p) for f, p in figuren.items() if p not in "Kk"]
    if len(rest) > 1 or (rest and not rest[0][1].isupper()):
        return None
    if not rest or rest[0][1] in "BN":      # nur Könige, oder Läufer/Springer: kein Matt möglich
        return "remis"
    feld, figur = rest[0]
    wk = next(_nummer(f) for f, p in figuren.items() if p == "K")
    bk = next(_nummer(f) for f, p in figuren.items() if p == "k")
    seite = fen.split()[1]
    return "gewonnen" if _tabellen()[f"{figur}_{seite}"][wk * 4096 + bk * 64 + _nummer(feld)] else "remis"


def haelt(fen: str, zug: str) -> bool | None:
    """Behält der Zug das Urteil der Stellung? Für Weiß heißt das: Der Gewinn bleibt. None außerhalb der Rückwärtsrechnung."""
    vorher = urteil(fen)
    if vorher is None:
        return None
    return urteil(schachkern.stand(fen, [zug])["fen"]) == vorher


def richtige_zuege(fen: str) -> list[str]:
    return [z for z in schachkern.stand(fen)["legal"] if haelt(fen, z)]


def zugzwang(fen: str) -> bool:
    """Wäre es für die Seite am Zug besser, nicht ziehen zu müssen? Nur für Stellungen der Rückwärtsrechnung, ohne Schach:
    Schwarz am Zug verliert, bei Weiß am Zug wäre es remis (für Weiß am Zug entsprechend umgekehrt)."""
    jetzt = urteil(fen)
    if jetzt is None or schachkern.stand(fen)["schach"]:
        return False
    teile = fen.split()
    seite = teile[1]
    gegen = urteil(" ".join([teile[0], "w" if seite == "b" else "b", *teile[2:]]))
    return (jetzt, gegen) == (("gewonnen", "remis") if seite == "b" else ("remis", "gewonnen"))


# ---------- Ein Knoten unter der Lupe ----------


def bewertung(fen: str) -> int:
    """Bewertung im Stand, aus Sicht der Seite am Zug."""
    return schachkern.bewerte(fen, "eval=full")


def schranke_fuer(fen: str) -> int:
    """Die Frage an den Knoten, wenn kein Zug zur Wahl steht: „Ist die Stellung mindestens so viel wert?“ Ein Bauer unter der Bewertung."""
    return bewertung(fen) - C.ABSTAND_SCHRANKE


def schranke_nach(fen: str, zug: str, tiefe: int) -> int | None:
    """Die Frage, die die Suche nach `zug` wirklich stellt: Hält der Gegner mehr als den Wert des besten anderen Zugs dagegen?
    Der Wert kommt aus der Suche ohne Null-Zug. None, wenn es keinen anderen Zug gibt."""
    andere = [w for z, w, *_ in schachkern.wurzelzuege(fen, einstellung("ohne"), tiefe) if z != zug]
    return -max(andere) if andere else None


def knoten(fen: str, art: str, tiefe: int, schranke: int) -> dict:
    """Die Stellung als innerer Knoten mit dem Nullfenster (schranke - 1, schranke)."""
    return schachkern.protokoll(fen, einstellung(art), tiefe, 1, schranke - 1, schranke)


def kuerzung(tiefe: int) -> int:
    """R = 2 + Tiefe/4 (ganzzahlig), wie im Rechenkern."""
    return 2 + tiefe // 4
