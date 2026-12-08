"""Spritrechner für Zeitrennen (setupio.race_fuel)."""
import pytest

from accanalyzer import setupio


def test_race_laps_finishes_started_lap():
    assert setupio.race_laps(60, 118.0) == 31      # 30,5 Runden -> angefangene 31. wird zu Ende gefahren
    assert setupio.race_laps(20, 120.0) == 11      # genau 10,0 -> Zeit läuft bei Überfahren ab, noch eine Runde


def test_race_fuel_breakdown():
    r = setupio.race_fuel(60, 118.0, 3.1, formation=1, reserve=1)
    assert r["race_laps"] == 31 and r["laps"] == 33
    assert r["exact"] == pytest.approx(33 * 3.1) and r["liters"] == 103
    r0 = setupio.race_fuel(60, 118.0, 3.1, formation=0, reserve=0)
    assert r0["laps"] == 31 and r0["liters"] == 97    # 96,1 -> aufgerundet


def test_race_fuel_rejects_missing_values():
    with pytest.raises(ValueError):
        setupio.race_fuel(0, 118.0, 3.0)
    with pytest.raises(ValueError):
        setupio.race_fuel(60, None, 3.0)


@pytest.mark.parametrize("txt,sec", [("1:58.3", 118.3), ("1:58,3", 118.3), ("118.3", 118.3), (" 2:01 ", 121.0),
                                     ("abc", None), ("", None), ("0", None)])
def test_parse_laptime(txt, sec):
    assert setupio.parse_laptime(txt) == (pytest.approx(sec) if sec else None)
