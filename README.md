# Null-Zug: wann schon Nichtstun reicht und wann das schiefgeht – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-null-zug-demo.streamlit.app/)**

Siebtes Stück der Reihe **Schachengine** („Konzepte“) für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Die Reihe baut eine
kleine Engine Stück für Stück auf. Hier geht es darum, ganze Teile der Suche wegzulassen, ohne sie zu rechnen.

## Warum dieses Problem

An den meisten Stellungen muss eine Suche nur klären, ob sie für die Seite am Zug mindestens so viel wert ist, wie diese anderswo schon hat. Reicht es selbst dann,
wenn man den Gegner **zweimal hintereinander** ziehen lässt, darf die Suche annehmen, dass die Antwort „ja“ ist.
**Kernfrage:** Was, wenn Nichtstun schon reicht, und wann geht das schief?

## Modell

Der **Null-Zug** ist ein Aussetzen, das im Schach nicht erlaubt ist, als Probe aber gerechnet werden darf. Die Probe läuft mit verkürzter Tiefe
(Kürzung 2 + Tiefe/4, ganzzahlig). Bejaht schon sie die Frage, endet der Knoten, ohne dass ein Zug gerechnet wird. Der Schluss setzt voraus, dass es einen
Zug gibt, der mindestens so gut ist wie Aussetzen. Im **Zugzwang** ist das falsch. Der übliche **Schutz**: keine Probe, wenn die Seite am Zug außer Bauern
und König keine Figur hat. Einzelheiten im Expander „📐 Mathematische Formulierung“.

## Methodik

- **Rechenkern** `schachkern` in Rust, derselbe wie in den anderen Stücken. Verglichen werden drei Suchen mit derselben Bewertung: ohne Null-Zug, mit
  geschütztem und mit ungeschütztem Null-Zug. Bei allen dreien an: Ruhesuche (Schlagfolgen zu Ende rechnen), Zugsortierung, Merktabelle und Nullfenster (eine Frage „mindestens so viel?“ statt eines genauen Werts).
- **Richtiges Urteil:** eine eigene **Rückwärtsrechnung** in Python (`tools/kpk.py`) für König und Bauer gegen König, mit Dame und Turm für die
  Umwandlung: 331.352 legale Stellungen mit Bauer, davon 222.564 für Weiß gewonnen. In 160 Stellungen mit Schwarz am Zug verliert Schwarz nur, weil er ziehen
  muss. Die 50-Züge-Regel bleibt außer Betracht.

## Befunde (gemessen, keine Behauptungen)

**Von Hand:** In `8/8/3k4/8/8/2K2P2/8/8 w` gewinnt nur Kc3–d4. Ohne Schutz zieht die Engine bei jeder Tiefe von 1 bis 12 den Bauern (f3–f4; bis Tiefe 4 tut das auch die Suche ohne
Null-Zug), mit Schutz ab Tiefe 5 den König. Unter der Lupe (Tiefe 6, Knoten nach Kc3–d4): Die Frage ist, ob Schwarz mindestens −1,46 hält. Die Probe ohne Schutz
sagt −1,44 und bricht ab; alle Züge gerechnet, sind es höchstens −1,54.

**Zugzwang im Knoten:** In `4k3/8/3PK3/8/8/8/8/8 b` bricht die ungeschützte Suche bei jeder Tiefe von 3 bis 12 ab, ohne einen Zug zu rechnen. Gemessen an
der Suche ohne Null-Zug ist der Abbruch ab Tiefe 5 falsch (bei Tiefe 8: Probe −3,04, alle Züge gerechnet −9,28).

**Wie oft verschenkt die ungeschützte Fassung den Gewinn?** 300 Stellungen König und Bauer gegen König mit Weiß am Zug, zufällig (SplitMix64) aus 38.650
gewonnenen Stellungen gewählt, in denen mindestens ein Zug den Gewinn verschenkt (eine Umwandlung in Läufer oder Springer allein zählt nicht). Richtig
heißt: Der Zug der Engine behält den Gewinn. Knoten im Mittel je Stellung:

| Tiefe | ohne Null-Zug richtig | mit Schutz richtig | ohne Schutz richtig | Knoten ohne | Knoten mit Schutz | Knoten ohne Schutz |
|---|---|---|---|---|---|---|
| 6 | 247 | 247 | 232 | 1.631 | 1.631 | 958 |
| 9 | 284 | 284 | 241 | 23.934 | 23.758 | 7.061 |
| 12 | 286 | 286 | 244 | 153.278 | 153.867 | 25.583 |

- Mit Schutz zieht sie in diesem Satz bei jeder Tiefe von 4 bis 12 wie ohne Null-Zug: Vor der Umwandlung hat keine Seite eine Figur; erst danach kommen Proben vor, und sie ändern hier keinen Zug.
- Bei Tiefe 4 sind alle drei in denselben 218 Stellungen richtig. Ab Tiefe 5 liegt je Tiefe in 14 bis 44 Stellungen nur die Fassung mit Schutz richtig, umgekehrt
  in höchstens 2.
- Mehr Tiefe heilt den Fehler kaum: Von Tiefe 6 auf 12 sinkt die Zahl der falschen Züge ohne Schutz von 68 auf 56, mit Schutz von 53 auf 14.
- Die Messung trennt nicht, wie viele dieser Fehler vom Zugzwang kommen und wie viele davon, dass die verkürzte Probe nicht weit genug sieht.

**Was spart der Null-Zug in gewöhnlichen Stellungen?** Zwölf feste Stellungen, Knoten zusammengezählt (mit allen flacheren Tiefen davor), ohne gegen mit
(geschütztem) Null-Zug; Faktor im Median je Stellung:

| Tiefe | ohne Null-Zug | mit Null-Zug | Faktor | gleicher Zug |
|---|---|---|---|---|
| 4 | 139.503 | 126.675 | 1,04 | 12 von 12 |
| 5 | 583.796 | 466.025 | 1,21 | 12 von 12 |
| 6 | 2.419.075 | 1.351.848 | 1,53 | 12 von 12 |
| 7 | 8.811.270 | 4.042.832 | 2,06 | 11 von 12 |
| 8 | 39.515.586 | 10.731.622 | 3,25 | 11 von 12 |

**Was bringt er im Spiel?** Volle Engine mit gegen ohne Null-Zug, je 200 Eröffnungen mit getauschten Farben (400 Partien), feste Knotenzahl je Zug. Elo-
Unterschied aus Sicht der Seite mit Null-Zug, mit 95-%-Bereich:

| Knoten je Zug | Siege / Remis / Niederlagen | Elo |
|---|---|---|
| 8.000 | 158 / 101 / 141 | +15 (-13 bis +43) |
| 50.000 | 140 / 128 / 132 | +7 (-19 bis +33) |

In diesen Partien ist **kein Nutzen nachweisbar**: Beide Bereiche schließen die Null ein. Die Knotenzahlen oben sind ohne die späteren Techniken gemessen; was der Null-Zug in der vollen Engine an Knoten spart, ist nicht gemessen. Warum sich die oben (ohne die späteren Techniken) gesparten Knoten hier nicht in messbares Elo übersetzen, ist
nicht untersucht. „Volle Engine“ heißt: mit allen Suchtechniken der Reihe, auch den späteren, und der Bewertung von Hand (ohne gelernte Gewichte und Netz). Die Elo-Zahlen vergleichen zwei Einstellungen derselben Engine
bei diesen Knotenzahlen; über die Spielstärke gegen Menschen oder andere Programme sagen sie nichts.

Alle Messreihen erzeugen `python tools/kpk.py` und `python tools/messen.py` (Partien: `python tools/messen.py partien`); `tests/test_claims.py` prüft die
Zahlen.

## Ehrliche Grenzen

- **Der Schutz reicht nicht immer.** In `7b/6p1/6P1/8/6K1/8/R7/6k1 w` erzwingt Kg4–f3 das Matt in 3 (mit eigenem Mattlöser bestätigt). Schwarz hat einen
  Läufer, den sein eigener Bauer einsperrt: Der Schutz lässt die Probe zu. Ohne Null-Zug findet die Suche das Matt ab Tiefe 5, mit Null-Zug und Schutz
  erst ab Tiefe 11. Die Stellung ist von Hand gebaut und sagt nichts darüber, wie oft das in Partien vorkommt.
- Die **Kürzung** ist fest (2 + Tiefe/4). Andere Kürzungen, eine Nachprüfung der Probe und Stockfishs zusätzliche Bedingungen sind nicht gebaut.
- Das Urteil „richtig“ gibt es nur im Endspiel König und Bauer (oder eine Figur) gegen König; in anderen Stellungen zeigt die Demo nur Zug, Wert und Knoten.
- Die Zahlen gelten für die Bewertung dieser Reihe, die genannten Tiefen, Knotenzahlen und Stellungen.

## Verifikation

- **Orakel** (`tests/test_oracle_nullzug.py`): Die Tabellen der Rückwärtsrechnung werden neu gerechnet; ein zweiter Zuggenerator (`tests/schach_ref.py`)
  prüft an zufälligen Stellungen, dass „gewonnen“ genau dann gilt, wenn die Züge es hergeben. Für Dame und Turm prüft er außerdem am Rang (der Runde
  der Erkennung), dass sich kein Kreis selbst als Gewinn bestätigt; bei der Bauerntabelle ist der Rang für Weiß am Zug nicht geprüft.
- **Messreihen:** Die Auswahl der 300 Stellungen und alle Suchen daran werden im Test neu gerechnet, die Knotenzählung bis Tiefe 6 ebenso, von den Partien
  ein Teil.
- **Oberfläche:** AppTest für die Stellungen, jedes Preset, die Lupe, jeden Knopf, Spielen bis zum Matt und den Permalink.

## Quellen

- [Stockfish, search.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp): Null-Zug nur in
  erwarteten Schnittknoten, nicht ohne Figuren außer Bauern, Mattwerte werden nicht übernommen, Nachprüfung erst ab Tiefe 16.
- O. David-Tabibi und N. Netanyahu, [Verified Null-Move Pruning](https://arxiv.org/abs/0808.1125): das übliche Verfahren, sein Versagen im Zugzwang und
  eine nachprüfende Variante.
- Schachfiguren: Satz „cburnett“ von Colin M.L. Burnett, der Standard auf Lichess, genutzt unter BSD-Lizenz
  ([figuren/LICENSE.txt](figuren/LICENSE.txt)).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `nzg_algorithm.py` | Anbindung an den Rechenkern, Nachschlagen des richtigen Urteils |
| `nzg_constants.py` | Stellungen, Regler, Presets, Messvorgaben |
| `nzg_evaluation.py` | Verdikte, Zählungen, Elo-Rechnung, Messreihen lesen |
| `nzg_presets.py`, `nzg_layout.py`, `nzg_visualization.py` | Permalink und Presets, fester Kopf, Diagramm |
| `schach_brett.py`, `schach_pdf.py`, `schach_wert.py` | Brett, Zugschreibweise, PDF, Werte als Text |
| `tools/kpk.py`, `tools/messen.py`, `messung/` | Rückwärtsrechnung, Messreihen und ihre Ergebnisse |
| `figuren/` | die zwölf Figuren als SVG, mit Lizenz |
| `modul_frisch.py` | lädt geänderte Hilfsmodule in der Cloud neu |
| `tests/` | Tests, darin `schach_ref.py` als zweiter Zuggenerator |

## Bewusst nicht umgesetzt

Nachprüfsuche, einstellbare Kürzung und eigene Stellungen als FEN.

## Lokal ausführen

Der Rechenkern kommt unter Linux als fertiges Wheel aus `requirements.txt`. Unter Windows und macOS vorher aus den Quellen des Kerns bauen
(Rust und maturin nötig).

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und Rust.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
