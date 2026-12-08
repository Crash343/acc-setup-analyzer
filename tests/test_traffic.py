"""Verkehr von hinten (livetraffic): Zeitabstand aus der eigenen Fahrt, Meldung genau einmal beim Herankommen."""
import math
from types import SimpleNamespace

import pytest

from accanalyzer import livetraffic

R = 500.0                       # Kreisstrecke, Länge ≈ 3142 m
L = 2 * math.pi * R
HZ = 25


def frame(t, cars, me=0):
    """cars: {carID: Strecke in m}; me: carID des Spielers."""
    ids = list(cars)
    coords = []
    for cid in ids:
        a = (cars[cid] % L) / L * 2 * math.pi
        coords.append((R * math.cos(a), 0.0, R * math.sin(a)))
    coords += [(0.0, 0.0, 0.0)] * (60 - len(coords))
    g = SimpleNamespace(carID=ids + [0] * (60 - len(ids)), carCoordinates=coords, activeCars=len(ids), playerCarID=me,
                        normalizedCarPosition=(cars[me] % L) / L, isInPit=0, isInPitLane=0, iLastTime=int(L / 50 * 1000))
    return SimpleNamespace(speedKmh=180.0), g


def run(speeds, start, T=260.0, session=None, quiet=3):
    """speeds: {carID: f(t) -> m/s}; start: {carID: Startposition in m}. Rückgabe: (Monitor, Meldungen [(t, Abstand)]).
    session: ACC-Session-Art (2 = Rennen) – dann zählt completedLaps aus deiner Strecke mit."""
    calls = []
    mon = livetraffic.TrafficMonitor(dict(gap_s=3.0, sound=True, voice=False, race_quiet_laps=quiet),
                                     beep=lambda tone: None, say=lambda s: None)
    mon.notify = lambda gap=None: calls.append((now, mon.behind))
    pos = dict(start)
    gaps = []
    n = int(T * HZ)
    for k in range(n):
        now = 1000.0 + k / HZ
        for cid, f in speeds.items():
            pos[cid] += f(k / HZ) / HZ
        p, g = frame(now, pos)
        if session is not None:
            g.session, g.completedLaps = session, int(pos[0] // L)
        mon.update(p, g, now, "test")
        if mon.behind:
            gaps.append((k / HZ, mon.behind))
    return mon, calls, gaps


def test_faster_car_reported_once_at_three_seconds():
    # Auto 1 startet 400 m (8 s) hinter dir, nach 70 s fährt es 3 m/s schneller -> holt 0,06 s je Sekunde auf
    speeds = {0: lambda t: 50.0, 1: lambda t: 50.0 if t < 70 else 53.0}
    mon, calls, gaps = run(speeds, {0: 0.0, 1: -400.0})
    assert len(calls) == 1
    t_alert = calls[0][0] - 1000.0
    expected = 70 + (400 - 3.0 * 50) / 3.0          # Abstand 150 m = 3 s
    assert t_alert == pytest.approx(expected, abs=2.0)
    cid, gap, per_lap = calls[0][1]
    assert cid == 1 and gap == pytest.approx(3.0, abs=0.25)
    assert per_lap == pytest.approx(0.06 * L / 50, rel=0.25)    # ≈ 3,8 s je Runde


FAST_AT_70 = {0: lambda t: 50.0, 1: lambda t: 50.0 if t < 70 else 53.0}   # Meldung bei ≈ t = 153 s (Runde 3)


def test_race_start_quiet_for_first_laps():
    # Runde = 62,8 s -> die Meldung (≈ 153 s) fiele in die 3. Runde: im Rennen mit 3 stillen Runden keine Ansage
    _, calls, gaps = run(FAST_AT_70, {0: 0.0, 1: -400.0}, session=2, quiet=3)
    assert not calls
    assert gaps                                          # gemessen wird trotzdem
    # 0 = immer melden; Training/Quali sind nie stumm
    assert len(run(FAST_AT_70, {0: 0.0, 1: -400.0}, session=2, quiet=0)[1]) == 1
    assert len(run(FAST_AT_70, {0: 0.0, 1: -400.0}, session=1, quiet=3)[1]) == 1


def test_race_alert_after_quiet_laps():
    # 2 stille Runden (bis 126 s) -> das Auto kommt danach heran und wird gemeldet
    _, calls, _ = run(FAST_AT_70, {0: 0.0, 1: -400.0}, session=2, quiet=2)
    assert len(calls) == 1 and calls[0][0] - 1000.0 > 2 * L / 50


def test_gap_measured_correctly_after_one_lap():
    speeds = {0: lambda t: 50.0, 1: lambda t: 50.0}
    mon, calls, gaps = run(speeds, {0: 0.0, 1: -250.0}, T=100.0)
    assert not calls                                   # gleich schnell -> keine Meldung
    late = [b for t, b in gaps if t > 80]
    assert late and all(b[1] == pytest.approx(5.0, abs=0.15) for b in late)


def test_no_alert_for_car_already_close_or_falling_back():
    # Auto 1 klebt von Anfang an 2 s hinter dir (Start im Pulk), Auto 2 ist 2,5 s hinter dir und fällt zurück
    speeds = {0: lambda t: 50.0, 1: lambda t: 50.0, 2: lambda t: 48.0}
    _, calls, _ = run(speeds, {0: 0.0, 1: -100.0, 2: -125.0}, T=200.0)
    assert not calls


def test_pause_does_not_fake_a_gap():
    mon = livetraffic.TrafficMonitor(dict(gap_s=3.0), beep=lambda tone: None, say=lambda s: None)
    pos = {0: 0.0, 1: -250.0}
    now = 1000.0
    for k in range(int(80 * HZ)):
        now = 1000.0 + k / HZ
        pos[0] += 2.0
        pos[1] += 2.0
        mon.update(*frame(now, pos), now, "test")
    now += 60.0                                       # 60 s Pause (Menü)
    for k in range(10):
        now += 1 / HZ
        pos[0] += 2.0
        pos[1] += 2.0
        mon.update(*frame(now, pos), now, "test")
    assert mon.behind is not None and mon.behind[1] == pytest.approx(5.0, abs=0.3)
