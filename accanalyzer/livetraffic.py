"""Verkehr von hinten: meldet, wenn ein schnelleres Auto auf `gap_s` Sekunden (Standard 3 s) herangefahren ist.

Das ACC Shared Memory liefert für jedes Auto nur die Weltkoordinaten (graphics.carCoordinates), aber nicht dessen
Position auf der Strecke. Deshalb:

1. Aus der eigenen Fahrt entsteht eine Streckenkarte: je Streckenstück (normalizedCarPosition in N_BINS Stücken) die
   Koordinaten und der Zeitpunkt, an dem DU zuletzt dort warst.
2. Jedes andere Auto wird auf diese Karte projiziert -> seine Streckenposition.
3. Abstand hinter dir = jetzt − Zeitpunkt, an dem du an seiner Position warst. Das ist genau die Zeit, die er bis zu
   deiner jetzigen Stelle braucht, wenn er so schnell ist wie du (Standard-Definition eines Zeitabstands).
4. Aufholen = Steigung dieses Abstands über die letzten Sekunden (s je Sekunde; × Rundenzeit = s je Runde).

Meldung (Ton + optional Sprachansage), wenn ein Auto vorher weiter als `gap_s` + REARM weg war, jetzt innerhalb von
`gap_s` ist und aufholt. Danach erst wieder, wenn es zurückgefallen ist – so piept es nicht im Pulk beim Start.
"""
from __future__ import annotations

import math
import subprocess
import sys
import threading
import time
from collections import deque

import numpy as np

N_BINS = 1000          # Streckenstücke (≈ 5 m bei 5 km)
MAX_OFF_M = 30.0       # weiter weg von der eigenen Linie -> Garage/Box, ignorieren
MAX_GAP_S = 30.0       # nur Autos bis so weit hinter dir beobachten
REARM_S = 0.4          # erst wieder melden, wenn das Auto weiter als gap_s + REARM_S zurückgefallen war
SLOPE_WINDOW_S = 5.0   # Aufhol-Rate aus den letzten Sekunden
MIN_CLOSING = 0.002    # s/s – darunter holt das Auto nicht (messbar) auf (≈ 0,25 s je 2-min-Runde)
UPDATE_S = 0.2         # Gegner nur 5× je Sekunde auswerten
RACE_SESSION = 2       # ACC_SESSION_TYPE Rennen
# race_quiet_laps: im Rennen erst nach so vielen gefahrenen Runden melden (Start/Pulk: sonst Dauer-Ansage)
DEFAULTS = dict(enabled=True, gap_s=3.0, sound=True, voice=True, tone=1000, race_quiet_laps=3)


def load_settings() -> dict:
    from .livebalance import settings_path
    import json
    s = dict(DEFAULTS)
    try:
        s.update({k: v for k, v in json.loads(settings_path().read_text(encoding="utf-8")).get("traffic", {}).items()
                  if k in DEFAULTS})
    except (OSError, ValueError, AttributeError):
        pass
    return s


def save_settings(s: dict):
    from .livebalance import settings_path
    import json
    p = settings_path()
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        data = {}
    data["traffic"] = {k: s[k] for k in DEFAULTS if k in s}
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def _beep_pattern(tone: int):
    try:
        import winsound
        for f in (tone, int(tone * 1.25), int(tone * 1.5)):
            winsound.Beep(f, 90)
    except Exception:
        pass


_SPEAK_PS = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
             "$s.Rate = 2; $r = New-Object IO.StreamReader([Console]::OpenStandardInput(), [Text.Encoding]::UTF8); "
             "while ($null -ne ($l = $r.ReadLine())) { if ($l) { $s.Speak($l) } }")


class _Speaker:
    """Ein einziger, unsichtbarer Sprachprozess, der beim Einschalten des Mitschnitts startet und dann Zeilen vorliest.

    Früher startete jede Ansage einen neuen PowerShell-Prozess – mitten in der Fahrt. Ein neu startender Prozess kann
    unter Windows den Fokus kurz an sich ziehen, und ACC im Vollbild minimiert sich dann. Jetzt entsteht während der
    Fahrt kein neuer Prozess mehr; Ansagen gehen nur noch als Textzeile an den laufenden Prozess."""

    def __init__(self):
        self._p: subprocess.Popen | None = None
        self._lock = threading.Lock()

    def start(self) -> bool:
        if sys.platform != "win32":
            return False
        with self._lock:
            if self._p is not None and self._p.poll() is None:
                return True
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0                                      # SW_HIDE
            try:
                self._p = subprocess.Popen(
                    ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", _SPEAK_PS],
                    stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, startupinfo=si,
                    creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            except Exception:
                self._p = None
            return self._p is not None

    def say(self, text: str, restart: bool = False):
        """Liest vor. Ohne restart wird nichts gestartet: läuft der Prozess nicht, bleibt es still (lieber keine
        Ansage als ein neuer Prozess mitten in der Fahrt)."""
        if restart:
            self.start()
        p = self._p
        if p is None or p.poll() is not None:
            return
        try:
            p.stdin.write(text.replace("\n", " ").encode("utf-8") + b"\n")
            p.stdin.flush()
        except Exception:
            pass

    def stop(self):
        with self._lock:
            p, self._p = self._p, None
        if p is not None:
            try:
                p.stdin.close()
                p.terminate()
            except Exception:
                pass


SPEAKER = _Speaker()


def _say(text: str):
    """Sprachansage über die Windows-Sprachausgabe (System.Speech) im vorab gestarteten, unsichtbaren Prozess."""
    SPEAKER.say(text)


def speech_text(gap_s: float) -> str:
    return f"Achtung, schnelleres Auto hinter dir, {gap_s:.0f} Sekunden".replace(".", ",")


class _Car:
    __slots__ = ("hist", "armed", "gap", "slope", "seen")

    def __init__(self):
        self.hist: deque = deque()   # (t, gap)
        self.armed = False           # war schon weiter weg als gap_s + REARM_S
        self.gap = None
        self.slope = 0.0
        self.seen = 0.0


class TrafficMonitor:
    """update() kommt mit jedem Live-Sample aus dem Mitschnitt-Thread; Meldungen laufen in einem eigenen Thread."""

    def __init__(self, settings: dict | None = None, beep=_beep_pattern, say=_say):
        self.s = dict(DEFAULTS, **(settings or {}))
        self._beep, self._say = beep, say
        self._lock = threading.Lock()
        self.reset()

    def reset(self):
        self.key = None
        self._xyz = np.full((N_BINS, 3), np.nan)
        self._tme = np.full(N_BINS, np.nan)        # Zeitpunkt, an dem du zuletzt in diesem Stück warst
        self._cars: dict[int, _Car] = {}
        self._last_now = None
        self._last_eval = 0.0
        self._lap_s = None
        self.behind = None                        # (carID, gap s, Aufholen s/Runde) – nächstes Auto hinter dir
        self.events: list[str] = []
        self.alerts = 0
        self._alert_until = 0.0
        self.quiet_left = 0                       # Rennstart: so viele Runden noch keine Meldung

    def _quiet_laps_left(self, g) -> int:
        try:
            n = int(self.s.get("race_quiet_laps", 0) or 0)
        except (TypeError, ValueError):
            n = 0
        if n <= 0 or int(getattr(g, "session", -1)) != RACE_SESSION:
            return 0
        return max(0, n - int(getattr(g, "completedLaps", 0)))

    # ------------------------------------------------------------------ Messung
    def update(self, p, g, now: float, key=None):
        if not self.s.get("enabled", True):
            self.behind = None
            return
        if key != self.key:
            self.reset()
            self.key = key
        if self._last_now is not None and now - self._last_now > 1.0:
            # Pause/Replay/Menü: deine Zeitpunkte um die Pause verschieben, Gegner-Verläufe neu beginnen
            shift = now - self._last_now
            self._tme += shift
            for c in self._cars.values():
                c.hist.clear()
        self._last_now = now
        self.quiet_left = self._quiet_laps_left(g)
        if g.iLastTime and g.iLastTime > 0:
            self._lap_s = g.iLastTime / 1000.0
        ids = [int(g.carID[i]) for i in range(max(0, min(int(g.activeCars), 60)))]
        me = next((i for i, cid in enumerate(ids) if cid == int(g.playerCarID)), None)
        if me is None:
            return
        my = np.array(g.carCoordinates[me][:], dtype=float)
        pos = float(g.normalizedCarPosition)
        in_pit = bool(g.isInPit or getattr(g, "isInPitLane", 0))
        if not in_pit and p.speedKmh > 20 and 0.0 <= pos <= 1.0 and np.any(my):
            b = min(int(pos * N_BINS), N_BINS - 1)
            self._xyz[b] = my
            self._tme[b] = now
        if in_pit or now - self._last_eval < UPDATE_S:
            if in_pit:
                self.behind = None
            return
        self._last_eval = now
        self._eval_cars(g, ids, me, pos, now)

    def _project(self, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Weltkoordinaten -> (Streckenposition 0..1, Abstand zur eigenen Linie in m); nur bekannte Stücke."""
        known = ~np.isnan(self._xyz[:, 0])
        idx = np.flatnonzero(known)
        if len(idx) < 20:
            return np.full(len(pts), np.nan), np.full(len(pts), np.inf)
        ref = self._xyz[idx]
        d2 = ((pts[:, None, :] - ref[None, :, :]) ** 2).sum(axis=2)
        k = d2.argmin(axis=1)
        dist = np.sqrt(d2[np.arange(len(pts)), k])
        # Feinposition: auf die Strecke zum Nachbarstück projizieren (Auflösung kleiner als ein Stück)
        b = idx[k].astype(float)
        nxt = np.minimum(k + 1, len(idx) - 1)
        a_xyz, n_xyz = ref[k], ref[nxt]
        seg = n_xyz - a_xyz
        L2 = (seg ** 2).sum(axis=1)
        ok = (L2 > 1e-6) & (idx[nxt] - idx[k] == 1)
        tt = np.where(ok, ((pts - a_xyz) * seg).sum(axis=1) / np.where(L2 > 1e-6, L2, 1.0), 0.0)
        b = b + np.clip(tt, -0.5, 1.0)
        return (b + 0.5) / N_BINS % 1.0, dist

    def _my_time_at(self, pos: float) -> float | None:
        x = pos * N_BINS - 0.5
        i0 = int(math.floor(x)) % N_BINS
        i1 = (i0 + 1) % N_BINS
        t0, t1 = self._tme[i0], self._tme[i1]
        if np.isnan(t0) or np.isnan(t1) or abs(t1 - t0) > 5.0:
            t = t0 if not np.isnan(t0) else t1
            return None if np.isnan(t) else float(t)
        f = x - math.floor(x)
        return float(t0 + (t1 - t0) * f)

    def _eval_cars(self, g, ids, me, my_pos, now):
        others = [i for i in range(len(ids)) if i != me]
        if not others:
            self.behind = None
            return
        pts = np.array([g.carCoordinates[i][:] for i in others], dtype=float)
        posn, off = self._project(pts)
        thr = float(self.s.get("gap_s", 3.0))
        best = None
        alert = None
        seen = set()
        for j, i in enumerate(others):
            cid = ids[i]
            if not np.any(pts[j]) or np.isnan(posn[j]) or off[j] > MAX_OFF_M:
                continue
            behind = (my_pos - posn[j]) % 1.0
            if behind > 0.5 or behind < 1e-4:
                continue                              # vor dir (oder gleiche Stelle)
            t_me = self._my_time_at(posn[j])
            if t_me is None:
                continue
            gap = now - t_me
            if not (0.0 < gap < MAX_GAP_S):
                continue
            seen.add(cid)
            c = self._cars.setdefault(cid, _Car())
            if c.gap is not None and abs(gap - c.gap) > 2.0:   # Sprung (Box, Teleport) -> Verlauf neu
                c.hist.clear()
                c.armed = False
            c.gap, c.seen = gap, now
            c.hist.append((now, gap))
            while c.hist and now - c.hist[0][0] > SLOPE_WINDOW_S:
                c.hist.popleft()
            c.slope = _slope(c.hist)
            if self.quiet_left:
                c.armed = False      # Rennstart: nicht melden – und wer jetzt schon dran ist, löst später nicht aus
            elif gap > thr + REARM_S:
                c.armed = True
            elif gap <= thr and c.armed and c.slope < -MIN_CLOSING and len(c.hist) >= 8:
                c.armed = False
                if alert is None or gap < alert[1]:
                    alert = (cid, gap, c.slope)
            if best is None or gap < best[1]:
                best = (cid, gap, c.slope)
        for cid in [k for k, c in self._cars.items() if k not in seen and now - c.seen > 10]:
            del self._cars[cid]
        lap = self._lap_s or 120.0
        self.behind = None if best is None else (best[0], best[1], -best[2] * lap)
        if alert is not None:
            self._alert(alert[0], alert[1], -alert[2] * lap, now)

    # ------------------------------------------------------------------ Meldung
    def _alert(self, cid: int, gap: float, per_lap: float, now: float):
        with self._lock:
            self.alerts += 1
            self._alert_until = now + 4.0
            self.events = (self.events + [f"{time.strftime('%H:%M:%S')} Auto {cid}: {gap:.1f} s hinter dir, "
                                          f"holt {per_lap:.1f} s/Runde auf"])[-6:]
        self.notify()

    def notify(self, gap: float | None = None):
        thr = float(self.s.get("gap_s", 3.0)) if gap is None else gap
        sound, voice, tone = self.s.get("sound"), self.s.get("voice"), int(self.s.get("tone", 1000))

        def run():
            if sound:
                self._beep(tone)
            if voice:
                self._say(speech_text(thr))
        threading.Thread(target=run, daemon=True).start()

    def flashing(self, now: float) -> bool:
        return now < self._alert_until

    def status_text(self) -> str:
        b = self.behind
        if not self.s.get("enabled", True):
            return "aus"
        if b is None:
            return "kein Auto in Reichweite hinter dir" if np.isfinite(self._tme).sum() > N_BINS * 0.5 else \
                "lerne die Strecke (1 Runde fahren) …"
        cid, gap, per_lap = b
        trend = f"holt {per_lap:.1f} s/Runde auf" if per_lap > 0.05 else \
            f"verliert {-per_lap:.1f} s/Runde" if per_lap < -0.05 else "gleich schnell"
        quiet = (f" · Rennstart: Meldungen noch {self.quiet_left} Runde{'' if self.quiet_left == 1 else 'n'} aus"
                 if self.quiet_left else "")
        return f"Auto {cid}: {gap:.1f} s hinter dir · {trend}{quiet}"


def _slope(hist) -> float:
    if len(hist) < 3:
        return 0.0
    t = np.array([h[0] for h in hist])
    y = np.array([h[1] for h in hist])
    t = t - t.mean()
    den = (t * t).sum()
    return float((t * (y - y.mean())).sum() / den) if den > 0 else 0.0
