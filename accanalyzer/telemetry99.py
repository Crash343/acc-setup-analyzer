"""Telemetrie-Runden in allen gespeicherten ACC-Setups auf 99 setzen.

ACC zeichnet MoTeC-Telemetrie nur auf, wenn im Setup unter Elektronik „Telemetrie-Runden“ > 0 steht. Neue Setups
(z. B. aus einem ACC-Preset gespeichert) haben oft 0 – dann fehlt die Aufnahme für die Analyse. Ist die Funktion
eingeschaltet, setzt das Tool beim Start in jeder Setup-Datei unter  Dokumente\\Assetto Corsa Competizione\\Setups
den Wert auf 99.

Geändert wird nur diese eine Zahl im Dateitext: Format, BOM und alle anderen Werte bleiben exakt gleich, ebenso das
Änderungsdatum der Datei (sonst wäre „Neuestes Setup verwenden“ danach falsch).
Die fest eingebauten ACC-Presets (Aggressive/Safe) sind keine Dateien – die kann kein Tool ändern; sobald ein Preset in
ACC unter eigenem Namen gespeichert ist, wird es beim nächsten Start mit erfasst.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import config

TARGET = 99
DEFAULTS = dict(enabled=False)
_RE = re.compile(rb'("telemetryLaps"\s*:\s*)(-?\d+)')


def load_settings() -> dict:
    return config.get("telemetry", DEFAULTS)


def save_settings(s: dict):
    config.put("telemetry", {k: s[k] for k in DEFAULTS if k in s})


def setups_dir() -> Path:
    from .livelog import docs_dir
    return docs_dir() / "Assetto Corsa Competizione" / "Setups"


def set_file(p: Path, laps: int = TARGET) -> bool | None:
    """True = geändert, False = stand schon auf `laps`, None = kein ACC-Setup (kein telemetryLaps)."""
    raw = p.read_bytes()
    m = _RE.search(raw)
    if not m:
        return None
    if int(m.group(2)) == laps:
        return False
    new = raw[:m.start(2)] + str(laps).encode() + raw[m.end(2):]
    json.loads(new.decode("utf-8-sig"))          # nur gültiges JSON zurückschreiben
    st = p.stat()
    p.write_bytes(new)
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))   # Änderungsdatum behalten
    return True


def apply_all(folder: Path | None = None, laps: int = TARGET) -> dict:
    """Alle Setups im Ordner (mit Unterordnern). Rückgabe: dict(changed, ok, skipped, errors: [(Datei, Fehler)])."""
    folder = Path(folder or setups_dir())
    out = dict(changed=0, ok=0, skipped=0, errors=[], folder=str(folder))
    if not folder.is_dir():
        return out
    for p in sorted(folder.rglob("*.json")):
        try:
            r = set_file(p, laps)
        except (OSError, ValueError) as e:
            out["errors"].append((str(p), str(e)))
            continue
        out["changed" if r else "ok" if r is False else "skipped"] += 1
    return out


def summary(r: dict) -> str:
    n = r["changed"] + r["ok"]
    if not n and not r["errors"]:
        return f"Telemetrie 99: keine Setups gefunden in {r['folder']}."
    txt = (f"Telemetrie 99: {r['changed']} Setup{'' if r['changed'] == 1 else 's'} geändert, "
           f"{r['ok']} hatten schon 99")
    if r["errors"]:
        txt += f", {len(r['errors'])} nicht lesbar/schreibbar ({Path(r['errors'][0][0]).name} …)"
    return txt + "."
