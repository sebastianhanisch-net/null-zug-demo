"""Rechnet die Messreihen der Demo vorab und schreibt sie nach messung/.

    python tools/kpk.py                 # zuerst: die Rückwärtsrechnung (messung/kpk_tabellen.npz)
    python tools/messen.py              # König und Bauer gegen König, Knotenzählung
    python tools/messen.py partien      # die Partien (bei 50.000 Knoten je Zug lange)

1. kpk_stellungen.json: 300 gewonnene Stellungen (Weiß am Zug), in denen mindestens ein Zug den Gewinn verschenkt, mit den Zügen,
   die ihn halten.
2. kpk_suchen.json: für jede der drei Suchen und jede Stellung Zug und Knoten je Tiefe.
3. knoten.json: Knoten über zwölf feste Stellungen mit und ohne Null-Zug.
4. partien.json: volle Engine mit gegen ohne Null-Zug bei fester Knotenzahl je Zug, je Eröffnung das Ergebnis beider Partien in
   halben Punkten der Seite mit Null-Zug.

Alle Läufe nutzen höchstens vier Threads."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import schachkern  # noqa: E402

import nzg_algorithm as A  # noqa: E402
import nzg_constants as C  # noqa: E402
from tools import kpk  # noqa: E402

ERGEBNIS = ROOT / "messung"
THREADS = 4
_M = (1 << 64) - 1


def splitmix64(seed: int):
    s = seed & _M

    def naechste() -> int:
        nonlocal s
        s = (s + 0x9E3779B97F4A7C15) & _M
        z = s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _M
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _M
        return z ^ (z >> 31)

    return naechste


# ---------- Prüfstellungen ----------


def feld(nummer: int) -> str:
    return "abcdefgh"[nummer % 8] + str(nummer // 8 + 1)


def fen_aus(wk: int, bk: int, bauer: int, seite: str = "w") -> str:
    brett = {wk: "K", bk: "k", bauer: "P"}
    reihen = []
    for r in range(7, -1, -1):
        reihe, leer = "", 0
        for linie in range(8):
            figur = brett.get(r * 8 + linie)
            if figur is None:
                leer += 1
                continue
            reihe += (str(leer) if leer else "") + figur
            leer = 0
        reihen.append(reihe + (str(leer) if leer else ""))
    return "/".join(reihen) + f" {seite} - - 0 1"


def mit_fehlzug() -> "np.ndarray":
    """Indizes aller gewonnenen Stellungen mit Weiß am Zug, in denen ein Zug den Gewinn verschenkt. Eine Umwandlung in Läufer oder Springer
    allein zählt nicht: Sie steht in jeder Stellung mit Bauer auf der siebten Reihe zur Wahl."""
    tab = A._tabellen()
    gewonnen_b = tab["P_b"][: kpk.N]
    wk, bk, x = kpk._raster()
    legal_w, _ = kpk.gueltige("P")
    fehler = np.zeros(kpk.N, dtype=bool)
    koenig_und_bauer, _ = kpk._weisse_zuege("P", legal_w, ())
    for ok, ziel in koenig_und_bauer:
        fehler[ok] |= ~gewonnen_b[ziel[ok]]
    # Umwandlung: in Dame oder Turm, wenn danach nicht gewonnen
    t = x + 8
    letzte = legal_w & (t >= 56) & (t < 64) & (t != wk) & (t != bk)
    ziel = wk * 4096 + bk * 64 + (t & 63)
    for art in ("Q", "R"):
        fehler[letzte] |= ~tab[f"{art}_b"][: kpk.N][ziel[letzte]]
    return np.flatnonzero(tab["P_w"][: kpk.N] & fehler)


def kandidaten() -> list[str]:
    """Die Stellungen aus `mit_fehlzug` als FEN, geordnet nach Bauernfeld, weißem und schwarzem König."""
    idx = mit_fehlzug()
    wk, bk, bauer = idx >> 12, (idx >> 6) & 63, idx & 63
    return [fen_aus(int(wk[i]), int(bk[i]), int(bauer[i])) for i in np.lexsort((bk, wk, bauer))]


def stellungen() -> list[dict]:
    """Zufällige Auswahl ohne Wiederholung (SplitMix64); zu jeder Stellung die Züge, die den Gewinn halten."""
    rest = kandidaten()
    naechste = splitmix64(C.KPK_SEED)
    out = []
    while len(out) < C.KPK_ANZAHL and rest:
        fen = rest.pop(naechste() % len(rest))
        out.append({"fen": fen, "gut": sorted(A.richtige_zuege(fen))})
    return out


# ---------- Suchen an den Prüfstellungen ----------


def suchen_an(fens: list[str], art: str, tiefen: tuple) -> dict:
    """{"zuege": {Tiefe: [Zug je Stellung]}, "knoten": {Tiefe: Summe}}."""
    bis = max(tiefen)
    with ThreadPoolExecutor(THREADS) as pool:
        reihen = list(pool.map(lambda f: A.verlauf_je_tiefe(A.suche(f, art, bis), bis), fens))
    return {
        "zuege": {str(t): [r[t - 1][0] for r in reihen] for t in tiefen},
        "knoten": {str(t): sum(r[t - 1][2] for r in reihen) for t in tiefen},
    }


def kpk_suchen(liste: list[dict], tiefen: tuple = C.KPK_TIEFEN) -> dict:
    fens = [s["fen"] for s in liste]
    return {art: suchen_an(fens, art, tiefen) for art in C.ARTEN}


# ---------- Knoten in gewöhnlichen Stellungen ----------


def knoten() -> list[dict]:
    bis = max(C.KNOTEN_TIEFEN)
    with ThreadPoolExecutor(THREADS) as pool:
        ohne = list(pool.map(lambda f: A.verlauf_je_tiefe(A.suche(f, "ohne", bis), bis), C.ZWOELF))
        mit = list(pool.map(lambda f: A.verlauf_je_tiefe(A.suche(f, "schutz", bis), bis), C.ZWOELF))
    return [
        {
            "tiefe": t,
            "ohne": [r[t - 1][2] for r in ohne],
            "mit": [r[t - 1][2] for r in mit],
            "gleicher_zug": sum(a[t - 1][0] == b[t - 1][0] for a, b in zip(ohne, mit)),
            "gleicher_wert": sum(a[t - 1][1] == b[t - 1][1] for a, b in zip(ohne, mit)),
        }
        for t in C.KNOTEN_TIEFEN
    ]


# ---------- Partien ----------


def zugfolgen() -> list[list[str]]:
    zeilen = (ERGEBNIS / "eroeffnungen_200.txt").read_text(encoding="utf-8").split("\n")
    return [z.split() for z in zeilen if z]


def partien(duell: dict, eroeffnungen: list[list[str]], threads: int = THREADS) -> list[str]:
    paare = schachkern.duell(duell["a"], duell["b"], eroeffnungen, duell["knoten"], threads)
    return [f"{x}{y}" for x, y in paare]


def schreibe(name: str, daten, einzug: int | None = 1) -> None:
    text = json.dumps(daten, indent=einzug, ensure_ascii=False, separators=None if einzug else (",", ":"))
    (ERGEBNIS / name).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(name, "geschrieben", flush=True)


if __name__ == "__main__":
    if "partien" in sys.argv:
        ergebnisse = []
        for duell in C.DUELLE:
            ergebnisse.append({**duell, "paare": partien(duell, zugfolgen())})
            print(duell["name"], duell["knoten"], flush=True)
            schreibe("partien.json", ergebnisse)
    else:
        print(len(kandidaten()), "Kandidaten", flush=True)
        liste = stellungen()
        schreibe("kpk_stellungen.json", liste)
        schreibe("kpk_suchen.json", kpk_suchen(liste), einzug=None)
        schreibe("knoten.json", knoten())
