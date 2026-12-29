"""AppTest: Standard, jedes Preset, jede Stellung, die Lupe, jeder Knopf, Ziehen, Spielende, Permalink."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import nzg_constants as C

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "600"))


def _app(**adresse) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    for k, v in adresse.items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    return at


def _werte(at):
    return [m.value for m in at.metric]


def _lupe(at):
    return next(s for s in at.selectbox if s.label == "Welche Stellung?")


def test_start_zeigt_den_verschenkten_gewinn():
    at = _app()
    assert _werte(at)[0] == "Kc3–d4 ✓" and _werte(at)[3] == "Kc3–d4 ✓" and _werte(at)[6] == "f3–f4 ✗"
    assert any("verschenkt den Gewinn" in w.value for w in at.warning)
    assert any("Falscher Abbruch" in w.value for w in at.warning)
    assert any("Den Gewinn behalten 1 von 9 Zügen: Kc3–d4." in s.value for s in at.success)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_laeuft(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception


def test_preset_grenze_zeigt_den_fehler_trotz_schutz():
    at = _app()
    at.sidebar.button(key="preset_Grenze: auch der Schutz versagt").click().run()
    assert any("mit Null-Zug und Schutz nicht" in w.value for w in at.warning)
    assert any("Auch mit Schutz" in w.value for w in at.warning)


def test_preset_zugzwang_zeigt_den_abbruch():
    at = _app()
    at.sidebar.button(key="preset_Zugzwang unter der Lupe").click().run()
    assert any("**Zugzwang:**" in w.value for w in at.warning) and any("Falscher Abbruch" in w.value for w in at.warning)
    assert _lupe(at).value == "brett"


@pytest.mark.parametrize("stellung", [k for k in C.STELLUNGEN if k not in ("mittelspiel", "start", "turm")])
def test_jede_kleine_stellung_laeuft_auch_bei_groesster_tiefe(stellung):
    at = _app()
    at.sidebar.selectbox(key="stellung_select").set_value(stellung).run()
    at.sidebar.slider(key="tiefe_slider").set_value(12).run()
    assert not at.exception


@pytest.mark.parametrize("stellung", ["mittelspiel", "start", "turm"])
def test_volle_stellungen_begrenzen_die_tiefe(stellung):
    at = _app(pos="koenig", tiefe="12")
    at.sidebar.selectbox(key="stellung_select").set_value(stellung).run()
    assert not at.exception
    assert at.sidebar.slider(key="tiefe_slider").value == C.STELLUNGEN[stellung][2]
    assert _lupe(at).options == ["Die Stellung auf dem Brett"]


def test_tiefe_an_der_unteren_grenze():
    at = _app(tiefe=str(C.TIEFE_MIN))
    assert any("keine Probe" in i.value or "Probe" in i.value for i in at.info) or at.success or at.warning


def test_lupe_waehlt_jeden_zug():
    at = _app()
    for eintrag in _lupe(at).options:
        _lupe(at).select_index(_lupe(at).options.index(eintrag)).run()
        assert not at.exception, eintrag


def test_jeder_knopf_im_hauptbereich_laeuft():
    anzahl = len(_app().main.button)
    for i in range(anzahl):
        at = _app()
        if at.main.button[i].disabled:
            continue
        at.main.button[i].click().run()
        assert not at.exception


def test_engine_wechselt_den_zug():
    at = _app()
    assert any("würde spielen:** f3–f4 ✗" in m.value for m in at.markdown)
    at.sidebar.radio(key="engine_radio").set_value("schutz").run()
    assert any("würde spielen:** Kc3–d4 ✓" in m.value for m in at.markdown)


def test_engine_zieht_und_zurueck():
    at = _app()
    at.button(key="nzg_engine").click().run()
    assert any("Gespielt:" in c.value and "f3–f4" in c.value for c in at.caption)
    assert any("remis" in i.value for i in at.info)          # nach dem falschen Zug ist der Gewinn weg
    at.button(key="nzg_zurueck").click().run()
    assert not any("Gespielt:" in c.value for c in at.caption)


def test_bis_zum_matt_spielen():
    at = _app(pos="laeufer", tiefe="6", engine="ohne")
    for _ in range(5):
        at.button(key="nzg_engine").click().run()
        assert not at.exception
    assert any("Schachmatt" in i.value for i in at.info) and not at.metric
    at.button(key="nzg_vorn").click().run()
    assert at.metric


def test_permalink_begrenzt_und_uebergeht_unsinn():
    at = _app(tiefe="99", pos="gibtsnicht", engine="vielleicht")
    assert at.sidebar.slider(key="tiefe_slider").value == C.TIEFE_MAX
    assert at.sidebar.selectbox(key="stellung_select").value == "koenig"
    assert at.sidebar.radio(key="engine_radio").value == "ungeschuetzt"
