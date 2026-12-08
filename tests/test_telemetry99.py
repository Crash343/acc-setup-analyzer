"""Telemetrie-Runden in allen Setups auf 99: nur die eine Zahl ändern, Format/BOM/Änderungsdatum bleiben."""
import json
import os

from accanalyzer import telemetry99

SETUP = ('{\r\n\t"carName": "mclaren_720s_gt3_evo",\r\n\t"basicSetup":\r\n\t{\r\n\t\t"electronics":\r\n\t\t{\r\n'
         '\t\t\t"tC1": 2,\r\n\t\t\t"abs": 3,\r\n\t\t\t"telemetryLaps": {n}\r\n\t\t}\r\n\t}\r\n}')


def _write(p, n, bom=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((b"\xef\xbb\xbf" if bom else b"") + SETUP.replace("{n}", str(n)).encode())
    os.utime(p, (1_600_000_000, 1_600_000_000))


def test_sets_99_and_keeps_everything_else(tmp_path):
    a = tmp_path / "mclaren_720s_gt3_evo" / "Silverstone" / "race.json"
    b = tmp_path / "mclaren_720s_gt3_evo" / "Monza" / "quali.json"
    c = tmp_path / "ferrari_296_gt3" / "spa" / "ok.json"
    d = tmp_path / "other.json"
    _write(a, 0)
    _write(b, 5, bom=True)
    _write(c, 99)
    d.write_text('{"foo": 1}', encoding="utf-8")
    r = telemetry99.apply_all(tmp_path)
    assert (r["changed"], r["ok"], r["skipped"], r["errors"]) == (2, 1, 1, [])
    raw = a.read_bytes()
    assert raw == SETUP.replace("{n}", "99").encode()                    # nur die Zahl geändert, Tabs/CRLF gleich
    assert b.read_bytes().startswith(b"\xef\xbb\xbf")                       # BOM bleibt
    assert json.loads(b.read_bytes().decode("utf-8-sig"))["basicSetup"]["electronics"]["telemetryLaps"] == 99
    assert int(a.stat().st_mtime) == 1_600_000_000                          # Änderungsdatum unverändert
    assert d.read_text(encoding="utf-8") == '{"foo": 1}'
    assert telemetry99.apply_all(tmp_path)["changed"] == 0                  # zweiter Lauf ändert nichts
    assert "2 Setups geändert" in telemetry99.summary(r)


def test_setting_is_persisted(tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    assert telemetry99.load_settings()["enabled"] is False
    telemetry99.save_settings(dict(enabled=True))
    assert telemetry99.load_settings()["enabled"] is True
    cfg = json.loads((tmp_path / "Documents" / "ACC-Analyse" / "einstellungen.json").read_text(encoding="utf-8"))
    assert cfg["telemetry"] == {"enabled": True}


def test_missing_folder(tmp_path):
    r = telemetry99.apply_all(tmp_path / "gibtsnicht")
    assert r["changed"] == 0 and "keine Setups" in telemetry99.summary(r)
