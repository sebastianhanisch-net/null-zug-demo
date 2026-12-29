"""Rückwärtsrechnung für König + eine Figur gegen König (Weiß hat die Figur): das richtige Urteil, unabhängig vom Rechenkern.

    python tools/kpk.py            # rechnet alle Stellungen und schreibt messung/kpk_tabellen.npz

Verfahren: Alle legalen Stellungen werden aufgezählt. „Gewonnen für Weiß“ beginnt leer und wächst, bis sich nichts mehr ändert:
* Weiß am Zug ist gewonnen, wenn ein Zug in eine gewonnene Stellung führt.
* Schwarz am Zug ist gewonnen (für Weiß), wenn er matt ist oder wenn er ziehen kann und jeder Zug in eine gewonnene Stellung führt.
Was am Ende nicht gewonnen ist, ist remis (Schwarz hat nur den König). Die 50-Züge-Regel bleibt außer Betracht.

Die Umwandlung in Dame oder Turm wird in den Tabellen für König + Dame bzw. König + Turm nachgeschlagen; mit Läufer oder Springer
ist kein Matt möglich, das ist remis. Felder sind 0 (a1) bis 63 (h8), Index = 4096 · weißer König + 64 · schwarzer König + Figur."""

from __future__ import annotations

from pathlib import Path

import numpy as np

ZIEL = Path(__file__).resolve().parent.parent / "messung" / "kpk_tabellen.npz"
N = 64 * 64 * 64
_GERADE = ((1, 0), (-1, 0), (0, 1), (0, -1))
_SCHRAEG = ((1, 1), (1, -1), (-1, 1), (-1, -1))
_KOENIG = _GERADE + _SCHRAEG


def _raster():
    i = np.arange(N, dtype=np.int64)
    return i >> 12, (i >> 6) & 63, i & 63


def _versetzt(feld, dx, dy):
    """(Zielfeld, liegt auf dem Brett); das Zielfeld ist außerhalb 0, damit man damit indizieren darf."""
    x, y = (feld & 7) + dx, (feld >> 3) + dy
    ok = (x >= 0) & (x < 8) & (y >= 0) & (y < 8)
    return np.where(ok, y * 8 + x, 0), ok


def _nachbarn(a, b):
    return np.maximum(np.abs((a & 7) - (b & 7)), np.abs((a >> 3) - (b >> 3))) <= 1


def _angriff(art, figur, ziel, sperre):
    """Greift die weiße Figur auf `figur` das Feld `ziel` an? `sperre`: das einzige Feld, das im Weg stehen kann (ein König)."""
    dx, dy = (ziel & 7) - (figur & 7), (ziel >> 3) - (figur >> 3)
    if art == "P":
        return (dy == 1) & (np.abs(dx) == 1)
    gerade = (dx == 0) | (dy == 0)
    linie = gerade | (np.abs(dx) == np.abs(dy)) if art == "Q" else gerade
    linie &= ziel != figur
    # liegt die Sperre zwischen Figur und Ziel?
    sx, sy = (sperre & 7) - (figur & 7), (sperre >> 3) - (figur >> 3)
    dazwischen = (sx * dy == sy * dx) & (sx * dx + sy * dy > 0) & (sx * sx + sy * sy < dx * dx + dy * dy)
    return linie & ~dazwischen


def gueltige(art):
    """(Weiß am Zug legal, Schwarz am Zug legal) als Wahrheitswerte je Index."""
    wk, bk, x = _raster()
    grund = (wk != x) & (bk != x) & ~_nachbarn(wk, bk)
    if art == "P":
        grund &= (x >= 8) & (x < 56)
    return grund & ~_angriff(art, x, bk, wk), grund


def _weisse_zuege(art, legal_w, umwandlung):
    """Liste (Zug möglich, Nachfolger-Index) und getrennt die sofort gewinnenden Umwandlungen."""
    wk, bk, x = _raster()
    zuege, sofort = [], np.zeros(N, dtype=bool)
    for dx, dy in _KOENIG:
        t, ok = _versetzt(wk, dx, dy)
        ok &= legal_w & (t != x) & ~_nachbarn(t, bk)
        zuege.append((ok, t * 4096 + bk * 64 + x))
    if art == "P":
        t = x + 8
        frei = legal_w & (t < 64) & (t != wk) & (t != bk)
        letzte = frei & (t >= 56)
        for tabelle in umwandlung:
            sofort[letzte] |= tabelle[(wk * 4096 + bk * 64 + (t & 63))[letzte]]
        zuege.append((frei & (t < 56), wk * 4096 + bk * 64 + (t & 63)))
        t2 = x + 16
        zuege.append((frei & (x < 16) & (t2 != wk) & (t2 != bk), wk * 4096 + bk * 64 + (t2 & 63)))
    else:
        richtungen = _KOENIG if art == "Q" else _GERADE
        for dx, dy in richtungen:
            offen = legal_w.copy()
            for weite in range(1, 8):
                t, ok = _versetzt(x, dx * weite, dy * weite)
                offen &= ok & (t != wk) & (t != bk)
                if not offen.any():
                    break
                zuege.append((offen.copy(), wk * 4096 + bk * 64 + t))
    return zuege, sofort


def _schwarze_zuege(art, legal_b):
    """(Züge in Stellungen mit Figur, „Schwarz kann die Figur schlagen“)."""
    wk, bk, x = _raster()
    zuege, schlag = [], np.zeros(N, dtype=bool)
    for dx, dy in _KOENIG:
        t, ok = _versetzt(bk, dx, dy)
        ok &= legal_b & ~_nachbarn(wk, t)
        schlag |= ok & (t == x)
        ok &= (t != x) & ~_angriff(art, x, t, wk)
        zuege.append((ok, wk * 4096 + t * 64 + x))
    return zuege, schlag


def loese(art: str, umwandlung: tuple = ()) -> dict:
    """{"w": gewonnen bei Weiß am Zug, "b": bei Schwarz am Zug, "legal_w", "legal_b", "rang_w", "rang_b"}; art in "P", "R", "Q".
    Der Rang ist die Runde, in der die Stellung als gewonnen erkannt wurde (Matt: 0); von jeder gewonnenen Stellung führt ein Weg zu
    kleinerem Rang, die Tests prüfen das mit einem zweiten Zuggenerator."""
    wk, bk, x = _raster()
    legal_w, legal_b = gueltige(art)
    weiss, sofort = _weisse_zuege(art, legal_w, umwandlung)
    schwarz, schlag = _schwarze_zuege(art, legal_b)
    hat_zug = schlag.copy()
    for ok, _ in schwarz:
        hat_zug |= ok
    matt = legal_b & ~hat_zug & _angriff(art, x, bk, wk)

    # je Zug nur die Stellungen, in denen er möglich ist: (Ausgangsindex, Zielindex)
    weiss = [(np.flatnonzero(ok), ziel[ok]) for ok, ziel in weiss]
    schwarz = [(np.flatnonzero(ok), ziel[ok]) for ok, ziel in schwarz]
    kandidat = hat_zug & ~schlag

    w = np.zeros(N, dtype=bool)
    b = matt.copy()
    rang_w, rang_b = np.zeros(N, dtype=np.int16), np.zeros(N, dtype=np.int16)     # in welcher Runde als gewonnen erkannt
    runde = 0
    while True:
        runde += 1
        w_neu = sofort.copy()
        for von, nach in weiss:
            w_neu[von[b[nach]]] = True
        alle = kandidat.copy()
        for von, nach in schwarz:
            alle[von[~w_neu[nach]]] = False
        b_neu = matt | alle
        rang_w[w_neu & ~w] = runde
        rang_b[b_neu & ~b] = runde
        if np.array_equal(w_neu, w) and np.array_equal(b_neu, b):
            return {"w": w, "b": b, "legal_w": legal_w, "legal_b": legal_b, "rang_w": rang_w, "rang_b": rang_b}
        w, b = w_neu, b_neu


def alle_tabellen() -> dict[str, dict]:
    """Die drei Tabellen; die Bauern-Tabelle braucht Dame und Turm für die Umwandlung."""
    q = loese("Q")
    r = loese("R")
    p = loese("P", (q["b"], r["b"]))
    return {"Q": q, "R": r, "P": p}


def schreibe(tabellen: dict) -> None:
    ZIEL.parent.mkdir(exist_ok=True)
    np.savez_compressed(ZIEL, **{f"{art}_{seite}": np.packbits(t[seite]) for art, t in tabellen.items() for seite in ("w", "b")})


if __name__ == "__main__":
    tabellen = alle_tabellen()
    schreibe(tabellen)
    for art, t in tabellen.items():
        print(art, "Stellungen:", int(t["legal_w"].sum() + t["legal_b"].sum()), "gewonnen:", int(t["w"].sum() + t["b"].sum()),
              "Weiß am Zug:", int(t["w"].sum()), "Schwarz am Zug:", int(t["b"].sum()))
    p = tabellen["P"]
    print("Zugzwang (Schwarz am Zug verloren, bei Weiß am Zug remis):", int((p["b"] & p["legal_w"] & ~p["w"]).sum()))
    print(ZIEL.name, "geschrieben")
