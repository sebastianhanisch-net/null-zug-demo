"""Kennzahlen und Verdikte (reine Funktionen) sowie das Lesen der vorab gerechneten Messreihen."""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

import nzg_constants as C
from schach_wert import MATT_GRENZE, ist_matt, matt_in, wert_text, zahl

MESSUNG = Path(__file__).resolve().parent / "messung"


def lade(name: str):
    return json.loads((MESSUNG / name).read_text(encoding="utf-8"))


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def zeichen(haelt: bool | None) -> str:
    """Kurzzeichen hinter einem Zug in Tabellen."""
    return "" if haelt is None else " ✓" if haelt else " ✗"


# ---------- Kernfrage zur Stellung ----------


def _vergleich_knoten(ohne: int, mit: int) -> str:
    if mit < ohne:
        return f"{zahl(mit)} statt {zahl(ohne)} Knoten (Faktor {komma(ohne / mit)} gespart)"
    if mit > ohne:
        return f"{zahl(mit)} statt {zahl(ohne)} Knoten (hier nichts gespart)"
    return f"gleich viele Knoten ({zahl(mit)})"


def verdikt(seite: str, urteil: str | None, ergebnisse: dict[str, tuple], tiefe: int) -> tuple[str, str]:
    """(Art, Text). `ergebnisse[art]` = (Schreibweise des Zugs, hält er das Urteil (oder None), Wert, Knoten);
    `urteil`: "gewonnen"/"remis" aus der Rückwärtsrechnung oder None außerhalb davon; `seite`: "w" oder "b" am Zug."""
    (zo, ho, wo, ko), (zs, hs, ws, ks), (zu, hu, _, ku) = (ergebnisse[a] for a in C.ARTEN)
    if urteil == "gewonnen" and seite == "b":
        return "info", ("Die Rückwärtsrechnung sagt: Schwarz ist hier verloren, gleich wie er zieht. Zu verschenken gibt es nichts; "
                        "interessant ist der Knoten darunter („Ein Knoten unter der Lupe“).")
    if urteil == "remis" and seite == "w":
        return "info", "Die Rückwärtsrechnung sagt: remis. Es gibt hier keinen Gewinn, den ein Zug verschenken könnte."
    if urteil is not None:
        ziel = "den Gewinn" if seite == "w" else "das Remis"
        if not hu and hs:
            return "warning", (f"Ohne Schutz spielt sie bei Tiefe {tiefe} {zu} und verschenkt {ziel}. Mit Schutz spielt sie {zs} und "
                               f"behält {ziel}. Genau dafür gibt es den Schutz: keine Probe im reinen Bauernendspiel.")
        if hu and hs:
            return "success", (f"Bei Tiefe {tiefe} behalten beide Fassungen {ziel} (ohne Schutz {zu}, mit Schutz {zs}). Ohne Schutz braucht "
                               f"sie dafür {_vergleich_knoten(ks, ku)}. Dass es hier gut geht, heißt nicht, dass es immer gut geht.")
        if hu:
            return "info", (f"Hier behält bei Tiefe {tiefe} nur die Fassung ohne Schutz {ziel} ({zu}), mit Schutz spielt sie {zs}. In den "
                            "300 Prüfstellungen unten ist das selten, kommt aber vor.")
        return "info", (f"Bei Tiefe {tiefe} behält keine der beiden Fassungen mit Null-Zug {ziel}"
                        + (f", ohne Null-Zug aber schon ({zo})." if ho else ". Auch ohne Null-Zug nicht: Dafür ist die Suche hier zu flach."))
    matt_ohne, matt_schutz = wo >= MATT_GRENZE, ws >= MATT_GRENZE
    if matt_ohne and not matt_schutz:
        return "warning", (f"Ohne Null-Zug sieht sie bei Tiefe {tiefe} {zo} mit {wert_text(wo)}, mit Null-Zug und Schutz nicht (sie spielt "
                           f"{zs}, {wert_text(ws)}). Der Schutz greift nur, wenn die Seite, die aussetzen würde, außer Bauern und König keine Figur hat.")
    if matt_ohne and matt_schutz:
        return "success", f"Ohne und mit Null-Zug findet sie bei Tiefe {tiefe} das Matt; mit Schutz braucht sie {_vergleich_knoten(ko, ks)}."
    if zo == zs:
        return "success", (f"Bei Tiefe {tiefe} spielt sie mit und ohne Null-Zug denselben Zug ({zo}); mit Schutz braucht sie "
                           f"{_vergleich_knoten(ko, ks)}.")
    return "info", (f"Bei Tiefe {tiefe} spielt sie ohne Null-Zug {zo} ({wert_text(wo)}), mit Schutz {zs} ({wert_text(ws)}). Welcher Zug "
                    "besser ist, lässt sich hier nicht nachrechnen: Außerhalb der Rückwärtsrechnung gibt es kein richtiges Urteil.")


# ---------- Ein Knoten unter der Lupe ----------


def probe_abgebrochen(knoten: dict) -> bool:
    return knoten["abbruch"] == "null_zug"


def vom_knoten(wert: int) -> int:
    """Der Knoten liegt einen Halbzug unter der Wurzel des Protokolls: Mattwerte von ihm aus zählen."""
    if not ist_matt(wert):
        return wert
    return wert + 1 if wert > 0 else wert - 1


def genau(wert: int) -> str:
    """Wert mit zwei Nachkommastellen (hier kann die Antwort an wenigen Hundertsteln hängen)."""
    if ist_matt(wert):
        n = matt_in(vom_knoten(wert))
        return f"Matt in {n}" if n > 0 else f"wird in {-n} matt"
    return "0,00" if wert == 0 else f"{wert / 100:+.2f}".replace(".", ",")


def antwort(wert: int, schranke: int) -> str:
    """Antwort eines Knotens mit Nullfenster: Er liefert nur eine Schranke."""
    ja = wert >= schranke
    if ist_matt(wert):
        return f"{'ja' if ja else 'nein'}, {genau(wert)}"
    return f"ja, mindestens {genau(wert)}" if ja else f"nein, höchstens {genau(wert)}"


def lupe_verdikt(schranke: int, knoten: dict[str, dict], zugzwang: bool) -> tuple[str, str]:
    """(Art, Text) zum Knoten: `knoten[art]` ist das Protokoll je Suchart, `zugzwang` das Urteil der Rückwärtsrechnung.
    Maßstab ist die Antwort der Suche ohne Null-Zug bei gleicher Tiefe."""
    ohne = knoten["ohne"]["wert"]
    richtig = ohne >= schranke
    falsch = [a for a in ("schutz", "ungeschuetzt") if probe_abgebrochen(knoten[a]) and not richtig]
    zusatz = (" Die Rückwärtsrechnung bestätigt den Zugzwang: Dürfte die Seite am Zug aussetzen, stünde sie besser als mit jedem Zug."
              if zugzwang else "")
    if falsch:
        wer = ("Auch mit Schutz: Die Seite am Zug hat noch eine Figur, also läuft die Probe."
               if "schutz" in falsch else "Passiert ist das ohne Schutz; mit Schutz läuft die Probe hier nicht.")
        voll = (f"wird die Seite am Zug in {-matt_in(vom_knoten(ohne))} Zügen matt gesetzt" if ist_matt(ohne) and ohne < 0
                else f"ist die Stellung höchstens {genau(ohne)} wert")
        return "warning", (f"Falscher Abbruch: Die Probe sagt „mindestens {genau(knoten[falsch[0]]['wert'])}“ und rechnet keinen Zug. "
                           f"Alle Züge gerechnet, {voll}, also unter der Frage nach {genau(schranke)}. {wer}{zusatz}")
    abgebrochen = [a for a in ("schutz", "ungeschuetzt") if probe_abgebrochen(knoten[a])]
    if abgebrochen:
        k = knoten[abgebrochen[0]]["knoten"]
        kippen = " Tiefer gerechnet kann die Antwort kippen." if zugzwang else ""
        return "success", (f"Bei dieser Tiefe hat die Probe recht: Auch alle Züge gerechnet lautet die Antwort „ja“. Sie braucht dafür {zahl(k)} statt "
                           f"{zahl(knoten['ohne']['knoten'])} Knoten.{zusatz}{kippen}")
    if all(knoten[a]["null"] is None for a in ("schutz", "ungeschuetzt")):
        return "info", ("Hier läuft keine Probe: Sie braucht unter anderem eine Bewertung mindestens auf der Höhe der Frage, kein Schach, Tiefe 3 "
                        f"oder mehr und, mit Schutz, eine Figur außer Bauern und König.{zusatz}")
    return "info", f"Die Probe reicht hier nicht für einen Abbruch, also werden an diesem Knoten die Züge gerechnet.{zusatz}"


# ---------- Messreihen ----------


def richtig(stellungen: list[dict], zuege: list[str]) -> int:
    return sum(z in s["gut"] for s, z in zip(stellungen, zuege))


def kpk_zeilen(stellungen: list[dict], suchen: dict) -> list[dict]:
    """Je Tiefe: richtige Züge und mittlere Knoten je Stellung für die drei Sucharten; dazu, wie oft nur eine der beiden richtig liegt."""
    n = len(stellungen)
    out = []
    for t in suchen["ohne"]["zuege"]:
        zeile = {"tiefe": int(t), "n": n}
        for art in C.ARTEN:
            zeile[art] = richtig(stellungen, suchen[art]["zuege"][t])
            zeile[f"{art}_knoten"] = suchen[art]["knoten"][t] // n
        paare = list(zip(stellungen, suchen["schutz"]["zuege"][t], suchen["ungeschuetzt"]["zuege"][t]))
        zeile["nur_schutz_richtig"] = sum(g in s["gut"] and u not in s["gut"] for s, g, u in paare)
        zeile["nur_ungeschuetzt_richtig"] = sum(u in s["gut"] and g not in s["gut"] for s, g, u in paare)
        zeile["schutz_wie_ohne"] = sum(a == b for a, b in zip(suchen["ohne"]["zuege"][t], suchen["schutz"]["zuege"][t]))
        out.append(zeile)
    return out


def knoten_zeilen(daten: list[dict]) -> list[dict]:
    return [
        {"tiefe": z["tiefe"], "ohne": sum(z["ohne"]), "mit": sum(z["mit"]), "n": len(z["ohne"]),
         "faktor": statistics.median(a / b for a, b in zip(z["ohne"], z["mit"])),
         "gleicher_zug": z["gleicher_zug"], "gleicher_wert": z["gleicher_wert"]}
        for z in daten
    ]


def bilanz(paare: list[str]) -> dict:
    """Siege, Remis, Niederlagen und Elo-Unterschied aus Sicht der ersten Einstellung. Jedes Paar sind zwei Partien derselben Eröffnung mit
    getauschten Farben, je in halben Punkten; der Fehlerbereich (95 %) rechnet mit dem Mittel je Paar."""
    ergebnisse = [(int(p[0]), int(p[1])) for p in paare]
    alle = [x for p in ergebnisse for x in p]
    mittel = [(a + b) / 4 for a, b in ergebnisse]
    n = len(mittel)
    m = sum(mittel) / n
    se = math.sqrt(sum((x - m) ** 2 for x in mittel) / (n - 1) / n)

    def elo(s: float) -> float:
        return -400 * math.log10(1 / min(0.999, max(0.001, s)) - 1)

    return {
        "partien": len(alle), "siege": alle.count(2), "remis": alle.count(1), "niederlagen": alle.count(0),
        "elo": elo(m), "von": elo(m - 1.96 * se), "bis": elo(m + 1.96 * se),
    }


def verdikt_kpk(zeilen: list[dict]) -> tuple[str, str]:
    """Die erste Tiefe der Tabelle ist die kleinste, bei der sich die Fassungen unterscheiden."""
    verschieden = [z for z in zeilen if z["schutz"] != z["ungeschuetzt"]]
    erste, letzte = verschieden[0], zeilen[-1]
    nur_s = [z["nur_schutz_richtig"] for z in verschieden]
    nur_u = max(z["nur_ungeschuetzt_richtig"] for z in verschieden)
    return "warning", (f"Bei Tiefe {letzte['tiefe']} zieht die Fassung ohne Schutz in {letzte['ungeschuetzt']} von {letzte['n']} Stellungen "
                       f"richtig, mit Schutz in {letzte['schutz']}. Sie rechnet dafür im Mittel {zahl(letzte['ungeschuetzt_knoten'])} statt "
                       f"{zahl(letzte['schutz_knoten'])} Knoten: weniger Arbeit, aber öfter falsch. Ab Tiefe {erste['tiefe']} liegt je Tiefe in "
                       f"{min(nur_s)} bis {max(nur_s)} Stellungen nur die Fassung mit Schutz richtig, umgekehrt in höchstens {nur_u}.")


def verdikt_knoten(zeilen: list[dict]) -> tuple[str, str]:
    erste, letzte = zeilen[0], zeilen[-1]
    return "info", (f"In den {letzte['n']} gewöhnlichen Stellungen spart der Null-Zug bei größerer Tiefe mehr: im Median Faktor {komma(erste['faktor'], 2)} bei "
                    f"Tiefe {erste['tiefe']}, {komma(letzte['faktor'], 2)} bei Tiefe {letzte['tiefe']}. Bei Tiefe {letzte['tiefe']} spielt "
                    f"sie in {letzte['gleicher_zug']} von {letzte['n']} Stellungen denselben Zug.")


def nachweisbar(b: dict) -> bool:
    return b["von"] > 0 or b["bis"] < 0


def verdikt_partien(duelle: list[dict]) -> tuple[str, str]:
    teile = []
    for d in duelle:
        b = bilanz(d["paare"])
        teile.append(f"bei {zahl(d['knoten'])} Knoten je Zug {b['elo']:+.0f} Elo (95-%-Bereich {b['von']:+.0f} bis {b['bis']:+.0f})")
    text = "Volle Engine mit gegen ohne Null-Zug: " + ", ".join(teile) + "."
    if not any(nachweisbar(bilanz(d["paare"])) for d in duelle):
        return "info", text + " Der Bereich schließt jeweils die Null ein: In diesen Partien ist kein Nutzen nachweisbar."
    if all(bilanz(d["paare"])["von"] > 0 for d in duelle):
        return "success", text + " In beiden Messungen gewinnt die Fassung mit Null-Zug."
    return "info", text + " Nicht jede der beiden Messungen zeigt einen Unterschied."
