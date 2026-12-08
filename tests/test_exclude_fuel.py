"""Runden streichen (Rundenansicht), Stint-Erkennung und Restsprit am Session-Ende."""
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from accanalyzer import analysis, pipeline
from accanalyzer.gui import stint_of


def _laps(rows):
    df = pd.DataFrame(rows, columns=["lap", "session", "clean"])
    df["used"] = True
    df["valid"] = df.clean
    df["excl"] = False
    return df


def test_excluded_lap_does_not_split_stint():
    laps = _laps([(0, 0, True), (1, 0, True), (2, 0, True), (3, 0, True), (4, 0, False), (5, 0, True)])
    laps.loc[laps.lap == 2, "excl"] = True
    laps["valid"] = laps.clean & ~laps.excl
    assert analysis.get_stints(laps) == [[0, 1, 3], [5]]


def test_stint_of_uses_out_and_stop_laps():
    kinds = ["Outlap", "gezeitet", "gezeitet", "Box/Stopp", "gezeitet", "gezeitet", "Inlap"]
    info = [dict(lap=i, session=0, kind=k) for i, k in enumerate(kinds)] + [dict(lap=7, session=1, kind="Start"),
                                                                           dict(lap=8, session=1, kind="gezeitet")]
    assert stint_of(info, 1) == [0, 1, 2]
    assert stint_of(info, 5) == [3, 4, 5, 6]
    assert stint_of(info, 8) == [7, 8]


def _res(selected, lap_ref=120.0):
    return SimpleNamespace(stats=dict(selected=selected, lap_ref=lap_ref))


def test_fuel_left_ignores_setup_without_measurement():
    meta = dict(ref_lap_m=5000.0, sessions=[dict(id=0, type="Rennen")],
                laps_info=[dict(session=0, dist=5000.0)] * 10)
    r = pipeline.fuel_left(meta, _res([0]))[0]
    assert r["start"] is None and r["end"] is None and r["left_laps"] is None
    assert "keine Messung" in pipeline.fuel_lines([r])[0]


def test_fuel_left_measured():
    meta = dict(ref_lap_m=5000.0, sessions=[dict(id=0, type="Rennen", live=dict(fuel_start=50.0, fuel_end=14.0))],
                laps_info=[dict(session=0, dist=5000.0)] * 12)
    r = pipeline.fuel_left(meta, _res([0]))[0]
    assert r["start"] == 50 and r["end"] == 14 and r["used"] == 36
    assert r["per_lap"] == pytest.approx(3.0) and r["left_laps"] == pytest.approx(14 / 3)
    assert r["left_min"] == pytest.approx(14 / 3 * 2)
    line = pipeline.fuel_lines([r])[0]
    assert "Ende 14.0 l übrig" in line and "hätte noch für 4.7 Runden" in line


def test_fuel_needed_for_same_distance():
    # 50 l getankt, 14 l übrig, 12 Runden à 3 l -> 36 l + 1 Runde Reserve = 39 l hätten gereicht
    meta = dict(ref_lap_m=5000.0, sessions=[dict(id=0, type="Rennen", live=dict(fuel_start=50.0, fuel_end=14.0))],
                laps_info=[dict(session=0, dist=5000.0)] * 12)
    r = pipeline.fuel_left(meta, _res([0]))[0]
    assert r["needed"] == 39
    lines = pipeline.fuel_lines([r])
    assert any("hätten 39 l gereicht" in x and "11 l weniger tanken" in x for x in lines)


def test_fuel_needed_too_tight():
    # 38 l getankt, 1 l übrig auf 12.3 Runden -> mit Reserve wären 41 l nötig
    meta = dict(ref_lap_m=1000.0, sessions=[dict(id=0, type="Rennen", live=dict(fuel_start=38.0, fuel_end=1.0))],
                laps_info=[dict(session=0, dist=12300.0)])
    r = pipeline.fuel_left(meta, _res([0]))[0]
    assert r["needed"] == 41
    assert any("Zu knapp" in x and "3 l mehr tanken" in x for x in pipeline.fuel_lines([r]))
