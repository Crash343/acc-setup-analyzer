"""Grip-Warnungen in Echtzeit: blockierende Räder, durchdrehende Räder und TC/ABS im Dauereinsatz.

Bewusst KEIN Ton bei jedem TC- oder ABS-Eingriff: Bei GT3 regelt das ABS in fast jeder harten Bremszone kurz, und leichtes
TC-Regeln am Kurvenausgang ist gewollt. Gemeldet werden nur echte Ausreißer:

  * Blockieren: ein Rad dreht beim Bremsen deutlich langsamer als das Auto fährt (Schlupf < LOCK_SR), trotz ABS.
  * Wheelspin:  ein Hinterrad dreht beim Gasgeben deutlich schneller (Schlupf > SPIN_SR).
  * TC lang:    die Traktionskontrolle regelt ohne Pause länger als tc_long_s.
  * ABS lang:   das ABS regelt ohne Pause länger als abs_long_s (Standard aus – siehe oben).

Radschlupf = Radumfangsgeschwindigkeit / Fahrzeuggeschwindigkeit − 1. Den Radradius lernt das Tool während der Fahrt
aus Phasen ohne Bremse, Gas-Stöße und Kurven (wie analysis.prepare für MoTeC-Daten).

Töne (klar anders als die Balance-Klicks): Blockieren = zwei tiefe Brummtöne, Wheelspin = drei schnelle hohe Töne,
TC/ABS lang = ein mittlerer langer Ton.
"""
from __future__ import annotations

import json
import queue
import threading
import time
from pathlib import Path

WHEELS = ("fl", "fr", "rl", "rr")
# tc_long_s / abs_long_s: Annahmen ohne Quelle (Startwerte)
DEFAULTS = dict(lock=True, spin=True, tc_long=True, abs_long=False, tc_long_s=1.0, abs_long_s=1.5, sound=True)
# Rennreifen haften am besten bei ca. 5–15 % Schlupf (belegt) – die Grenzen liegen bewusst klar darüber.
LOCK_SR = -0.25        # Schlupf beim Bremsen: darunter blockiert das Rad (ABS regelt um ca. −0,10 … −0,15)
SPIN_SR = 0.20         # Schlupf hinten beim Gas: darüber dreht das Rad durch
LOCK_HOLD_S = 0.12     # so lange muss der Zustand anliegen (keine Fehlalarme bei Bodenwellen/Curbs)
SPIN_HOLD_S = 0.20
MIN_KMH = 50
COOLDOWN_S = 2.0       # dieselbe Meldung frühestens wieder nach … s
CAL_MIN = 60           # so viele freie Samples, bevor der Radradius gilt
TONES = {"lock": ((330, 160), (330, 160)), "spin": ((1600, 60), (1600, 60), (1600, 60)),
         "tc": ((900, 260),), "abs": ((700, 260),)}
NAMES = {"lock": "Blockieren", "spin": "Wheelspin", "tc": "TC lang", "abs": "ABS lang"}
WHEEL_DE = {"fl": "VL", "fr": "VR", "rl": "HL", "rr": "HR"}


def settings_path() -> Path:
    from .livelog import docs_dir
    return docs_dir() / "ACC-Analyse" / "einstellungen.json"


def load_settings() -> dict:
    s = dict(DEFAULTS)
    try:
        s.update({k: v for k, v in json.loads(settings_path().read_text(encoding="utf-8")).get("grip", {}).items()
                  if k in DEFAULTS})
    except (OSError, ValueError, AttributeError):
        pass
    return s


def save_settings(s: dict):
    p = settings_path()
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        data = {}
    data["grip"] = {k: s[k] for k in DEFAULTS if k in s}
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def _play(kind: str):
    try:
        import winsound
        for i, (f, ms) in enumerate(TONES[kind]):
            if i:
                time.sleep(0.04)
            winsound.Beep(f, ms)
    except Exception:
        pass


class GripMonitor:
    """update() kommt mit jedem Live-Sample aus dem Mitschnitt-Thread; Töne spielt ein eigener Thread."""

    def __init__(self, settings: dict | None = None, play=_play):
        self.s = dict(DEFAULTS, **(settings or {}))
        self._play = play
        self._q: queue.Queue = queue.Queue(maxsize=4)
        self._thread: threading.Thread | None = None
        self.counts = {k: 0 for k in NAMES}
        self.events: list[str] = []
        self.reset_calibration()

    def reset_calibration(self):
        self._r = {w: None for w in WHEELS}     # Radradius m (gelernt)
        self._n = {w: 0 for w in WHEELS}
        self._since = {}                        # Zustand -> seit wann
        self._last = {k: 0.0 for k in NAMES}
        self._prev_t = None

    def reset_counts(self):
        self.counts = {k: 0 for k in NAMES}
        self.events = []

    @property
    def calibrated(self) -> bool:
        return all(self._n[w] >= CAL_MIN for w in WHEELS)

    # ------------------------------------------------------------------ Messung
    def slip(self, p) -> dict | None:
        v = p.speedKmh / 3.6
        if v < 5:
            return None
        out = {}
        for i, w in enumerate(WHEELS):
            r = self._r[w]
            if r is None or self._n[w] < CAL_MIN:
                return None
            out[w] = abs(p.wheelAngularSpeed[i]) * r / v - 1.0
        return out

    def _calibrate(self, p):
        v = p.speedKmh / 3.6
        free = (p.brake < 0.02 and p.gas < 0.9 and p.speedKmh > 80 and abs(p.accG[0]) < 0.3 and abs(p.accG[2]) < 0.15)
        if not free:
            return
        for i, w in enumerate(WHEELS):
            om = abs(p.wheelAngularSpeed[i])
            if om < 1:
                continue
            r = v / om
            if self._r[w] is None:
                self._r[w] = r
            else:
                self._r[w] += (r - self._r[w]) * (0.05 if self._n[w] < CAL_MIN else 0.01)
            self._n[w] += 1

    def _hold(self, key: str, on: bool, now: float) -> float:
        """Wie lange liegt der Zustand schon ununterbrochen an (0 = gerade nicht)."""
        if not on:
            self._since.pop(key, None)
            return 0.0
        t0 = self._since.setdefault(key, now)
        return now - t0

    def update(self, p, g, now: float):
        if self._prev_t is not None and now - self._prev_t > 1.0:     # Pause/Menü -> Zustände verwerfen
            self._since.clear()
        self._prev_t = now
        if getattr(g, "isInPit", 0) or getattr(g, "isInPitLane", 0):
            self._since.clear()
            return
        self._calibrate(p)
        if p.speedKmh < MIN_KMH:
            self._since.clear()
            return
        s = self.s
        sr = self.slip(p)
        if sr is not None:
            if s.get("lock"):
                front, rear = min(sr["fl"], sr["fr"]), min(sr["rl"], sr["rr"])
                # nur eine Achse zu langsam = blockiert; alle vier zu langsam = Auto rutscht seitlich
                bad = [w for w in WHEELS if p.brake > 0.2 and sr[w] < LOCK_SR
                       and (rear if w in ("fl", "fr") else front) > LOCK_SR / 2]
                if self._hold("lock", bool(bad), now) >= LOCK_HOLD_S:
                    self._fire("lock", now, bad)
            if s.get("spin"):
                bad = [w for w in ("rl", "rr") if p.gas > 0.5 and p.brake < 0.05 and sr[w] > SPIN_SR]
                if self._hold("spin", bool(bad), now) >= SPIN_HOLD_S:
                    self._fire("spin", now, bad)
        if s.get("tc_long") and self._hold("tc", bool(getattr(p, "tcinAction", 0)), now) >= float(s["tc_long_s"]):
            self._fire("tc", now)
        if s.get("abs_long") and self._hold("abs", bool(getattr(p, "absInAction", 0)), now) >= float(s["abs_long_s"]):
            self._fire("abs", now)

    def _fire(self, kind: str, now: float, wheels=()):
        self._since.pop(kind, None)                  # neu zählen erst nach Unterbrechung
        if now - self._last[kind] < COOLDOWN_S:
            return
        self._last[kind] = now
        self.counts[kind] += 1
        txt = NAMES[kind] + (" " + "/".join(WHEEL_DE[w] for w in wheels) if wheels else "")
        self.events = (self.events + [f"{time.strftime('%H:%M:%S', time.localtime(now))} {txt}"])[-20:]
        if self.s.get("sound"):
            self.beep(kind)

    # ------------------------------------------------------------------ Ton
    def beep(self, kind: str):
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._sound_loop, daemon=True)
            self._thread.start()
        try:
            self._q.put_nowait(kind)
        except queue.Full:
            pass

    def _sound_loop(self):
        while True:
            kind = self._q.get()
            if kind is None:
                return
            self._play(kind)

    def stop(self):
        try:
            self._q.put_nowait(None)
        except queue.Full:
            pass

    def counts_text(self) -> str:
        return " · ".join(f"{NAMES[k]} {self.counts[k]}" for k in NAMES)
