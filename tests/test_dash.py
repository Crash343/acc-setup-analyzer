from types import SimpleNamespace as NS

from accanalyzer import livedash
from accanalyzer.livedash import DashState, grade


def phys(pressure=26.5, core=85.0, brake=500.0, speed=150.0, fuel=40.0, imo=None):
    imo = imo or (core, core, core)
    return NS(speedKmh=speed, gear=4, fuel=fuel, wheelsPressure=[pressure] * 4, tyreCoreTemperature=[core] * 4,
              brakeTemp=[brake] * 4, tyreTempI=[imo[0]] * 4, tyreTempM=[imo[1]] * 4, tyreTempO=[imo[2]] * 4,
              airTemp=20.0, roadTemp=26.0, tcinAction=0, absInAction=1, brakeBias=0.58)


def graph(laps=0, session=2, left_ms=600_000.0, npos=0.5, pit=0):
    return NS(completedLaps=laps, position=3, iCurrentTime=61_234, iLastTime=120_500, iBestTime=119_900,
              sessionTimeLeft=left_ms, session=session, flag=0, isInPitLane=pit, isInPit=0, normalizedCarPosition=npos)


def test_grade_steps():
    w = (26.0, 27.0)
    assert [grade(x, w, 0.5) for x in (25.0, 25.8, 26.5, 27.2, 28.0)] == ["cold", "cool", "ok", "warm", "hot"]
    assert grade(26.5, None, 0.5) is None and grade(None, w, 0.5) is None


def test_lap_average_and_brake_peak():
    d = DashState()
    t = 0.0
    for i in range(200):                     # Runde 1: 25,5 psi / 70 °C
        d.update(phys(pressure=25.5, core=70.0, brake=700.0 if i == 50 else 300.0), graph(laps=0), t)
        t += 0.04
    for i in range(10):                      # neue Runde beginnt
        d.update(phys(pressure=27.6, core=99.0, brake=300.0), graph(laps=1), t)
        t += 0.04
    v = d.view()
    fl = v["wheels"]["fl"]
    assert abs(fl["p_avg"] - 25.5) < 1e-6 and fl["p_avg_g"] == "cool"
    assert abs(fl["core_avg"] - 70.0) < 1e-6 and fl["core_avg_g"] == "cool"
    assert fl["p_g"] == "hot" and fl["core_g"] == "warm"
    assert fl["brake"] == 700.0                # Spitze der letzten 20 s, nicht der momentane Wert
    assert fl["imo"] is None                   # innen/mitte/außen gleich -> nicht anzeigen
    assert v["lap"] == 2 and v["pos"] == 3 and v["last"] == 120.5 and v["abs"] and not v["tc"]
    for _ in range(600):                      # 24 s später ist die 700-°C-Spitze aus dem Fenster
        d.update(phys(brake=300.0), graph(laps=1), t)
        t += 0.04
    assert d.view()["wheels"]["fl"]["brake"] == 300.0


def test_slow_and_pit_samples_not_in_average():
    d = DashState()
    for i in range(300):
        d.update(phys(pressure=24.0, speed=10.0), graph(laps=0), i * 0.04)
    for i in range(300):
        d.update(phys(pressure=24.0), graph(laps=0, pit=1), 12 + i * 0.04)
    d.update(phys(), graph(laps=1), 30.0)
    assert d.lap_avg is None                   # keine Runde in Fahrt -> kein Ø


def test_wet_has_no_targets():
    d = DashState()
    d.update(phys(pressure=30.5, core=60.0), graph(), 0.0, compound="wet_compound")
    fl = d.view()["wheels"]["fl"]
    assert fl["p_g"] is None and fl["core_g"] is None and fl["brake_g"] == "ok"


def test_imo_shown_when_different():
    d = DashState()
    d.update(phys(imo=(90.0, 85.0, 78.0)), graph(), 0.0)
    fl = d.view()["wheels"]["fl"]
    assert fl["imo"] == (90.0, 85.0, 78.0) and fl["imo_g"] == ["ok", "ok", "ok"]


def test_fuel_only_from_measured_laps():
    d = DashState()
    d.update(phys(fuel=20.0), graph(left_ms=600_000.0, npos=0.5), 0.0)
    assert d.view(NS(used=[], durs=[]))["per_lap"] is None
    v = d.view(NS(used=[3.0, 3.2], durs=[120.0, 120.0]))
    assert abs(v["per_lap"] - 3.1) < 1e-9
    # 600 s Rest, 120 s/Runde, halbe Runde gefahren: Ziel bei Überfahrt 6 -> noch 5,5 Runden
    assert abs(v["to_go"] - 5.5) < 1e-9
    assert abs(v["need"] - 17.05) < 1e-9 and abs(v["spare"] - 2.95) < 1e-9
    d.update(phys(fuel=20.0), graph(session=1), 1.0)            # Quali: keine Hochrechnung bis Ziel
    v = d.view(NS(used=[3.0], durs=[120.0]))
    assert v["to_go"] is None and abs(v["fuel_laps"] - 20.0 / 3.0) < 1e-9


def test_flag_and_unknown_times():
    d = DashState()
    g = graph()
    g.flag, g.iLastTime, g.iBestTime = 1, 0, 2147483647
    d.update(phys(), g, 0.0)
    v = d.view()
    assert v["flag"][0] == "BLAUE FLAGGE" and v["last"] is None and v["best"] is None
    assert livedash.FLAGS[2][0] == "GELBE FLAGGE"
