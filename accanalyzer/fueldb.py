"""Sprit-Datenbank: gemessener Verbrauch und Rundenzeit je Wagen + Strecke.

Gemessen wird während der Fahrt (LiveFuel im Live-Mitschnitt): Sprit beim Überfahren der Ziellinie, nur saubere
Runden. Ab 2 Runden steht die Session als Messung in der Datenbank – ohne dass eine Auswertung laufen muss.
Nur echte Messwerte, keine Schätzungen. Der Rennrechner nimmt daraus für Wagen + Strecke den Median
des Verbrauchs und der Rundenzeit und rechnet mit der Renndauer die Liter aus.

Datei: Dokumente\\ACC-Analyse\\sprit_datenbank.json
  {"entries": {"<wagen>|<strecke>": {"car", "track", "samples": {"<id>": {date, src, per_lap, lap, laps}}}}}
Dieselbe Fahrt (gleiche Startmenge, Beginn innerhalb von SAME_S) ersetzt die alte Messung statt doppelt zu zählen –
egal ob sie zuerst live und später aus der MoTeC-Aufnahme ausgewertet wird.
"""
from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

MIN_LAPS = 2.0          # kürzere Sessions sind zu ungenau für den Verbrauch
SAME_S = 600.0          # gleiche Startmenge und Beginn so nah beieinander -> dieselbe Fahrt


def db_path() -> Path:
    from .livelog import docs_dir
    return docs_dir() / "ACC-Analyse" / "sprit_datenbank.json"


def key(car: str, track: str) -> str:
    return f"{str(car).strip().lower()}|{str(track).strip().lower()}"


def nice(name: str) -> str:
    """'mclaren_720s_gt3_evo' -> 'Mclaren 720s Gt3 Evo'; 'Silverstone' bleibt."""
    s = str(name).replace("_", " ").strip()
    return s[:1].upper() + s[1:] if s else "?"


def load(path: Path | None = None) -> dict:
    try:
        d = json.loads((path or db_path()).read_text(encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("entries"), dict):
            return d
    except (OSError, ValueError):
        pass
    return {"entries": {}}


def save(db: dict, path: Path | None = None) -> bool:
    p = path or db_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")
        return True
    except OSError:
        return False


def add_samples(db: dict, car: str, track: str, samples: dict) -> int:
    """samples: {id: dict(per_lap, lap, laps, src, date)}. Gibt die Zahl neuer/geänderter Messungen zurück."""
    if not car or not track or car == "?" or track == "?":
        return 0
    e = db["entries"].setdefault(key(car, track), dict(car=str(car), track=str(track), samples={}))
    n = 0
    for sid, smp in samples.items():
        if not smp.get("per_lap") or smp["per_lap"] <= 0 or (smp.get("laps") or 0) < MIN_LAPS:
            continue
        for old_id, old in list(e["samples"].items()):          # dieselbe Fahrt schon drin -> ersetzen
            if old_id != sid and _same_drive(old, smp):
                del e["samples"][old_id]
                n += 1
        if e["samples"].get(sid) != smp:
            e["samples"][sid] = smp
            n += 1
    if not e["samples"]:
        del db["entries"][key(car, track)]
    return n


def _same_drive(a: dict, b: dict) -> bool:
    if a.get("t") is None or b.get("t") is None or a.get("fuel_start") is None or b.get("fuel_start") is None:
        return False
    return abs(a["t"] - b["t"]) < SAME_S and abs(a["fuel_start"] - b["fuel_start"]) < 0.15


def samples_from_eval(meta: dict, evals: dict) -> dict:
    """Messungen aus einer Auswertung (pipeline.evaluate): je Session mit gemessenem Sprit eine Messung."""
    from .pipeline import fuel_left   # Messwerte je Session (nur gemessen)
    ss = {s["id"]: s for s in meta.get("sessions") or []}
    base = str(meta.get("source") or "?")
    if meta.get("rec_start"):
        base += "@" + str(int(meta["rec_start"]))
    out = {}
    for e in (evals or {}).values():
        for r in e.get("fuel") or fuel_left(meta, e["res"]):
            if not r.get("per_lap"):
                continue
            s = ss.get(r["session"]) or {}
            lap = s.get("median") if s.get("laps_valid") else None
            lap = lap or e["res"].stats.get("lap_ref")
            ts = (meta.get("rec_start") or time.time()) + (s.get("start") or 0)
            out[f"{base}#{r['session']}"] = dict(
                per_lap=round(r["per_lap"], 3), lap=round(lap, 2) if lap else None, laps=round(r["laps"], 1),
                fuel_start=round(r["start"], 2), t=round(ts),
                src=f"{r['label']} ({'Live' if str(meta.get('source')) == 'Live (ACC)' else 'Aufnahme'})",
                date=time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)))
    return out


def record(meta: dict, evals: dict, path: Path | None = None) -> int:
    """Messungen einer Auswertung in die Datenbank schreiben. Gibt die Zahl neuer/geänderter Messungen zurück."""
    smp = samples_from_eval(meta, evals)
    if not smp:
        return 0
    db = load(path)
    n = add_samples(db, meta.get("car"), meta.get("track"), smp)
    if n:
        save(db, path)
    return n


SESSION_NAMES = {0: "Training", 1: "Quali", 2: "Rennen", 3: "Hotlap", 4: "Time Attack", 7: "Hotstint", 8: "Superpole"}
GAP_S = 2.0          # so lange keine Daten (Pause, Menü, Replay) -> diese Runde zählt nicht
REFUEL_L = 0.3       # Sprit gestiegen -> nachgetankt/zurückgesetzt, Runde zählt nicht


class LiveFuel:
    """Misst während der Fahrt (Live-Mitschnitt) den Verbrauch je Runde und schreibt ihn selbst in die Datenbank –
    ohne dass dafür eine Auswertung laufen muss.

    Gezählt wird von Ziellinie zu Ziellinie (Sprit beim Überfahren, ca. 25 Hz). Eine Runde zählt nicht, wenn darin
    Box/Boxengasse, eine Pause/Lücke oder Nachtanken vorkam. Ab MIN_LAPS sauberen Runden steht die Messung in der
    Datenbank und wird nach jeder weiteren Runde aktualisiert (eine Messung je Session)."""

    def __init__(self, path: Path | None = None):
        self.path = path
        self.saved = 0              # Zähler: so oft wurde geschrieben (Fenster aktualisiert dann die Liste)
        self.last = None            # (car, track) der letzten geschriebenen Messung
        self.error = None
        self._reset(None, 0.0)

    def _reset(self, key, now: float):
        self.key = key
        self.t0 = now
        self._laps = None           # completedLaps beim letzten Bild
        self._cross = None          # (Sprit, Zeit) an der letzten Ziellinie
        self._clean = False         # aktuelle Runde bisher ohne Box/Pause/Nachtanken
        self._fuel = None
        self._now = None
        self.used: list[float] = []
        self.durs: list[float] = []
        self.fuel_start = None

    def update(self, p, g, now: float, car: str, track: str) -> bool:
        """Ein Live-Bild (nur aufrufen, wenn ACC live ist). True, wenn die Datenbank geschrieben wurde."""
        laps, fuel = int(g.completedLaps), float(p.fuel)
        key = (int(g.session), str(car), str(track))
        if key != self.key or (self._laps is not None and laps < self._laps):
            self._reset(key, now)
        if fuel <= 0:            # Garage/Menü: ACC liefert dann lauter Nullen -> nichts messen, Runde ungültig
            if self._laps is not None and laps != self._laps:
                self._cross = None
            self._clean, self._now, self._laps = False, now, laps
            return False
        if self._now is not None and now - self._now > GAP_S:
            self._clean = False
        if g.isInPit or getattr(g, "isInPitLane", 0):
            self._clean = False
        if self._fuel is not None and fuel > self._fuel + REFUEL_L:
            self._clean = False
        self._now, self._fuel = now, fuel
        wrote = False
        if self._laps is not None and laps != self._laps:
            if laps == self._laps + 1 and self._cross is not None and self._clean:
                used, dur = self._cross[0] - fuel, now - self._cross[1]
                if used > 0 and dur > 0:
                    if not self.used:
                        self.fuel_start = self._cross[0]
                    self.used.append(used)
                    self.durs.append(dur)
                    wrote = self._write(car, track)
            self._cross, self._clean = (fuel, now), laps == self._laps + 1
        self._laps = laps
        return wrote

    def sample(self) -> dict | None:
        n = len(self.used)
        if n < MIN_LAPS:
            return None
        typ = self.key[0] if self.key else None
        return dict(per_lap=round(sum(self.used) / n, 3), lap=round(statistics.median(self.durs), 2), laps=float(n),
                    fuel_start=round(self.fuel_start, 2), t=round(self.t0),
                    src=f"{SESSION_NAMES.get(typ, 'Session')} (Live)",
                    date=time.strftime("%Y-%m-%d %H:%M", time.localtime(self.t0)))

    def _write(self, car: str, track: str) -> bool:
        smp = self.sample()
        if smp is None:
            return False
        try:
            db = load(self.path)
            if add_samples(db, car, track, {f"live@{int(self.t0)}#{self.key[0]}": smp}) and not save(db, self.path):
                self.error = f"kann {self.path or db_path()} nicht schreiben"
                return False
            self.saved += 1
            self.last = (car, track)
            self.error = None
            return True
        except Exception as e:       # Datenbank darf den Mitschnitt nie stören
            self.error = str(e)
            return False


def summary(db: dict, car: str, track: str) -> dict | None:
    """Median von Verbrauch und Rundenzeit über alle Messungen für Wagen + Strecke."""
    e = db["entries"].get(key(car, track))
    if not e or not e["samples"]:
        return None
    sm = list(e["samples"].values())
    laps = [s["lap"] for s in sm if s.get("lap")]
    return dict(car=e["car"], track=e["track"], n=len(sm),
                per_lap=statistics.median(s["per_lap"] for s in sm),
                lap=statistics.median(laps) if laps else None,
                last=max(s.get("date") or "" for s in sm))


def cars(db: dict) -> list[str]:
    return sorted({e["car"] for e in db["entries"].values()}, key=str.lower)


def tracks(db: dict, car: str | None = None) -> list[str]:
    return sorted({e["track"] for e in db["entries"].values() if car is None or e["car"].lower() == str(car).lower()},
                  key=str.lower)


def delete(db: dict, car: str, track: str, sample_id: str | None = None):
    """Ganzen Eintrag (Wagen + Strecke) oder eine einzelne Messung löschen."""
    k = key(car, track)
    if k not in db["entries"]:
        return
    if sample_id is None:
        del db["entries"][k]
    else:
        db["entries"][k]["samples"].pop(sample_id, None)
        if not db["entries"][k]["samples"]:
            del db["entries"][k]
