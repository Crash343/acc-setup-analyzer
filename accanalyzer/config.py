"""Gemeinsame Einstellungsdatei des Tools: Dokumente\\ACC-Analyse\\einstellungen.json (neben der Sprit-Datenbank).

Jeder Bereich hat einen eigenen Schlüssel (z. B. "balance", "traffic", "grip", "telemetry"); get/put lesen und schreiben
nur ihren Bereich und lassen die anderen unverändert.
"""
from __future__ import annotations

import json
from pathlib import Path


def path() -> Path:
    from .livelog import docs_dir
    return docs_dir() / "ACC-Analyse" / "einstellungen.json"


def _read(p: Path) -> dict:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def get(section: str, defaults: dict) -> dict:
    """Einstellungen eines Bereichs; unbekannte Schlüssel werden ignoriert, fehlende kommen aus defaults."""
    s = dict(defaults)
    sec = _read(path()).get(section)
    if isinstance(sec, dict):
        s.update({k: v for k, v in sec.items() if k in defaults})
    return s


def put(section: str, values: dict):
    p = path()
    data = _read(p)
    data[section] = values
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
