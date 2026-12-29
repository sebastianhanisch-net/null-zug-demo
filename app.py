"""Null-Zug: wann schon Nichtstun reicht und wann das schiefgeht - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Suche ohne Null-Zug, mit geschütztem und mit ungeschütztem Null-Zug an derselben Stellung; im Endspiel König und Bauer gegen König mit dem
richtigen Urteil aus einer eigenen Rückwärtsrechnung. Rechenkern: `schachkern` (Rust).

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import nzg_algorithm as A
import nzg_constants as C
import nzg_evaluation as E
from nzg_layout import dunkles_design, kopf_css
from nzg_presets import (begrenze_tiefe, init_session_state_defaults, load_permalink_settings, max_tiefe, sidebar_presets,
                         sync_query_params)
from nzg_visualization import richtige_je_tiefe
from schach_brett import am_zug, brett, notation, variante_text
from schach_pdf import bericht
from schach_wert import wert_text, zahl

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Null-Zug – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Suche …", max_entries=300)
def _suche(start, zuege, art, tiefe):
    return A.suche(start, art, tiefe, zuege)


@st.cache_data(show_spinner="Rechne den Knoten …", max_entries=300)
def _knoten(fen, art, tiefe, schranke):
    return A.knoten(fen, art, tiefe, schranke)


@st.cache_data(show_spinner="Bewerte die anderen Züge …", max_entries=300)
def _schranke_nach(fen, zug, tiefe):
    return A.schranke_nach(fen, zug, tiefe)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in nzg_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("💤 Null-Zug: Reicht schon Nichtstun?")
st.markdown(
    """
Eine Schach-Engine muss nicht jede Stellung zu Ende rechnen. Ist eine Stellung selbst dann noch **zu gut**, wenn man den Gegner **zweimal hintereinander
ziehen lässt** (der **Null-Zug**), darf die Suche aufhören. Das spart Rechenzeit, beruht aber auf einer Annahme: Ziehen ist nie schlechter als
Aussetzen. Im **Zugzwang**, wenn jeder Zug schadet, ist das falsch. Weiter unten: drei Experimente, **🚧 Wo die Annahme endet** und die
**📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert der Null-Zug", expanded=True):
    st.markdown(
        f"""
1. An den meisten Knoten (Stellungen mitten in ihrer Rechnung) fragt die Suche nur: „Ist das für die Seite am Zug mindestens **so viel** wert?“ Diese
   **Schranke** ergibt sich aus dem, was sie anderswo schon hat.
2. Sieht die Stellung schon ohne Rechnen so gut aus, macht sie eine **Probe**: Sie lässt die Seite am Zug aussetzen und rechnet die Antwort mit
   **verkürzter Tiefe** (bei Tiefe {C.TIEFE_STANDARD} um {A.kuerzung(C.TIEFE_STANDARD)} Halbzüge zusätzlich verkürzt).
3. Reicht es selbst dann, endet der Knoten. Kein einziger Zug wird gerechnet.
4. Der **Schutz** gegen Zugzwang: Hat die Seite am Zug außer Bauern und König keine Figur, gibt es keine Probe. Ohne Schutz gibt es sie trotzdem.

Hier laufen drei Suchen nebeneinander: **ohne Null-Zug**, **mit Schutz** und **ohne Schutz**.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Stellung, Tiefe und Engine wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    stellung = st.selectbox("Stellung", list(C.STELLUNGEN), format_func=lambda k: C.STELLUNGEN[k][0], key="stellung_select")
    begrenze_tiefe()
    tiefe = st.slider("Suchtiefe (Halbzüge)", C.TIEFE_MIN, max_tiefe(stellung), key="tiefe_slider",
                      help="So viele Züge hintereinander rechnet die Suche. Ein Halbzug ist ein Zug einer Seite. In vollen Stellungen ist "
                           "das Maximum kleiner, damit die Suche schnell bleibt.")
    engine = st.radio("Diese Engine spielt", C.ARTEN, format_func=lambda a: C.NAMEN[a], key="engine_radio",
                      help="Bestimmt, wessen Variante das Brett zeigt und wessen Zug „Engine zieht“ ausführt. Verglichen werden immer alle drei.")

sync_query_params({"stellung_select": stellung, "tiefe_slider": int(tiefe), "engine_radio": engine})
tiefe = int(tiefe)

if st.session_state.get("nzg_fuer") != stellung:
    st.session_state["nzg_fuer"] = stellung
    st.session_state["nzg_zuege"] = []
zuege = tuple(st.session_state.setdefault("nzg_zuege", []))

name_stellung, start, _, lupe_zug = C.STELLUNGEN[stellung]
stand = A.stand(stellung, zuege)
fen = stand["fen"]
legal = stand["legal"]
ende = stand["ende"]
urteil = A.urteil(fen)
ergebnisse = None if ende else {a: _suche(start, zuege, a, tiefe) for a in C.ARTEN}


def _ziehen(zug):
    st.session_state["nzg_zuege"] = [*st.session_state["nzg_zuege"], zug]


def _zurueck(alle):
    st.session_state["nzg_zuege"] = [] if alle else st.session_state["nzg_zuege"][:-1]


def _zug_text(zug):
    return notation(fen, zug) + E.zeichen(A.haelt(fen, zug))


# --- Brett ---------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ♞ Brett")
links, rechts = st.columns([3, 2])
with links:
    variante = ergebnisse[engine]["variante"] if ergebnisse else []
    st.plotly_chart(brett(fen, letzter=zuege[-1] if zuege else None, pfeile=tuple(variante[:3])), width="stretch", key="nzg_brett",
                    config={"displayModeBar": False})
    st.caption(f"Pfeile: die ersten Züge der Variante, die die Engine **{C.NAMEN[engine]}** für beide Seiten erwartet.")
with rechts:
    st.markdown(f"**Am Zug:** {am_zug(fen)}" + (" · **Schach!**" if stand["schach"] else ""))
    if urteil is not None and not ende:
        if urteil == "gewonnen":
            gut = A.richtige_zuege(fen)
            if fen.split()[1] == "w":
                st.success(f"**Richtiges Urteil:** Weiß gewinnt. Den Gewinn behalten {len(gut)} von {len(legal)} Zügen: "
                           + ", ".join(notation(fen, z) for z in gut) + ".")
            else:
                st.success("**Richtiges Urteil:** Weiß gewinnt, Schwarz verliert mit jedem Zug.")
        else:
            st.info("**Richtiges Urteil:** remis.")
        if A.zugzwang(fen):
            st.warning("**Zugzwang:** Dürfte die Seite am Zug aussetzen, stünde sie besser als mit jedem Zug, den sie hat.")
    if ende:
        st.info({
            "matt": "**Schachmatt.**",
            "patt": "**Patt** – remis.",
            "50": "**50-Züge-Regel** – remis.",
            "dreifach": "**Dreimal dieselbe Stellung** – remis.",
            "material": "**Zu wenig Material** – remis.",
        }[ende])
    else:
        zug = ergebnisse[engine]["zug"]
        st.markdown(f"**{C.NAMEN[engine]} würde spielen:** {_zug_text(zug)}")
        st.button("Engine zieht diesen Zug", on_click=_ziehen, args=(zug,), width="stretch", key="nzg_engine", type="primary")
        eigener = st.selectbox("Oder selbst ziehen", sorted(legal), format_func=lambda z: notation(fen, z), key=f"nzg_zugwahl_{stellung}_{len(zuege)}")
        st.button("Ziehen", on_click=_ziehen, args=(eigener,), width="stretch", key="nzg_ziehen")
    b1, b2 = st.columns(2)
    b1.button("Zug zurück", on_click=_zurueck, args=(False,), disabled=not zuege, width="stretch", key="nzg_zurueck")
    b2.button("Von vorn", on_click=_zurueck, args=(True,), disabled=not zuege, width="stretch", key="nzg_vorn")
    if zuege:
        st.caption("Gespielt: " + " · ".join(variante_text(start, list(zuege))))
    if urteil is not None:
        st.caption("✓ behält das Urteil der Rückwärtsrechnung, ✗ verschenkt es.")

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown(f"## 🎯 Drei Suchen bei Tiefe {tiefe}")
if ende:
    st.info("Die Partie ist zu Ende; „Zug zurück“ oder „Von vorn“ setzt die Suche fort.")
else:
    for spalte, art in zip(st.columns(3), C.ARTEN):
        e = ergebnisse[art]
        with spalte:
            st.markdown(f"**{C.NAMEN[art]}**")
            st.metric("Bester Zug", _zug_text(e["zug"]))
            st.metric("Erwarteter Wert", wert_text(e["wert"]))
            st.metric("Angesehene Knoten", zahl(e["knoten"]))

    tiefen = list(range(C.TIEFE_MIN, tiefe + 1))
    reihen = {a: A.verlauf_je_tiefe(ergebnisse[a], tiefe) for a in C.ARTEN}
    tabelle = [{"Tiefe": t, **{C.KURZ[a]: _zug_text(reihen[a][t - 1][0]) for a in C.ARTEN}} for t in tiefen]
    st.markdown("**Bester Zug je Suchtiefe**")
    st.dataframe(tabelle, hide_index=True, width="stretch")
    st.caption("„Mit Schutz“ und „Ohne Schutz“ rechnen beide mit Null-Zug. ✓ und ✗ stehen nur dort, wo die Rückwärtsrechnung das Urteil kennt.")

    zeilen = [f"Stellung: {name_stellung}", f"FEN: {fen}", f"Tiefe: {tiefe}"]
    if urteil is not None:
        zeilen.append(f"Richtiges Urteil: {urteil}")
    for art in C.ARTEN:
        e = ergebnisse[art]
        zeilen.append(f"{C.NAMEN[art]}: {notation(fen, e['zug'])}{'' if urteil is None else (' (behält)' if A.haelt(fen, e['zug']) else ' (verschenkt)')}, "
                      f"Wert {wert_text(e['wert'])}, {zahl(e['knoten'])} Knoten, Variante {' '.join(variante_text(fen, e['variante']))}")
    st.download_button(
        "📄 Vergleich als PDF",
        data=lambda: bericht("Null-Zug", fen, zeilen, ["Tiefe", *C.KURZ.values()],
                             [[str(t)] + [notation(fen, reihen[a][t - 1][0]) for a in C.ARTEN] for t in tiefen]),
        file_name="null-zug.pdf", mime="application/pdf", key="nzg_pdf",
    )

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was, wenn Nichtstun schon reicht, und wann geht das schief?")
if ende:
    st.info("Am Ende einer Partie gibt es nichts zu wählen.")
else:
    daten = {a: (notation(fen, e["zug"]), A.haelt(fen, e["zug"]), e["wert"], e["knoten"]) for a, e in ergebnisse.items()}
    art_v, text = E.verdikt(fen.split()[1], urteil, daten, tiefe)
    getattr(st, art_v)(text)

# --- Lupe ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("### 🔍 Ein Knoten unter der Lupe")
if ende:
    st.info("Am Ende einer Partie gibt es keinen Knoten zu rechnen.")
else:
    BRETT = "brett"
    wahl = [BRETT, *sorted(legal)] if stellung in C.KLEIN else [BRETT]
    vorwahl = lupe_zug if not zuege and lupe_zug in wahl else BRETT
    lupe = st.selectbox("Welche Stellung?", wahl, index=wahl.index(vorwahl),
                        format_func=lambda z: "Die Stellung auf dem Brett" if z == BRETT else f"Nach dem Zug {_zug_text(z)}",
                        key=f"nzg_lupe_{stellung}_{len(zuege)}",
                        help="In den kleinen Endspielen lässt sich auch die Stellung nach einem Zug untersuchen.")
    fen_knoten, tiefe_knoten, schranke, woher = fen, tiefe, None, ""
    if lupe != BRETT:
        fen_knoten = A.stand_von(fen, (lupe,))["fen"]
        tiefe_knoten = tiefe - 1
        schranke = _schranke_nach(fen, lupe, tiefe)
        woher = f"Aus dieser Antwort folgt, ob {notation(fen, lupe)} besser ist als der beste andere Zug."
    if schranke is None:
        schranke = A.schranke_fuer(fen_knoten)
        woher = "Das ist ein Bauer weniger, als die Bewertung jetzt sieht."
    stand_knoten = A.stand_von(fen_knoten)
    if stand_knoten["ende"]:
        st.info("Nach diesem Zug ist die Partie zu Ende; hier gibt es nichts zu proben.")
    else:
        protokolle = {a: _knoten(fen_knoten, a, tiefe_knoten, schranke) for a in C.ARTEN}
        st.markdown(
            f"{am_zug(fen_knoten)} ist am Zug. Die Frage an diesen Knoten: **Ist die Stellung für {am_zug(fen_knoten)} mindestens "
            f"{E.genau(schranke)} wert?** {woher} Ohne Rechnen sieht die Bewertung {E.genau(A.bewertung(fen_knoten))}. "
            f"Tiefe des Knotens: {tiefe_knoten}."
        )
        tabelle = []
        for a in C.ARTEN:
            k = protokolle[a]
            probe = "keine" if k["null"] is None else f"Tiefe {k['null'][0]}: {E.genau(k['null'][1])}"
            gerechnet = sum(z["status"] == "gerechnet" for z in k["zeilen"])
            tabelle.append({"Suche": C.KURZ[a], "Probe": probe, "Antwort": E.antwort(k["wert"], schranke), "Züge gerechnet": gerechnet,
                            "Knoten": zahl(k["knoten"])})
        st.dataframe(tabelle, hide_index=True, width="stretch")
        st.caption("„Probe“: verkürzte Suche, in der der Gegner zweimal zieht. Sie bricht den Knoten ab, wenn ihr Wert die Frage schon "
                   "bejaht; dann steht bei „Züge gerechnet“ eine 0. „Antwort“: eine Schranke, kein genauer Wert.")
        art_l, text_l = E.lupe_verdikt(schranke, protokolle, A.zugzwang(fen_knoten))
        getattr(st, art_l)(text_l)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Wie oft verschenkt die ungeschützte Fassung den Gewinn?")
pruef = E.lade("kpk_stellungen.json")
zeilen_kpk = E.kpk_zeilen(pruef, E.lade("kpk_suchen.json"))
st.caption(f"{len(pruef)} gewonnene Stellungen König und Bauer gegen König, Weiß am Zug, in denen mindestens ein Zug den Gewinn verschenkt; "
           "vorab gerechnet (tools/messen.py). Richtig heißt: Der Zug behält den Gewinn.")
st.plotly_chart(richtige_je_tiefe(zeilen_kpk), width="stretch", key="nzg_richtig", config={"displayModeBar": False})
st.caption("Die Linien „ohne Null-Zug“ und „mit Schutz“ liegen aufeinander: In diesem Endspiel läuft mit Schutz bis zur Umwandlung keine Probe.")
tabellen_zeilen = [z for z in zeilen_kpk if z["tiefe"] in C.KPK_TABELLE]
st.dataframe([{"Tiefe": z["tiefe"], **{C.KURZ[a]: z[a] for a in C.ARTEN}} for z in tabellen_zeilen], hide_index=True, width="stretch")
st.caption(f"Stellungen mit richtigem Zug, von {len(pruef)}.")
st.dataframe([{"Tiefe": z["tiefe"], **{C.KURZ[a]: zahl(z[f"{a}_knoten"]) for a in C.ARTEN}} for z in tabellen_zeilen], hide_index=True,
             width="stretch")
st.caption("Angesehene Knoten im Mittel je Stellung, mit allen flacheren Tiefen davor.")
art_v, text = E.verdikt_kpk(zeilen_kpk)
getattr(st, art_v)(text)

st.subheader("🔬 Experiment: Was spart der Null-Zug in gewöhnlichen Stellungen?")
zeilen_knoten = E.knoten_zeilen(E.lade("knoten.json"))
st.caption("Zwölf feste Stellungen; Knoten zusammengezählt, jeweils mit allen flacheren Tiefen davor. Vorab gerechnet (tools/messen.py).")
st.dataframe(
    [{"Tiefe": z["tiefe"], "Ohne": zahl(z["ohne"]), "Mit Schutz": zahl(z["mit"]), "Faktor": E.komma(z["faktor"], 2),
      "Gleicher Zug": f"{z['gleicher_zug']} von {z['n']}"} for z in zeilen_knoten],
    hide_index=True, width="stretch",
)
st.caption("„Faktor“: im Median über die zwölf Stellungen, ohne geteilt durch mit Null-Zug.")
art_v, text = E.verdikt_knoten(zeilen_knoten)
getattr(st, art_v)(text)

st.subheader("🔬 Experiment: Was bringt er im Spiel?")
duelle = E.lade("partien.json")
st.caption("Volle Engine mit allen Suchtechniken der Reihe und der Bewertung von Hand (ohne gelernte Gewichte und Netz), je 200 Eröffnungen mit "
           "getauschten Farben (400 Partien), feste Knotenzahl je Zug; vorab gerechnet (tools/messen.py). Die Knotenzahlen oben sind ohne die späteren Techniken gemessen; was der Null-Zug in der vollen "
           "Engine an Knoten spart, ist nicht gemessen.")
tabelle = []
for d in duelle:
    b = E.bilanz(d["paare"])
    tabelle.append({"Knoten je Zug": zahl(d["knoten"]), "Elo": f"{b['elo']:+.0f}", "95-%-Bereich": f"{b['von']:+.0f} bis {b['bis']:+.0f}",
                    "S / R / N": f"{b['siege']} / {b['remis']} / {b['niederlagen']}"})
st.dataframe(tabelle, hide_index=True, width="stretch")
art_v, text = E.verdikt_partien(duelle)
getattr(st, art_v)(text)
st.caption("S / R / N: Siege, Remis, Niederlagen der Seite mit Null-Zug. Elo-Unterschiede zwischen zwei Einstellungen derselben Engine, "
           "keine Angabe zur Spielstärke gegen Menschen oder andere Programme.")

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahme endet")
st.markdown(
    """
| Grenze | Was passiert | Abhilfe |
|---|---|---|
| **Zugzwang im Bauernendspiel** | Die Probe sagt „gut genug“, obwohl jeder Zug verliert | der **Schutz**: keine Probe ohne Figur |
| **Zugzwang mit Figur** | Der Schutz greift nicht, wenn eine Figur da ist, die nicht sinnvoll ziehen kann (Preset „Grenze“) | Nachprüfung der Probe (hier nicht gebaut) |
| **Verkürzte Tiefe** | Die Probe ist kürzer als die eigentliche Suche und übersieht, was weiter hinten liegt | kleinere Kürzung, Nachprüfung (hier nicht gemessen) |
"""
)
st.markdown(
    "Die Messung im Bauernendspiel trennt nicht, wie viele Fehler der ungeschützten Fassung vom Zugzwang und wie viele von der "
    "verkürzten Probe kommen: Beides kann sie zu falschen Abbrüchen führen."
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Null-Zug-Regel** an einem inneren Knoten $s$ mit Fenster $(\alpha, \beta)$, Resttiefe $d$, $E(s)$ als Bewertung im Stand und $N(s)$ als $s$ mit
dem Zugrecht beim Gegner (Aussetzen):

Erlaubt nicht an der Wurzel und nur, wenn kein Schach, $d \ge 3$, $E(s) \ge \beta$, kein Null-Zug unmittelbar davor, $|\beta|$ kein Mattwert und (Schutz) die Seite am Zug eine
Figur außer Bauern und König hat.

$$R = 2 + \lfloor d/4 \rfloor, \qquad v = -\,S\big(N(s),\ d-1-R,\ -\beta,\ -\beta+1\big), \qquad v \ge \beta \Rightarrow \text{Abbruch mit } v.$$

$S$ ist die Suche (Negamax mit Alpha-Beta) mit Nullfenster; ein Mattwert $v$ wird nicht übernommen, dann gilt $\beta$. Der Schluss beruht auf der
**Null-Zug-Annahme** $V(s) \ge -V(N(s))$: Es gibt einen Zug, der mindestens so gut ist wie Aussetzen. Im Zugzwang ist sie falsch, und zusätzlich
rechnet die Probe mit $d-1-R$ statt $d-1$ Zügen.

**Rückwärtsrechnung** (König und Bauer gegen König, eigene Rechnung in Python): Die Menge der gewonnenen Stellungen wächst, bis sich nichts ändert:
Weiß am Zug ist gewonnen, wenn ein Zug dorthin führt; Schwarz am Zug, wenn er matt ist oder Züge hat und alle dorthin führen.

**Stockfish** ([search.cpp](https://github.com/official-stockfish/Stockfish/blob/bdd7e18ed883af61cb429931b0ee4e4a908ec05c/src/search.cpp)) macht die
Probe nur in erwarteten Schnittknoten, nicht ohne Figuren außer Bauern, übernimmt keine Mattwerte und prüft erst ab Tiefe 16 nach.
[David-Tabibi und Netanyahu](https://arxiv.org/abs/0808.1125) beschreiben die **nachgeprüfte** Variante: Statt abzubrechen, sucht sie eine Ebene
flacher weiter.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
