"""Presets: vollständig, Werte gültig, Voreinstellung = Standardwerte."""

import pytest
import schachkern

import nzg_constants as C
import nzg_presets as P


def test_jedes_preset_hat_hilfe_und_alle_schluessel():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_werte_liegen_in_den_grenzen():
    for preset in C.PRESETS.values():
        assert preset["stellung"] in C.STELLUNGEN and preset["engine"] in C.ARTEN
        assert C.TIEFE_MIN <= preset["tiefe"] <= C.STELLUNGEN[preset["stellung"]][2]


def test_voreinstellung_gleich_standardwerte():
    erstes = next(iter(C.PRESETS.values()))
    assert all(erstes[k] == P.SETTING_SPECS[s].default for k, s in P.PRESET_KEYS.items())


def test_setting_specs_decken_alle_preset_schluessel():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_presets_sind_verschieden():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("key", list(C.STELLUNGEN))
def test_stellungen_sind_gueltig_und_der_vorgewaehlte_zug_ist_erlaubt(key):
    name, fen, hoechstens, lupe = C.STELLUNGEN[key]
    stand = schachkern.stand(fen)
    assert name and not stand["ende"] and C.TIEFE_STANDARD <= hoechstens <= C.TIEFE_MAX
    if lupe is not None:
        assert lupe in stand["legal"] and key in C.KLEIN
