"""Jede Zahl aus README, App und Preset-Hilfen wird hier geprüft; die Messreihen werden neu erzeugt, die Partien stichprobenweise.

Neu gerechnet werden: die Auswahl der 300 Prüfstellungen, alle Suchen daran (Tiefe 4 bis 12), die Knotenzählung bis Tiefe 6 und einige
Partiepaare. Die Knoten bei Tiefe 7 und 8 und die übrigen Partien stehen nur in messung/ (tools/messen.py)."""

from pathlib import Path

import pytest

import nzg_algorithm as A
import nzg_constants as C
import nzg_evaluation as E
from schach_brett import notation
from tools import messen

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def _punkte(n):
    return f"{n:,}".replace(",", ".")


def _fen(stellung):
    return C.STELLUNGEN[stellung][1]


def _reihe(stellung, art, bis=12):
    return A.verlauf_je_tiefe(A.suche(_fen(stellung), art, bis), bis)


def _zuege_je_tiefe(stellung, art):
    return [notation(_fen(stellung), z) for z, _, _ in _reihe(stellung, art)]


# ---------- König und Bauer gegen König ----------


def test_auswahl_der_pruefstellungen():
    assert len(messen.kandidaten()) == 38650 and "38.650" in README
    gespeichert = E.lade("kpk_stellungen.json")
    assert messen.stellungen() == gespeichert
    assert len(gespeichert) == C.KPK_ANZAHL == 300
    for s in gespeichert:
        assert A.urteil(s["fen"]) == "gewonnen" and s["gut"] and s["gut"] == sorted(A.richtige_zuege(s["fen"]))


def test_suchen_an_den_pruefstellungen_sind_neu_gerechnet_dieselben():
    assert messen.kpk_suchen(E.lade("kpk_stellungen.json")) == E.lade("kpk_suchen.json")


def test_zahlen_des_experiments_und_der_readme():
    zeilen = {z["tiefe"]: z for z in E.kpk_zeilen(E.lade("kpk_stellungen.json"), E.lade("kpk_suchen.json"))}
    assert [(zeilen[t]["ohne"], zeilen[t]["schutz"], zeilen[t]["ungeschuetzt"]) for t in C.KPK_TABELLE] == [
        (247, 247, 232), (284, 284, 241), (286, 286, 244)]
    for t in C.KPK_TABELLE:
        z = zeilen[t]
        zeile = (f"| {t} | {z['ohne']} | {z['schutz']} | {z['ungeschuetzt']} | {_punkte(z['ohne_knoten'])} | {_punkte(z['schutz_knoten'])} | "
                 f"{_punkte(z['ungeschuetzt_knoten'])} |")
        assert zeile in README, zeile
    nur_s = [z["nur_schutz_richtig"] for t, z in zeilen.items() if t >= 5]
    assert (min(nur_s), max(nur_s)) == (14, 44) and "14 bis 44" in README
    assert max(z["nur_ungeschuetzt_richtig"] for z in zeilen.values()) == 2 and "höchstens 2" in README
    assert zeilen[4]["schutz"] == zeilen[4]["ungeschuetzt"] == 218
    assert all(z["schutz_wie_ohne"] == 300 for z in zeilen.values())     # mit Schutz bis hierher dieselben Züge wie ohne Null-Zug
    assert zeilen[12]["ungeschuetzt"] - zeilen[6]["ungeschuetzt"] == 12 and zeilen[12]["schutz"] - zeilen[6]["schutz"] == 39
    fehler = [(300 - zeilen[t]["ungeschuetzt"], 300 - zeilen[t]["schutz"]) for t in (6, 12)]
    assert fehler == [(68, 53), (56, 14)] and "von 68 auf 56" in README and "von 53 auf 14" in README
    art, text = E.verdikt_kpk(list(zeilen.values()))
    assert art == "warning" and "Ab Tiefe 5 liegt je Tiefe in 14 bis 44" in text and "höchstens 2" in text


# ---------- Gewöhnliche Stellungen ----------


def test_knoten_bis_tiefe_6_neu_gerechnet():
    import copy

    alt = messen.C.KNOTEN_TIEFEN
    try:
        messen.C.KNOTEN_TIEFEN = (4, 5, 6)
        neu = messen.knoten()
    finally:
        messen.C.KNOTEN_TIEFEN = copy.copy(alt)
    assert neu == E.lade("knoten.json")[:3]


def test_knoten_zahlen_der_readme():
    zeilen = E.knoten_zeilen(E.lade("knoten.json"))
    assert [z["tiefe"] for z in zeilen] == list(C.KNOTEN_TIEFEN)
    assert [E.komma(z["faktor"], 2) for z in zeilen] == ["1,04", "1,21", "1,53", "2,06", "3,25"]
    assert [z["gleicher_zug"] for z in zeilen] == [12, 12, 12, 11, 11]
    for z in zeilen:
        zeile = (f"| {z['tiefe']} | {_punkte(z['ohne'])} | {_punkte(z['mit'])} | {E.komma(z['faktor'], 2)} | "
                 f"{z['gleicher_zug']} von 12 |")
        assert zeile in README, zeile


# ---------- Partien ----------


def test_partien_passen_zu_den_einstellungen_und_zur_readme():
    duelle = E.lade("partien.json")
    assert [{k: d[k] for k in ("name", "a", "b", "knoten")} for d in duelle] == list(C.DUELLE)
    for d in duelle:
        assert len(d["paare"]) == 200
        b = E.bilanz(d["paare"])
        zeile = (f"| {_punkte(d['knoten'])} | {b['siege']} / {b['remis']} / {b['niederlagen']} | {b['elo']:+.0f} "
                 f"({b['von']:+.0f} bis {b['bis']:+.0f}) |")
        assert zeile in README, zeile


@pytest.mark.parametrize("nummer, anzahl", [(0, 8), (1, 1)])
def test_ein_teil_der_partien_liefert_beim_neuen_spielen_dasselbe(nummer, anzahl):
    d = E.lade("partien.json")[nummer]
    assert messen.partien(d, messen.zugfolgen()[:anzahl]) == d["paare"][:anzahl]


# ---------- Stellungen von Hand und Presets ----------


def test_koenig_oder_bauer():
    assert _fen("koenig").rsplit(" ", 4)[0] in README
    assert [notation(_fen("koenig"), z) for z in A.richtige_zuege(_fen("koenig"))] == ["Kc3–d4"]
    assert A.zugzwang("8/8/3k4/8/3K4/5P2/8/8 b - - 1 1")
    ungeschuetzt, schutz = _zuege_je_tiefe("koenig", "ungeschuetzt"), _zuege_je_tiefe("koenig", "schutz")
    assert ungeschuetzt == ["f3–f4"] * 12
    assert schutz[:4] == ["f3–f4"] * 4 and schutz[4:] == ["Kc3–d4"] * 8


def test_der_vorschnelle_bauernzug():
    assert [notation(_fen("vorschnell"), z) for z in sorted(A.richtige_zuege(_fen("vorschnell")))] == ["Kg5–f6", "Kg5–g6"]
    assert _zuege_je_tiefe("vorschnell", "ungeschuetzt") == ["f5–f6"] * 12
    assert all(z in ("Kg5–f6", "Kg5–g6") for z in _zuege_je_tiefe("vorschnell", "schutz")[4:])


def test_der_knoten_nach_dem_koenigszug():
    fen = _fen("koenig")
    nach = A.schachkern.stand(fen, ["c3d4"])["fen"]
    schranke = A.schranke_nach(fen, "c3d4", 6)
    protokolle = {a: A.knoten(nach, a, 5, schranke) for a in C.ARTEN}
    assert schranke == -146 and protokolle["ungeschuetzt"]["wert"] == -144 and protokolle["ohne"]["wert"] == -154
    assert protokolle["ungeschuetzt"]["abbruch"] == "null_zug" and protokolle["schutz"]["null"] is None
    for zahl in ("−1,46", "−1,44", "−1,54"):
        assert zahl in README


def test_zugzwang_im_knoten_ab_tiefe_5():
    fen = _fen("zugzwang")
    assert A.urteil(fen) == "gewonnen" and A.zugzwang(fen) and fen.rsplit(" ", 4)[0] in README
    schranke = A.schranke_fuer(fen)
    falsch = []
    for t in range(C.TIEFE_MIN, C.TIEFE_MAX + 1):
        u, o = A.knoten(fen, "ungeschuetzt", t, schranke), A.knoten(fen, "ohne", t, schranke)
        assert u["abbruch"] == "null_zug" and not any(z["status"] == "gerechnet" for z in u["zeilen"]), t
        if o["wert"] < schranke:
            falsch.append(t)
    assert schranke == -334 and falsch == list(range(5, 13)) and "ab Tiefe 5" in README
    assert (A.knoten(fen, "ungeschuetzt", 8, schranke)["wert"], A.knoten(fen, "ohne", 8, schranke)["wert"]) == (-304, -928)
    assert "−3,04" in README and "−9,28" in README


def test_grenze_der_eingesperrte_laeufer():
    fen = _fen("laeufer")
    assert fen.rsplit(" ", 4)[0] in README
    mit_matt = {a: [t for t, (_, w, _) in enumerate(_reihe("laeufer", a), start=1) if w >= 29000] for a in C.ARTEN}
    assert mit_matt["ohne"][0] == 5 and mit_matt["schutz"][0] == 11 and mit_matt["ungeschuetzt"][0] == 11
    assert "ab Tiefe 5" in README and "erst ab Tiefe 11" in README
    assert _zuege_je_tiefe("laeufer", "schutz")[5] == "Ta2–a8" and _zuege_je_tiefe("laeufer", "ohne")[5] == "Kg4–f3"
    nach = A.schachkern.stand(fen, ["g4f3"])["fen"]
    schranke = A.schranke_nach(fen, "g4f3", 6)
    cut = A.knoten(nach, "schutz", 5, schranke)
    assert cut["abbruch"] == "null_zug" and A.knoten(nach, "ohne", 5, schranke)["wert"] < -29000


def test_mittelspiel_preset():
    ohne, mit = _reihe("mittelspiel", "ohne", 6)[-1], _reihe("mittelspiel", "schutz", 6)[-1]
    assert ohne[0] == mit[0] and (ohne[2], mit[2]) == (713649, 141543)
    assert 4.5 < ohne[2] / mit[2] < 5.5       # „rund einem Fünftel“


def test_zugzwang_zaehlung_in_der_readme():
    assert "160" in README and "331.352" in README and "222.564" in README
