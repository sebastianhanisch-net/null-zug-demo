"""Jeder Zweig der Verdikte mit Werten von Hand; Elo-Rechnung und Schreibweisen an einfachen Fällen."""

import pytest

import nzg_evaluation as E


def _erg(ohne=("a", None, 100, 1000), schutz=("a", None, 100, 500), ungeschuetzt=("a", None, 100, 500)):
    return {"ohne": ohne, "schutz": schutz, "ungeschuetzt": ungeschuetzt}


def test_schwarz_verloren_und_weiss_remis():
    art, text = E.verdikt("b", "gewonnen", _erg(), 5)
    assert art == "info" and "Schwarz ist hier verloren" in text
    art, text = E.verdikt("w", "remis", _erg(), 5)
    assert art == "info" and "remis" in text


def test_ohne_schutz_verschenkt():
    art, text = E.verdikt("w", "gewonnen", _erg(("K", True, 1, 9), ("K", True, 1, 9), ("B", False, 1, 5)), 6)
    assert art == "warning" and "spielt sie bei Tiefe 6 B und verschenkt den Gewinn" in text and "spielt sie K" in text


def test_schwarz_verschenkt_das_remis():
    art, text = E.verdikt("b", "remis", _erg(("K", True, 1, 9), ("K", True, 1, 9), ("B", False, 1, 5)), 6)
    assert art == "warning" and "verschenkt das Remis" in text


def test_beide_behalten_den_gewinn():
    art, text = E.verdikt("w", "gewonnen", _erg(("K", True, 1, 900), ("K", True, 1, 900), ("B", True, 1, 300)), 6)
    assert art == "success" and "300 statt 900 Knoten (Faktor 3,0 gespart)" in text


def test_nur_ohne_schutz_richtig_ist_eine_ausnahme():
    art, text = E.verdikt("w", "gewonnen", _erg(("B", False, 1, 9), ("B", False, 1, 9), ("K", True, 1, 5)), 6)
    assert art == "info" and "nur die Fassung ohne Schutz" in text


def test_keine_fassung_mit_null_zug_richtig():
    art, text = E.verdikt("w", "gewonnen", _erg(("K", True, 1, 9), ("B", False, 1, 9), ("B", False, 1, 5)), 6)
    assert art == "info" and "ohne Null-Zug aber schon (K)" in text
    art, text = E.verdikt("w", "gewonnen", _erg(("B", False, 1, 9), ("B", False, 1, 9), ("B", False, 1, 5)), 6)
    assert art == "info" and "Auch ohne Null-Zug nicht" in text


def test_matt_uebersehen_und_gefunden():
    art, text = E.verdikt("w", None, _erg(("M", None, 29995, 9), ("Q", None, 500, 5), ("Q", None, 500, 5)), 6)
    assert art == "warning" and "Matt in 3" in text and "Der Schutz greift nur" in text
    art, text = E.verdikt("w", None, _erg(("M", None, 29995, 900), ("M", None, 29995, 300), ("M", None, 29995, 300)), 6)
    assert art == "success" and "findet sie bei Tiefe 6 das Matt" in text


def test_gewoehnliche_stellung():
    art, text = E.verdikt("w", None, _erg(("a", None, 10, 1000), ("a", None, 10, 250)), 5)
    assert art == "success" and "250 statt 1.000 Knoten (Faktor 4,0 gespart)" in text
    art, text = E.verdikt("w", None, _erg(("a", None, 10, 1000), ("b", None, 20, 250)), 5)
    assert art == "info" and "kein richtiges Urteil" in text
    assert "hier nichts gespart" in E.verdikt("w", None, _erg(("a", None, 10, 100), ("a", None, 10, 120)), 5)[1]
    assert "gleich viele Knoten" in E.verdikt("w", None, _erg(("a", None, 10, 100), ("a", None, 10, 100)), 5)[1]


# ---------- Lupe ----------


def _k(wert, null=None, abbruch="", knoten=10):
    return {"wert": wert, "null": null, "abbruch": abbruch, "knoten": knoten}


def test_lupe_falscher_abbruch_ohne_schutz():
    k = {"ohne": _k(-900, knoten=70), "schutz": _k(-900, knoten=70), "ungeschuetzt": _k(-300, (3, -300), "null_zug", 18)}
    art, text = E.lupe_verdikt(-334, k, True)
    assert art == "warning" and "mindestens -3,00" in text and "höchstens -9,00" in text and "-3,34" in text
    assert "ohne Schutz" in text and "Zugzwang" in text


def test_lupe_falscher_abbruch_auch_mit_schutz_und_matt():
    cut = _k(-325, (1, -325), "null_zug")
    art, text = E.lupe_verdikt(-737, {"ohne": _k(-29995), "schutz": cut, "ungeschuetzt": cut}, False)
    assert art == "warning" and "in 2 Zügen matt gesetzt" in text and "Auch mit Schutz" in text and "Zugzwang" not in text


def test_lupe_abbruch_zu_recht():
    cut = _k(-90, (2, -90), "null_zug", 707)
    art, text = E.lupe_verdikt(-90, {"ohne": _k(-7, knoten=6446), "schutz": cut, "ungeschuetzt": cut}, False)
    assert art == "success" and "707 statt 6.446 Knoten" in text


def test_lupe_ohne_probe_und_probe_ohne_abbruch():
    art, text = E.lupe_verdikt(0, {a: _k(5) for a in ("ohne", "schutz", "ungeschuetzt")}, False)
    assert art == "info" and "keine Probe" in text
    k = {"ohne": _k(-50), "schutz": _k(-50), "ungeschuetzt": _k(-50, (1, -80))}
    art, text = E.lupe_verdikt(0, k, False)
    assert art == "info" and "nicht für einen Abbruch" in text


@pytest.mark.parametrize("wert, text", [(0, "0,00"), (146, "+1,46"), (-9, "-0,09"), (-29995, "wird in 2 matt"), (29994, "Matt in 3")])
def test_genaue_werte(wert, text):
    assert E.genau(wert) == text


def test_mattwerte_vom_knoten_aus():
    assert E.vom_knoten(-29995) == -29996 and E.vom_knoten(29994) == 29995 and E.vom_knoten(-144) == -144


def test_antwort_nennt_die_schranke_in_der_richtigen_richtung():
    assert E.antwort(-144, -146) == "ja, mindestens -1,44" and E.antwort(-154, -146) == "nein, höchstens -1,54"
    assert E.antwort(-29995, -700) == "nein, wird in 2 matt"


# ---------- Messreihen ----------


def test_kpk_zeilen_zaehlen_beide_richtungen():
    stellungen = [{"gut": ["x"]}, {"gut": ["y", "z"]}, {"gut": ["x"]}]
    suchen = {
        "ohne": {"zuege": {"4": ["x", "y", "x"]}, "knoten": {"4": 30}},
        "schutz": {"zuege": {"4": ["x", "y", "a"]}, "knoten": {"4": 30}},
        "ungeschuetzt": {"zuege": {"4": ["a", "z", "x"]}, "knoten": {"4": 15}},
    }
    z = E.kpk_zeilen(stellungen, suchen)[0]
    assert (z["ohne"], z["schutz"], z["ungeschuetzt"], z["ungeschuetzt_knoten"]) == (3, 2, 2, 5)
    assert (z["nur_schutz_richtig"], z["nur_ungeschuetzt_richtig"], z["schutz_wie_ohne"]) == (1, 1, 2)


def test_knoten_zeilen_nehmen_den_median_je_stellung():
    z = E.knoten_zeilen([{"tiefe": 5, "ohne": [100, 300, 200], "mit": [50, 100, 200], "gleicher_zug": 3, "gleicher_wert": 3}])[0]
    assert z["faktor"] == 2 and z["ohne"] == 600 and z["mit"] == 350 and z["n"] == 3


def test_bilanz_zaehlt_partien():
    b = E.bilanz(["22", "11", "00", "21"])
    assert (b["partien"], b["siege"], b["remis"], b["niederlagen"]) == (8, 3, 3, 2)
    assert b["von"] < b["elo"] < b["bis"]


def test_verdikt_partien_alle_drei_faelle():
    offen = {"paare": ["20", "02", "11", "11"], "knoten": 8000}
    klar = {"paare": ["22", "21", "22", "12"] * 10, "knoten": 8000}
    assert "kein Nutzen nachweisbar" in E.verdikt_partien([offen, offen])[1]
    assert E.verdikt_partien([klar, klar])[0] == "success"
    assert "Nicht jede der beiden" in E.verdikt_partien([klar, offen])[1]


def test_zeichen():
    assert (E.zeichen(True), E.zeichen(False), E.zeichen(None)) == (" ✓", " ✗", "")
