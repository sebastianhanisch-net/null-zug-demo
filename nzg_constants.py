"""Einstellungen, Stellungen und Messvorgaben der Demo „Null-Zug“."""

START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

BASIS = "qs,order,tt,pvs,eval=full"            # Suche ohne Null-Zug
ARTEN = ("ohne", "schutz", "ungeschuetzt")
EINSTELLUNG = {"ohne": BASIS, "schutz": BASIS + ",nmp", "ungeschuetzt": BASIS + ",nmp,nmp_unsafe"}
NAMEN = {"ohne": "Ohne Null-Zug", "schutz": "Null-Zug mit Schutz", "ungeschuetzt": "Null-Zug ohne Schutz"}
KURZ = {"ohne": "Ohne Null-Zug", "schutz": "Mit Schutz", "ungeschuetzt": "Ohne Schutz"}

# Zwölf feste Stellungen für die Knotenzählung (dieselben wie in den anderen Stücken der Reihe).
ZWOELF = (
    START,
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
    "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",
    "rnb1kbn1/pp1ppppr/1q6/7p/2pNP2P/5P2/PPPP2P1/RNBQKB1R w KQq - 3 1",
    "rnbqkbnr/1pppp3/p4p2/5Ppp/2P5/1P6/P2PP1PP/RNBQKBNR w KQkq - 0 1",
    "rnbqkbn1/ppp1p1pr/3p1p2/1P5p/8/P1P2N2/3PPPPP/RNBQKB1R w KQq - 0 1",
    "rn1qkbnr/pb1pppp1/2p4p/7Q/1pP1P2P/N7/PP1P1PP1/R1B1KBNR w KQkq - 2 1",
    "1rbqkbnr/ppp3pp/2n5/3ppp2/7P/1P4P1/P1PPPP1R/RNBQKBN1 w Qk - 1 1",
    "rnb1kbnr/pppp1pp1/4p2p/8/1P1q4/P2P2PN/2P1PP1P/RNBQKB1R w KQkq - 1 1",
    "r1b1kb1r/pppp1pp1/2n4n/4p1qp/1P3N2/2P3P1/P2PPP1P/RNBQKB1R w KQkq - 1 1",
    "rnbqkbnr/1p3pp1/p1ppp2p/7P/6P1/1PP5/P2PPP2/RNBQKBNR w KQkq - 0 1",
)

# Endspiel König und Bauer gegen König: Prüfstellungen und Tiefen der Messung
KPK_ANZAHL, KPK_SEED = 300, 5
KPK_TIEFEN = tuple(range(4, 13))
KPK_TABELLE = (6, 9, 12)
KNOTEN_TIEFEN = (4, 5, 6, 7, 8)

VOLL = "qs,order,tt,pvs,asp,nmp,lmr,chk,prune,see,eval=full,ttbits=16"     # alle Suchtechniken der Reihe, Bewertung von Hand
DUELLE = (
    {"name": "Volle Engine mit gegen ohne Null-Zug", "a": VOLL, "b": VOLL.replace("nmp,", ""), "knoten": 8000},
    {"name": "Volle Engine mit gegen ohne Null-Zug", "a": VOLL, "b": VOLL.replace("nmp,", ""), "knoten": 50000},
)

ABSTAND_SCHRANKE = 100      # steht kein Zug zur Wahl, liegt die Schranke im Knoten einen Bauern unter der Bewertung im Stand
TIEFE_MIN, TIEFE_MAX, TIEFE_STANDARD = 3, 12, 6

# Schlüssel -> (Anzeigename, FEN, größte Suchtiefe, voreingestellter Zug für den Knoten unter der Lupe oder None)
STELLUNGEN = {
    "koenig": ("König oder Bauer?", "8/8/3k4/8/8/2K2P2/8/8 w - - 0 1", 12, "c3d4"),
    "vorschnell": ("Der vorschnelle Bauernzug", "6k1/8/8/5PK1/8/8/8/8 w - - 0 1", 12, "g5f6"),
    "rand": ("Randbauer", "8/8/8/8/3k4/1K6/P7/8 w - - 0 1", 12, "b3b4"),
    "zugzwang": ("Zugzwang: Schwarz am Zug", "4k3/8/3PK3/8/8/8/8/8 b - - 0 1", 12, None),
    "laeufer": ("Eingesperrter Läufer", "7b/6p1/6P1/8/6K1/8/R7/6k1 w - - 0 1", 12, "g4f3"),
    "mittelspiel": ("Ruhiges Mittelspiel", ZWOELF[3], 7, None),
    "start": ("Startstellung", START, 7, None),
    "turm": ("Turmendspiel mit Bauern", ZWOELF[2], 9, None),
}
KLEIN = ("koenig", "vorschnell", "rand", "zugzwang", "laeufer")     # nur hier lässt sich für den Knoten ein Zug wählen

PRESETS = {
    "König oder Bauer? (Voreinstellung)": {"stellung": "koenig", "tiefe": 6, "engine": "ungeschuetzt"},
    "Dieselbe Stellung mit Schutz": {"stellung": "koenig", "tiefe": 6, "engine": "schutz"},
    "Zugzwang unter der Lupe": {"stellung": "zugzwang", "tiefe": 8, "engine": "ungeschuetzt"},
    "Grenze: auch der Schutz versagt": {"stellung": "laeufer", "tiefe": 6, "engine": "schutz"},
    "Mittelspiel: gespart, gleicher Zug": {"stellung": "mittelspiel", "tiefe": 6, "engine": "schutz"},
}
PRESET_HELP = {
    "König oder Bauer? (Voreinstellung)": "Ohne Schutz zieht die Engine den Bauern und verschenkt den Gewinn.",
    "Dieselbe Stellung mit Schutz": "Mit Schutz zieht der König, und der Gewinn bleibt.",
    "Zugzwang unter der Lupe": "Schwarz verliert nur, weil er ziehen muss. Die Nichtstun-Probe merkt davon nichts.",
    "Grenze: auch der Schutz versagt": "Schwarz hat noch eine Figur, die nicht ziehen kann: Der Schutz greift nicht, das Matt bleibt bei Tiefe 6 verborgen.",
    "Mittelspiel: gespart, gleicher Zug": "Derselbe Zug wie ohne Null-Zug, mit rund einem Fünftel der Knoten.",
}
