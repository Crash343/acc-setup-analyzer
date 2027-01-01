from types import SimpleNamespace as NS

from accanalyzer import livefocus
from accanalyzer.livefocus import FocusGuard

ACC, GUI, OTHER = 100, 200, 300


class FakeApi:
    def __init__(self):
        self.fg = ACC
        self.restored = []
        self.allow = True
        self.exes = {ACC: "AC2-Win64-Shipping.exe", GUI: "ACC-Analyzer.exe", OTHER: "Discord.exe"}

    def foreground(self):
        return self.fg

    def exe(self, h):
        return self.exes.get(h, "")

    def title(self, h):
        return {GUI: "ACC Setup-Analyzer", OTHER: "Discord"}.get(h, "")

    def is_window(self, h):
        return bool(h)

    def own_process(self, h):
        return h == GUI

    def restore(self, h):
        self.restored.append(h)
        if self.allow:
            self.fg = h
        return self.allow


def driving(speed=150.0, pit=0):
    return NS(speedKmh=speed), NS(status=2, isInPitLane=pit, isInPit=0)


def run(guard, api, seconds, start, **kw):
    p, g = driving(**kw)
    t = start
    while t < start + seconds:
        guard.update(p, g, t)
        t += 0.05
    return t


def test_focus_restored_and_thief_logged(tmp_path):
    api = FakeApi()
    log = tmp_path / "fokus.txt"
    fg = FocusGuard(api=api, log=log)
    t = run(fg, api, 1.0, 0.0)
    assert fg.acc == ACC and not api.restored
    api.fg = OTHER
    run(fg, api, 1.0, t)
    assert api.restored == [ACC]
    assert api.fg == ACC
    assert fg.count == 1 and "Discord.exe" in fg.events[-1]
    assert "Discord.exe" in log.read_text(encoding="utf-8")


def test_own_window_marked():
    api = FakeApi()
    fg = FocusGuard(api=api, log=None)
    fg._write = lambda *a: None
    t = run(fg, api, 0.5, 0.0)
    api.fg = GUI
    run(fg, api, 1.0, t)
    assert "dieses Programm" in fg.events[-1]


def test_no_action_in_pit_or_slow_or_disabled():
    for kw, settings in ((dict(pit=1), {}), (dict(speed=5.0), {}), ({}, dict(enabled=False))):
        api = FakeApi()
        fg = FocusGuard(settings, api=api)
        fg._write = lambda *a: None
        t = run(fg, api, 0.5, 0.0, **kw)
        api.fg = OTHER
        run(fg, api, 2.0, t, **kw)
        assert api.restored == [], (kw, settings)


def test_no_action_before_acc_seen():
    api = FakeApi()
    api.fg = OTHER
    fg = FocusGuard(api=api)
    run(fg, api, 2.0, 0.0)
    assert api.restored == []


def test_retry_is_rate_limited():
    api = FakeApi()
    api.allow = False
    fg = FocusGuard(api=api)
    fg._write = lambda *a: None
    t = run(fg, api, 0.5, 0.0)
    api.fg = OTHER
    run(fg, api, 3.0, t)
    assert 2 <= len(api.restored) <= 4      # etwa einmal je Sekunde, kein Dauerfeuer
    assert fg.count == 0 and "ging nicht" in fg.events[-1]


def test_settings_roundtrip(tmp_path, monkeypatch):
    from accanalyzer import livebalance
    monkeypatch.setattr(livebalance, "settings_path", lambda: tmp_path / "einstellungen.json")
    assert livefocus.load_settings()["enabled"] is True
    livefocus.save_settings(dict(enabled=False))
    assert livefocus.load_settings()["enabled"] is False
