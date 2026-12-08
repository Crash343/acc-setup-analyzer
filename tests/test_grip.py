"""Grip-Warnungen live (livegrip) und ABS/TC je Kurve (analysis.corner_grip / grip_text)."""
from types import SimpleNamespace

import numpy as np
import pandas as pd

from accanalyzer import analysis, livegrip

R = 0.33      # Radradius m
HZ = 25


def frame(v_kmh, slip=(0, 0, 0, 0), brake=0.0, gas=0.0, tc=0, abs_=0, g_lat=0.0):
    v = v_kmh / 3.6
    w = [v * (1 + s) / R for s in slip]
    p = SimpleNamespace(speedKmh=v_kmh, wheelAngularSpeed=w, brake=brake, gas=gas, accG=(g_lat, 0.0, 0.0),
                        tcinAction=tc, absInAction=abs_)
    return p, SimpleNamespace(isInPit=0, isInPitLane=0)


def monitor(**s):
    played = []
    m = livegrip.GripMonitor(dict(dict(sound=True), **s), play=played.append)
    m.beep = lambda kind: played.append(kind)       # ohne Ton-Thread
    t = 1000.0
    for _ in range(100):                            # 4 s frei rollen -> Radradius lernen
        t += 1 / HZ
        m.update(*frame(200, gas=0.5), t)
    assert m.calibrated
    return m, played, t


def run(m, t, seconds, **kw):
    for _ in range(int(seconds * HZ)):
        t += 1 / HZ
        m.update(*frame(**kw), t)
    return t


def test_learns_wheel_radius_and_slip():
    m, _, _ = monitor()
    p, _ = frame(150, slip=(-0.3, 0, 0, 0.1))
    sr = m.slip(p)
    assert abs(sr["fl"] + 0.3) < 0.01 and abs(sr["rr"] - 0.1) < 0.01


def test_front_lockup_beeps_once_per_event():
    m, played, t = monitor()
    t = run(m, t, 0.5, v_kmh=150, brake=0.9, slip=(-0.4, -0.1, -0.05, -0.05))
    assert played == ["lock"] and m.counts["lock"] == 1 and "VL" in m.events[-1]


def test_all_four_slow_is_a_slide_not_a_lockup():
    m, played, t = monitor()
    run(m, t, 0.5, v_kmh=150, brake=0.9, slip=(-0.35, -0.35, -0.35, -0.35))
    assert played == []


def test_short_abs_and_tc_do_not_beep_but_long_tc_does():
    m, played, t = monitor(tc_long_s=1.0, abs_long=True, abs_long_s=1.5)
    t = run(m, t, 0.8, v_kmh=120, brake=0.8, abs_=1, slip=(-0.12, -0.12, -0.05, -0.05))   # normales ABS-Regeln
    t = run(m, t, 0.6, v_kmh=120, gas=1.0, tc=1, slip=(0, 0, 0.08, 0.08))                  # kurzes TC-Regeln
    assert played == []
    t = run(m, t, 0.2, v_kmh=120, gas=1.0)
    run(m, t, 1.3, v_kmh=120, gas=1.0, tc=1, slip=(0, 0, 0.08, 0.08))                      # TC 1,3 s am Stück
    assert played == ["tc"]


def test_wheelspin_and_switch_off():
    m, played, t = monitor()
    run(m, t, 0.5, v_kmh=90, gas=1.0, slip=(0, 0, 0.35, 0.3))
    assert played == ["spin"]
    m2, played2, t2 = monitor(spin=False)
    run(m2, t2, 0.5, v_kmh=90, gas=1.0, slip=(0, 0, 0.35, 0.3))
    assert played2 == []


def _corner_df(lock_front: bool, n_laps=3):
    """Eine Kurve: Bremszone pos 0.10–0.20 (ABS regelt), Scheitel 0.20, Ausgang 0.20–0.30 (TC regelt)."""
    rows = []
    t = 0.0
    for lap in range(n_laps):
        for pos in np.linspace(0, 1, 2000, endpoint=False):
            brake = 0.8 if 0.10 <= pos < 0.20 else 0.0
            gas = 1.0 if 0.20 <= pos < 0.30 else 0.0
            in_abs = brake > 0 and pos >= 0.12
            sr_f = -0.4 if (lock_front and in_abs) else -0.1 if in_abs else 0.0
            rows.append(dict(t=t, lap=lap, pos=pos, brake=brake, gas=gas, speed=120.0, abs=1.0 if in_abs else 0.0,
                             tcs=1.0 if gas and pos < 0.27 else 0.0, sr_fl=sr_f, sr_fr=sr_f, sr_rl=-0.05 if brake else 0.0,
                             sr_rr=-0.05 if brake else 0.0))
            t += 0.05
    return pd.DataFrame(rows)


def test_corner_grip_counts_abs_tc_and_lockup():
    nb = analysis.CORNER_BINS
    g = analysis.corner_grip(_corner_df(False), int(0.10 * nb), int(0.20 * nb), int(0.25 * nb))
    assert abs(g["abs_s"] - 0.08 * 2000 * 0.05) < 0.3            # 8 % der Runde × 100 s
    assert g["lock_f"] == 0 and g["tc_share"] > 0.5
    txt, bad = analysis.grip_text(g)
    assert "ABS" in txt and "TC" in txt and bad                  # TC regelt fast den ganzen Ausgang -> stark
    g2 = analysis.corner_grip(_corner_df(True), int(0.10 * nb), int(0.20 * nb), int(0.25 * nb))
    assert g2["lock_f"] > 0.5 and g2["lock_r"] == 0
    assert "blockiert v." in analysis.grip_text(g2)[0]
