"""Sprit-Datenbank: nur gemessene Werte, keine Doppelzählung derselben Fahrt, Median je Wagen + Strecke."""
from types import SimpleNamespace

import pytest

from accanalyzer import fueldb, setupio


def _meta(fs, fe, laps=10, source="Live (ACC)", rec=1_700_000_000.0, car="mclaren_720s_gt3_evo", track="Silverstone",
          median=118.0):
    return dict(car=car, track=track, source=source, rec_start=rec, ref_lap_m=5000.0,
                sessions=[dict(id=0, type="Rennen", start=0.0, laps_valid=laps, median=median,
                               live=dict(fuel_start=fs, fuel_end=fe) if fs is not None else {})],
                laps_info=[dict(session=0, dist=5000.0)] * laps)


def _evals():
    return {"race": dict(res=SimpleNamespace(stats=dict(selected=[0], lap_ref=119.0)))}


def test_record_measured_session(tmp_path):
    p = tmp_path / "db.json"
    assert fueldb.record(_meta(40.0, 10.0), _evals(), p) == 1
    db = fueldb.load(p)
    sm = fueldb.summary(db, "mclaren_720s_gt3_evo", "silverstone")      # Groß/klein egal
    assert sm["n"] == 1 and sm["per_lap"] == pytest.approx(3.0) and sm["lap"] == pytest.approx(118.0)
    assert fueldb.cars(db) == ["mclaren_720s_gt3_evo"] and fueldb.tracks(db, "mclaren_720s_gt3_evo") == ["Silverstone"]


def test_no_measurement_no_entry(tmp_path):
    p = tmp_path / "db.json"
    assert fueldb.record(_meta(None, None), _evals(), p) == 0
    assert fueldb.record(_meta(40.0, 37.0, laps=1), _evals(), p) == 0          # unter MIN_LAPS
    assert fueldb.load(p)["entries"] == {}


def test_same_drive_live_then_motec_counts_once(tmp_path):
    p = tmp_path / "db.json"
    fueldb.record(_meta(40.0, 22.0, laps=6), _evals(), p)                      # live nach 6 Runden
    fueldb.record(_meta(40.0, 10.0, laps=10), _evals(), p)                     # live am Ende (gleiche id)
    fueldb.record(_meta(40.0, 10.0, laps=10, source="C:/x.ld", rec=1_700_000_030.0), _evals(), p)   # Aufnahme
    sm = fueldb.summary(fueldb.load(p), "mclaren_720s_gt3_evo", "Silverstone")
    assert sm["n"] == 1 and sm["per_lap"] == pytest.approx(3.0)


def test_median_over_drives_and_race_fuel(tmp_path):
    p = tmp_path / "db.json"
    for i, (fe, med) in enumerate(((10.0, 118.0), (8.0, 119.0), (12.0, 120.0))):   # 3.0 / 3.2 / 2.8 l je Runde
        fueldb.record(_meta(40.0, fe, rec=1_700_000_000.0 + i * 86400, median=med), _evals(), p)
    sm = fueldb.summary(fueldb.load(p), "mclaren_720s_gt3_evo", "Silverstone")
    assert sm["n"] == 3 and sm["per_lap"] == pytest.approx(3.0) and sm["lap"] == pytest.approx(119.0)
    r = setupio.race_fuel(60, sm["lap"], sm["per_lap"])
    assert r["race_laps"] == 31 and r["liters"] == 99                          # 31 + Formation + Reserve = 33 × 3.0


def test_delete_sample(tmp_path):
    p = tmp_path / "db.json"
    fueldb.record(_meta(40.0, 10.0), _evals(), p)
    db = fueldb.load(p)
    sid = next(iter(db["entries"][fueldb.key("mclaren_720s_gt3_evo", "Silverstone")]["samples"]))
    fueldb.delete(db, "mclaren_720s_gt3_evo", "Silverstone", sid)
    assert db["entries"] == {}


# --------------------------------------------------------------------------- LiveFuel: Messung während der Fahrt
LAP_S, PER_LAP = 120.0, 2.5


def _drive(lf, laps, t0=1_700_000_000.0, fuel0=60.0, session=2, pit_lap=None, refuel_lap=None, hz=5,
           car="mclaren_720s_gt3_evo", track="Silverstone"):
    """Fährt `laps` Runden: Sprit sinkt gleichmäßig, completedLaps zählt an der Linie hoch."""
    fuel, wrote = fuel0, []
    for k in range(int(laps * LAP_S * hz)):
        t = k / hz
        lap = int(t // LAP_S)
        fuel -= PER_LAP / (LAP_S * hz)
        if refuel_lap is not None and lap == refuel_lap and t % LAP_S < 1 / hz:
            fuel += 20.0
        pit = int(pit_lap is not None and lap == pit_lap and 30 < t % LAP_S < 60)
        p = SimpleNamespace(fuel=fuel)
        g = SimpleNamespace(completedLaps=lap, session=session, isInPit=0, isInPitLane=pit)
        if lf.update(p, g, t0 + t, car, track):
            wrote.append(lap)
    return wrote


def test_live_fuel_written_while_driving(tmp_path):
    p = tmp_path / "db.json"
    lf = fueldb.LiveFuel(p)
    wrote = _drive(lf, 10.5)
    # Linie bei Runde 1 = Messbeginn; ab 2 sauberen Runden (Linie 3) nach jeder Runde geschrieben
    assert wrote == list(range(3, 11))
    sm = fueldb.summary(fueldb.load(p), "mclaren_720s_gt3_evo", "Silverstone")
    assert sm["n"] == 1                                   # eine Messung je Session, immer wieder aktualisiert
    assert sm["per_lap"] == pytest.approx(PER_LAP, abs=0.01)
    assert sm["lap"] == pytest.approx(LAP_S, abs=0.3)
    smp = next(iter(fueldb.load(p)["entries"].values()))["samples"]
    assert next(iter(smp.values()))["laps"] == 9 and "Rennen" in next(iter(smp.values()))["src"]


def test_live_fuel_skips_pit_and_refuel_laps(tmp_path):
    lf = fueldb.LiveFuel(tmp_path / "db.json")
    _drive(lf, 8.5, pit_lap=3, refuel_lap=5)
    assert len(lf.used) == 5                              # 7 Runden zwischen Linien, Box- und Tankrunde zählen nicht
    assert all(u == pytest.approx(PER_LAP, abs=0.02) for u in lf.used)


def test_live_fuel_new_session_new_sample(tmp_path):
    p = tmp_path / "db.json"
    lf = fueldb.LiveFuel(p)
    _drive(lf, 4.5, session=1)
    _drive(lf, 4.5, t0=1_700_010_000.0, session=2)
    assert fueldb.summary(fueldb.load(p), "mclaren_720s_gt3_evo", "Silverstone")["n"] == 2


def test_live_fuel_too_short_not_written(tmp_path):
    p = tmp_path / "db.json"
    assert _drive(fueldb.LiveFuel(p), 2.5) == []
    assert not p.exists()


def test_live_fuel_ignores_zero_frames(tmp_path):
    # ACC liefert in Garage/Menü Sprit 0 (so im echten Mitschnitt gesehen) -> diese Runde zählt nicht, danach weiter
    lf = fueldb.LiveFuel(tmp_path / "db.json")
    t0, fuel = 1_700_000_000.0, 40.0
    for k in range(int(6.5 * LAP_S * 5)):
        t = k / 5
        lap = int(t // LAP_S)
        fuel -= PER_LAP / (LAP_S * 5)
        zero = lap == 2 and 40 < t % LAP_S < 50
        lf.update(SimpleNamespace(fuel=0.0 if zero else fuel),
                  SimpleNamespace(completedLaps=lap, session=2, isInPit=0, isInPitLane=0), t0 + t, "car", "track")
    assert len(lf.used) == 4 and all(u == pytest.approx(PER_LAP, abs=0.02) for u in lf.used)
