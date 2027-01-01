"""Renn-Anzeige: aufbereitete Live-Werte für den Reiter „🏁 Renn-Anzeige“ (groß, farbig, nur anzeigen).

update() läuft im Mitschnitt-Thread mit jedem Sample (≈ 25 Hz) und sammelt:
- je Rad den Ø Reifendruck und die Ø Kerntemperatur der letzten vollen Runde (nur in Fahrt, ohne Boxengasse),
- je Rad die höchste Bremstemperatur der letzten BRAKE_WINDOW_S Sekunden (Bremsen kühlen auf Geraden stark ab;
  das Zielfenster gilt für die Spitze beim Bremsen).
view() baut daraus im Fenster-Thread ein dict mit Werten und Farbstufen.

Farbstufen: "cold" (deutlich zu kalt/niedrig), "cool" (knapp darunter), "ok", "warm" (knapp darüber), "hot" (deutlich
darüber), None (kein Wert oder kein Zielfenster, z. B. Regenreifen). Zielfenster aus analysis.TARGET (Trockenreifen).
"""
from __future__ import annotations

import math
import statistics
from collections import deque

from .analysis import TARGET
from .schema import WHEELS

BRAKE_WINDOW_S = 20.0
MIN_KMH = 30.0          # langsamer (Box, Startaufstellung) zählt nicht in den Runden-Ø
MIN_LAP_SAMPLES = 100   # ≈ 4 s bei 25 Hz – weniger ist keine Runde
# Abstand zum Zielfenster, ab dem es „deutlich“ ist (blau/rot statt hellblau/orange)
MARGIN = dict(p=0.5, core=5.0, brake=50.0)
FLAGS = {1: ("BLAUE FLAGGE", "#1565c0", "white"), 2: ("GELBE FLAGGE", "#fdd835", "black"),
         3: ("SCHWARZE FLAGGE", "black", "white"), 4: ("WEISSE FLAGGE", "white", "black"),
         5: ("ZIELFLAGGE", "white", "black"), 6: ("STRAFE", "#c62828", "white"), 7: ("GRÜNE FLAGGE", "#2e7d32", "white"),
         8: ("ORANGE FLAGGE (Schaden)", "#ef6c00", "black")}
RACE_SESSION = 2


def grade(v, window, margin):
    """Farbstufe eines Werts zum Zielfenster (lo, hi)."""
    if v is None or window is None or not math.isfinite(v):
        return None
    lo, hi = window
    if v < lo - margin:
        return "cold"
    if v < lo:
        return "cool"
    if v > hi + margin:
        return "hot"
    if v > hi:
        return "warm"
    return "ok"


class DashState:
    def __init__(self):
        self.error: str | None = None
        self.reset()

    def reset(self):
        self.p = self.g = None
        self.now = 0.0
        self.compound = ""
        self._laps = None
        self._sum = {w: [0.0, 0.0] for w in WHEELS}   # [Druck, Kerntemp]
        self._n = 0
        self.lap_avg: dict | None = None            # {w: (Druck, Kerntemp)} der letzten vollen Runde
        self._brakes: deque = deque()               # (t, (VL, VR, HL, HR))

    def update(self, p, g, now: float, compound: str = ""):
        self.p, self.g, self.now, self.compound = p, g, now, compound
        laps = int(g.completedLaps)
        if self._laps is None or laps < self._laps:
            self._laps = laps
            self._clear_lap()
        elif laps != self._laps:
            if self._n >= MIN_LAP_SAMPLES:
                self.lap_avg = {w: (self._sum[w][0] / self._n, self._sum[w][1] / self._n) for w in WHEELS}
            self._laps = laps
            self._clear_lap()
        if p.speedKmh > MIN_KMH and not int(g.isInPitLane) and not int(g.isInPit) and p.wheelsPressure[0] > 0:
            for i, w in enumerate(WHEELS):
                self._sum[w][0] += p.wheelsPressure[i]
                self._sum[w][1] += p.tyreCoreTemperature[i]
            self._n += 1
        self._brakes.append((now, tuple(p.brakeTemp)))
        while self._brakes and now - self._brakes[0][0] > BRAKE_WINDOW_S:
            self._brakes.popleft()

    def _clear_lap(self):
        self._sum = {w: [0.0, 0.0] for w in WHEELS}
        self._n = 0

    @property
    def wet(self) -> bool:
        return "wet" in (self.compound or "").lower()

    def view(self, fuel=None) -> dict | None:
        p, g = self.p, self.g
        if p is None:
            return None
        wet = self.wet
        pw = None if wet else TARGET["p_hot"]
        cw = None if wet else TARGET["core"]
        bw = TARGET["brake"]
        peak = [max(b[i] for _, b in self._brakes) if self._brakes else p.brakeTemp[i] for i in range(4)]
        wheels = {}
        for i, w in enumerate(WHEELS):
            pr, core = float(p.wheelsPressure[i]), float(p.tyreCoreTemperature[i])
            imo = (float(p.tyreTempI[i]), float(p.tyreTempM[i]), float(p.tyreTempO[i]))
            if max(imo) - min(imo) < 0.05 or max(imo) <= 0:      # ACC liefert innen/mitte/außen nicht immer getrennt
                imo = None
            avg = (self.lap_avg or {}).get(w)
            wheels[w] = dict(
                p=pr, p_g=grade(pr, pw, MARGIN["p"]), core=core, core_g=grade(core, cw, MARGIN["core"]),
                p_avg=avg[0] if avg else None, p_avg_g=grade(avg[0], pw, MARGIN["p"]) if avg else None,
                core_avg=avg[1] if avg else None, core_avg_g=grade(avg[1], cw, MARGIN["core"]) if avg else None,
                imo=imo, imo_g=[grade(x, cw, MARGIN["core"]) for x in imo] if imo else None,
                brake=peak[i], brake_g=grade(peak[i], bw, MARGIN["brake"]))
        out = dict(wet=wet, wheels=wheels, speed=float(p.speedKmh), gear=int(p.gear) - 1, pos=int(g.position),
                   lap=int(g.completedLaps) + 1, cur=_ms(g.iCurrentTime), last=_ms(g.iLastTime), best=_ms(g.iBestTime),
                   left=float(g.sessionTimeLeft) / 1000.0, session=int(g.session), fuel=float(p.fuel),
                   air=float(p.airTemp),
                   road=float(p.roadTemp), flag=FLAGS.get(int(g.flag)), tc=bool(p.tcinAction), abs=bool(p.absInAction),
                   pit=bool(int(g.isInPitLane) or int(g.isInPit)))
        out.update(fuel_view(out, fuel, float(g.normalizedCarPosition)))
        return out


def _ms(v) -> float | None:
    v = int(v)
    return v / 1000.0 if 0 < v < 2_000_000_000 else None


def fuel_view(v: dict, fuel, npos: float) -> dict:
    """Sprit aus dem GEMESSENEN Verbrauch (fueldb.LiveFuel: saubere Runden dieser Session). Ohne Messung: nichts."""
    used = list(getattr(fuel, "used", None) or [])
    if not used:
        return dict(per_lap=None, fuel_laps=None, to_go=None, need=None, spare=None, n_meas=0)
    per_lap = statistics.fmean(used)
    out = dict(per_lap=per_lap, fuel_laps=v["fuel"] / per_lap if per_lap > 0 else None, to_go=None, need=None,
               spare=None, n_meas=len(used))
    durs = list(getattr(fuel, "durs", None) or [])
    lap_s = statistics.median(durs) if durs else v.get("last")
    if v["session"] == RACE_SESSION and v["left"] > 0 and lap_s and per_lap > 0:
        npos = min(max(npos, 0.0), 1.0)
        k = math.ceil(v["left"] / lap_s + npos)        # Ziel = erste Überfahrt der Linie nach Ablauf der Zeit
        to_go = max(k - npos, 0.0)
        out.update(to_go=to_go, need=to_go * per_lap, spare=v["fuel"] - to_go * per_lap)
    return out
