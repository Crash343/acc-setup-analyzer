"""Reiter „🏁 Renn-Anzeige“: große, farbige Live-Werte zum Anschauen während der Fahrt (nichts zu bedienen).

Reifen je Rad: Kachelfarbe = Kerntemperatur, darunter Druck und Bremse als farbige Felder.
blau = deutlich zu kalt/niedrig, hellblau = knapp darunter, grün = im Zielfenster, orange = knapp darüber, rot = deutlich.
"""
from __future__ import annotations

import math
import time
import tkinter as tk
import tkinter.font as tkfont

from . import livedash
from .analysis import TARGET
from .schema import WHEELS

BG = "#151515"
PANEL = "#242424"
FG = "white"
DIM = "#9e9e9e"
COL = {"cold": "#1565c0", "cool": "#3f8fd8", "ok": "#2e7d32", "warm": "#e68a00", "hot": "#c62828", None: "#3a3a3a"}
NAMES = dict(zip(WHEELS, ("VORNE LINKS", "VORNE RECHTS", "HINTEN LINKS", "HINTEN RECHTS")))
# Schriftgrößen bei 1200×700 Pixel Reiterfläche; wächst/schrumpft mit dem Fenster
SIZES = dict(huge=46, big=28, mid=18, small=12, tiny=10)


def _n(v, fmt="{:.1f}") -> str:
    return "–" if v is None or (isinstance(v, float) and not math.isfinite(v)) else fmt.format(v).replace(".", ",")


def lap_time(s) -> str:
    if s is None:
        return "–:–"
    m, sec = divmod(s, 60)
    return f"{int(m)}:{sec:04.1f}".replace(".", ",")


def clock(s) -> str:
    if s is None or s <= 0:
        return "–"
    s = int(s)
    h, r = divmod(s, 3600)
    return f"{h}:{r // 60:02d}:{r % 60:02d}" if h else f"{r // 60}:{r % 60:02d}"


class DashTab(tk.Frame):
    def __init__(self, master, popout=None, fullscreen=None):
        """popout: Knopf „Eigenes Fenster“ (im Reiter); fullscreen: Knopf „Vollbild“ (im eigenen Fenster)."""
        super().__init__(master, bg=BG)
        self.f = {k: tkfont.Font(family="Segoe UI", size=v, weight="bold") for k, v in SIZES.items()}
        self.f["tiny"].configure(weight="normal")
        self._cache: dict = {}
        self._scale = None
        self.bind("<Configure>", self._resize)

        self.flag = tk.Label(self, font=self.f["big"], bg=BG, fg=FG)
        top = tk.Frame(self, bg=BG)
        top.pack(side="top", fill="x", padx=10, pady=(8, 4))
        self.top = {}
        for key, title in (("pos", "Position"), ("lap", "Runde"), ("cur", "Aktuell"), ("last", "Letzte"),
                           ("best", "Beste"), ("left", "Restzeit")):
            c = tk.Frame(top, bg=PANEL)
            c.pack(side="left", fill="x", expand=True, padx=4)
            tk.Label(c, text=title, font=self.f["tiny"], bg=PANEL, fg=DIM).pack(anchor="w", padx=8, pady=(4, 0))
            self.top[key] = tk.Label(c, text="–", font=self.f["big"], bg=PANEL, fg=FG)
            self.top[key].pack(anchor="w", padx=8, pady=(0, 4))
        for cmd, text in ((popout, "🗗  Eigenes\nFenster"), (fullscreen, "⛶  Vollbild\n(F11)")):
            if cmd is not None:
                tk.Button(top, text=text, command=cmd, font=self.f["tiny"], bg=PANEL, fg=FG, activebackground="#3a3a3a",
                          activeforeground=FG, relief="flat", bd=0, padx=12, cursor="hand2").pack(side="left", fill="y", padx=4)

        self.wait = tk.Label(self, text="", font=self.f["mid"], bg=BG, fg=DIM)
        body = self.body = tk.Frame(self, bg=BG)
        body.pack(side="top", fill="both", expand=True, padx=10, pady=4)
        tyres = tk.Frame(body, bg=BG)
        tyres.pack(side="left", fill="both", expand=True)
        self.tiles = {}
        for i, w in enumerate(WHEELS):
            self.tiles[w] = self._tile(tyres, w)
            self.tiles[w]["frame"].grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
        for i in range(2):
            tyres.columnconfigure(i, weight=1, uniform="t")
            tyres.rowconfigure(i, weight=1, uniform="t")

        side = tk.Frame(body, bg=BG)
        side.pack(side="left", fill="both", padx=(6, 0))
        fu = tk.Frame(side, bg=PANEL)
        fu.pack(fill="x", pady=4)
        tk.Label(fu, text="SPRIT", font=self.f["tiny"], bg=PANEL, fg=DIM).pack(anchor="w", padx=10, pady=(6, 0))
        self.fuel = tk.Label(fu, text="–", font=self.f["huge"], bg=PANEL, fg=FG)
        self.fuel.pack(anchor="w", padx=10)
        self.fuel_laps = tk.Label(fu, text="", font=self.f["mid"], bg=PANEL, fg=FG, justify="left")
        self.fuel_laps.pack(anchor="w", padx=10)
        self.fuel_end = tk.Label(fu, text="", font=self.f["mid"], bg=PANEL, fg=FG, justify="left")
        self.fuel_end.pack(anchor="w", padx=10, pady=(2, 8), fill="x")

        self.traffic = tk.Label(side, text="", font=self.f["mid"], bg=PANEL, fg=FG, justify="left", anchor="w")
        self.traffic.pack(fill="x", pady=4, ipady=8, ipadx=10)
        self.balance = tk.Label(side, text="", font=self.f["mid"], bg=PANEL, fg=FG, anchor="w")
        self.balance.pack(fill="x", pady=4, ipady=8, ipadx=10)
        aids = tk.Frame(side, bg=BG)
        aids.pack(fill="x", pady=4)
        self.tc = tk.Label(aids, text="TC", font=self.f["big"], bg=PANEL, fg=DIM, width=4)
        self.tc.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.abs = tk.Label(aids, text="ABS", font=self.f["big"], bg=PANEL, fg=DIM, width=4)
        self.abs.pack(side="left", expand=True, fill="x", padx=(4, 0))
        self.grip = tk.Label(side, text="", font=self.f["tiny"], bg=BG, fg=DIM, justify="left", anchor="w")
        self.grip.pack(fill="x", pady=4)

        lo_p, hi_p = TARGET["p_hot"]
        lo_c, hi_c = TARGET["core"]
        lo_b, hi_b = TARGET["brake"]
        self.legend = tk.Label(self, font=self.f["tiny"], bg=BG, fg=DIM, anchor="w", justify="left", text=(
            f"Ziel (Trockenreifen): Druck heiß {_n(lo_p)}–{_n(hi_p)} psi · Kern {lo_c}–{hi_c} °C · Bremse (Spitze der "
            f"letzten {livedash.BRAKE_WINDOW_S:.0f} s) {lo_b}–{hi_b} °C.   blau = zu kalt/niedrig · grün = passt · "
            f"orange/rot = zu warm/hoch.   Ø Rd = Durchschnitt der letzten vollen Runde."))
        self.legend.pack(side="bottom", fill="x", padx=14, pady=(0, 6), before=body)

    # ------------------------------------------------------------------ Aufbau
    def _tile(self, master, w) -> dict:
        fr = tk.Frame(master, bg=COL[None])
        t = dict(frame=fr)
        t["name"] = tk.Label(fr, text=NAMES[w], font=self.f["tiny"], fg=FG)
        t["name"].pack(anchor="w", padx=10, pady=(6, 0))
        row = tk.Frame(fr)
        row.pack(fill="x", padx=10)
        t["row"] = row
        t["core"] = tk.Label(row, text="–", font=self.f["huge"], fg=FG)
        t["core"].pack(side="left")
        t["core_avg"] = tk.Label(row, text="", font=self.f["small"], fg=FG, justify="left")
        t["core_avg"].pack(side="left", padx=10)
        t["imo"] = [tk.Label(fr, text="", font=self.f["small"], fg=FG, width=5) for _ in range(3)]
        imo = tk.Frame(fr)
        t["imo_row"] = imo
        for lab in t["imo"]:
            lab.pack(in_=imo, side="left", padx=1)
        imo.pack(anchor="w", padx=10)
        t["p"] = tk.Label(fr, text="–", font=self.f["big"], fg=FG, anchor="w", padx=8)
        t["p"].pack(fill="x", padx=10, pady=(6, 2))
        t["brake"] = tk.Label(fr, text="–", font=self.f["mid"], fg=FG, anchor="w", padx=8)
        t["brake"].pack(fill="x", padx=10, pady=(2, 10))
        for x in [fr, t["name"], row, t["core"], t["core_avg"], imo, t["p"], t["brake"]] + t["imo"]:
            x.configure(bg=COL[None])
        return t

    def _resize(self, e):
        if e.widget is not self:
            return
        scale = max(0.6, min(e.width / 1200.0, e.height / 700.0, 2.2))
        if self._scale is not None and abs(scale - self._scale) < 0.05:
            return
        self._scale = scale
        for k, v in SIZES.items():
            self.f[k].configure(size=max(8, int(round(v * scale))))

    def _set(self, w, **kw):
        """configure nur bei Änderung (kein Flackern, wenig Arbeit bei 10 Aktualisierungen je Sekunde)."""
        key = id(w)
        old = self._cache.get(key, {})
        new = {k: v for k, v in kw.items() if old.get(k) != v}
        if new:
            w.configure(**new)
            old.update(new)
            self._cache[key] = old

    # ------------------------------------------------------------------ Aktualisieren
    def refresh(self, logger):
        """Aus dem App-Takt (alle 100 ms) aufgerufen, solange der Reiter sichtbar ist."""
        now = time.time()
        live = logger is not None and logger.state.startswith("●")
        v = logger.dash.view(logger.fuel) if live else None
        if v is None:
            msg = ("Live-Mitschnitt ist aus – im Reiter „⚙ Einstellungen“ einschalten." if logger is None else
                   "Warte auf ACC – sobald du in einer Session bist, erscheinen hier die Werte.")
            self._set(self.wait, text=msg)
            if not self.wait.winfo_ismapped():
                self.wait.pack(side="top", pady=10, before=self.body)
            return
        if self.wait.winfo_ismapped():
            self.wait.pack_forget()

        if v["flag"]:
            text, bg, fg = v["flag"]
            self._set(self.flag, text=text, bg=bg, fg=fg)
            if not self.flag.winfo_ismapped():
                self.flag.pack(side="top", fill="x", padx=14, pady=(8, 0), before=self.top["pos"].master.master)
        elif self.flag.winfo_ismapped():
            self.flag.pack_forget()

        self._set(self.top["pos"], text=f"P{v['pos']}" if v["pos"] > 0 else "–")
        self._set(self.top["lap"], text=str(v["lap"]))
        self._set(self.top["cur"], text=lap_time(v["cur"]))
        self._set(self.top["last"], text=lap_time(v["last"]))
        self._set(self.top["best"], text=lap_time(v["best"]))
        self._set(self.top["left"], text=clock(v["left"]))

        for w in WHEELS:
            self._wheel(self.tiles[w], v["wheels"][w])

        self._set(self.fuel, text=f"{_n(v['fuel'])} l")
        if v["per_lap"] is None:
            self._set(self.fuel_laps, text="Verbrauch: noch nicht gemessen\n(ab der 2. sauberen Runde)", fg=DIM)
            self._set(self.fuel_end, text="", bg=PANEL)
        else:
            self._set(self.fuel_laps, fg=FG, text=f"{_n(v['per_lap'], '{:.2f}')} l/Runde · reicht {_n(v['fuel_laps'])} Rd"
                                                   f"\n(gemessen über {v['n_meas']} Runde{'' if v['n_meas'] == 1 else 'n'})")
            if v["spare"] is None:
                self._set(self.fuel_end, text="", bg=PANEL)
            elif v["spare"] >= 0:
                self._set(self.fuel_end, bg=COL["ok"], text=f"Bis Ziel {_n(v['to_go'])} Rd: reicht, +{_n(v['spare'])} l")
            else:
                self._set(self.fuel_end, bg=COL["hot"], text=f"Bis Ziel {_n(v['to_go'])} Rd: FEHLEN {_n(-v['spare'])} l")

        tr = logger.traffic
        b = getattr(tr, "behind", None)
        if not tr.s.get("enabled", True):
            self._set(self.traffic, text="Verkehr hinten: aus", bg=PANEL, fg=DIM)
        elif b is None:
            self._set(self.traffic, text="Hinter dir: frei", bg=PANEL, fg=DIM)
        else:
            _, gap, per_lap = b
            trend = f"holt {_n(per_lap)} s/Rd" if per_lap > 0.05 else "gleich schnell" if per_lap > -0.05 else \
                f"verliert {_n(-per_lap)} s/Rd"
            hot = tr.flashing(now)
            blink = hot and int(now * 4) % 2 == 0
            self._set(self.traffic, text=f"{'▲ ' if hot else ''}Hinter dir: {_n(gap)} s\n{trend}",
                      bg=COL["hot"] if blink else ("#5d1a1a" if hot else PANEL), fg=FG)

        kind, _ = logger.monitor.active(now)
        if kind == "us":
            self._set(self.balance, text="▼ UNTERSTEUERN", bg=COL["cold"], fg=FG)
        elif kind == "os":
            self._set(self.balance, text="▲ ÜBERSTEUERN", bg=COL["hot"], fg=FG)
        else:
            self._set(self.balance, text="Balance: neutral", bg=PANEL, fg=DIM)
        self._set(self.tc, bg=COL["warm"] if v["tc"] else PANEL, fg=FG if v["tc"] else DIM)
        self._set(self.abs, bg=COL["warm"] if v["abs"] else PANEL, fg=FG if v["abs"] else DIM)
        ev = logger.grip.events[-3:]
        self._set(self.grip, text=(("Zuletzt: " + " · ".join(ev)) if ev else "") +
                  f"\nLuft {_n(v['air'], '{:.0f}')} °C · Asphalt {_n(v['road'], '{:.0f}')} °C"
                  + ("  ·  Regenreifen: keine Zielwerte, Werte nur zur Info" if v["wet"] else ""))

    def _wheel(self, t, d):
        bg = COL[d["core_g"]]
        for k in ("frame", "name", "row", "core", "core_avg", "imo_row"):
            self._set(t[k], bg=bg)
        self._set(t["core"], text=f"{_n(d['core'], '{:.0f}')}°")
        self._set(t["core_avg"], text=f"Kern\nØ Rd {_n(d['core_avg'], '{:.0f}')}°" if d["core_avg"] is not None else "Kern")
        if d["imo"]:
            for lab, x, g, side in zip(t["imo"], d["imo"], d["imo_g"], ("i", "m", "a")):
                self._set(lab, text=f"{side} {x:.0f}", bg=COL[g])
        else:
            for lab in t["imo"]:
                self._set(lab, text="", bg=bg)
        avg = f"   Ø Rd {_n(d['p_avg'], '{:.2f}')}" if d["p_avg"] is not None else ""
        self._set(t["p"], text=f"{_n(d['p'], '{:.2f}')} psi{avg}", bg=COL[d["p_g"]])
        self._set(t["brake"], text=f"Bremse {_n(d['brake'], '{:.0f}')} °C", bg=COL[d["brake_g"]])
