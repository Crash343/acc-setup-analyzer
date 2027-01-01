"""Fokus-Wächter: holt ACC sofort wieder in den Vordergrund, wenn ihm während der Fahrt ein anderes Fenster den Fokus
nimmt (ACC im Vollbild minimiert sich sonst, und man fährt blind weiter).

Jede Prüfung (4× je Sekunde, im Mitschnitt-Thread):
- Ist ACC (AC2-Win64-Shipping.exe) im Vordergrund -> merken, welches Fenster das ist.
- Hat ein anderes Fenster den Fokus, während du fährst (ACC „live“, über MIN_KMH, nicht in der Boxengasse) ->
  ACC wiederherstellen und nach vorne holen. In der Box oder im Pausenmenü greift der Wächter nie ein; dort kannst du
  frei in andere Programme wechseln.

Wer den Fokus genommen hat (Programm + Fenstertitel), steht in  Dokumente\\ACC-Analyse\\fokus_log.txt  und in der
Statuszeile – damit lässt sich der eigentliche Verursacher finden.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path

ACC_EXE = "ac2-win64-shipping.exe"
DEFAULTS = dict(enabled=True)
CHECK_S = 0.25       # so oft prüfen
LOST_CHECKS = 2      # so viele Prüfungen in Folge ohne ACC im Vordergrund -> zurückholen (≈ 0,25–0,5 s)
RETRY_S = 1.0        # höchstens so oft zurückholen (kein Hin und Her mit einem anderen Programm)
MIN_KMH = 20.0       # darunter (Startaufstellung, Box, stehendes Auto) nie eingreifen


def load_settings() -> dict:
    from .livebalance import settings_path
    s = dict(DEFAULTS)
    try:
        s.update({k: v for k, v in json.loads(settings_path().read_text(encoding="utf-8")).get("focus", {}).items()
                  if k in DEFAULTS})
    except (OSError, ValueError, AttributeError):
        pass
    return s


def save_settings(s: dict):
    from .livebalance import settings_path
    p = settings_path()
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        data = {}
    data["focus"] = {k: s[k] for k in DEFAULTS if k in s}
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def log_path() -> Path:
    from .livelog import docs_dir
    return docs_dir() / "ACC-Analyse" / "fokus_log.txt"


class _Win32:
    """Die paar Windows-Aufrufe, die der Wächter braucht (in Tests ersetzbar)."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ct = ctypes
        self.u = ctypes.WinDLL("user32", use_last_error=True)
        self.k = ctypes.WinDLL("kernel32", use_last_error=True)
        u, k = self.u, self.k
        u.GetForegroundWindow.restype = wintypes.HWND
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        u.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        u.GetAncestor.restype = wintypes.HWND
        for f in ("IsWindow", "IsIconic", "SetForegroundWindow", "BringWindowToTop"):
            getattr(u, f).argtypes = [wintypes.HWND]
            getattr(u, f).restype = wintypes.BOOL
        u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        u.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
        u.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                 ctypes.POINTER(wintypes.DWORD)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        self._exe_cache: dict[int, str] = {}

    def foreground(self):
        h = self.u.GetForegroundWindow()
        return self.u.GetAncestor(h, 3) or h if h else None          # GA_ROOTOWNER: Hauptfenster

    def pid(self, hwnd) -> int:
        from ctypes import wintypes
        pid = wintypes.DWORD()
        self.u.GetWindowThreadProcessId(hwnd, self.ct.byref(pid))
        return int(pid.value)

    def exe(self, hwnd) -> str:
        pid = self.pid(hwnd)
        if pid in self._exe_cache:
            return self._exe_cache[pid]
        from ctypes import wintypes
        name = ""
        h = self.k.OpenProcess(0x1000, False, pid)                     # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            try:
                buf = self.ct.create_unicode_buffer(1024)
                n = wintypes.DWORD(1024)
                if self.k.QueryFullProcessImageNameW(h, 0, buf, self.ct.byref(n)):
                    name = Path(buf.value).name
            finally:
                self.k.CloseHandle(h)
        if len(self._exe_cache) > 200:
            self._exe_cache.clear()
        self._exe_cache[pid] = name
        return name

    def title(self, hwnd) -> str:
        buf = self.ct.create_unicode_buffer(256)
        self.u.GetWindowTextW(hwnd, buf, 256)
        return buf.value

    def is_window(self, hwnd) -> bool:
        return bool(hwnd) and bool(self.u.IsWindow(hwnd))

    def own_process(self, hwnd) -> bool:
        import os
        return self.pid(hwnd) == os.getpid()

    def restore(self, hwnd) -> bool:
        """ACC nach vorne holen. Windows lässt das einem Hintergrundprozess nur unter Bedingungen zu – deshalb erst mit
        an den Vordergrund-Thread gekoppelter Eingabe, sonst mit dem bekannten Alt-Tasten-Trick."""
        u = self.u
        fg = u.GetForegroundWindow()
        me = self.k.GetCurrentThreadId()
        other = u.GetWindowThreadProcessId(fg, None) if fg else 0
        attached = bool(other and other != me and u.AttachThreadInput(me, other, True))
        try:
            if u.IsIconic(hwnd):
                u.ShowWindow(hwnd, 9)                                     # SW_RESTORE
            u.BringWindowToTop(hwnd)
            u.SetForegroundWindow(hwnd)
        finally:
            if attached:
                u.AttachThreadInput(me, other, False)
        if self.foreground() == hwnd:
            return True
        u.keybd_event(0x12, 0, 0, 0)                                      # Alt drücken …
        u.keybd_event(0x12, 0, 2, 0)                                      # … und loslassen
        u.SetForegroundWindow(hwnd)
        return self.foreground() == hwnd


class FocusGuard:
    """update() kommt mit jedem Live-Sample aus dem Mitschnitt-Thread (nur bei ACC-Status live)."""

    def __init__(self, settings: dict | None = None, api=None, log: Path | None = None):
        self.s = dict(DEFAULTS, **(settings or {}))
        self.api = api
        self.log = log
        self.acc = None          # zuletzt gesehenes ACC-Fenster
        self.events: list[str] = []
        self.count = 0           # so oft zurückgeholt
        self.error: str | None = None
        self._next = 0.0
        self._lost = 0
        self._fixed_at = -1e9
        self._thief = None

    def _api(self):
        if self.api is None:
            if sys.platform != "win32":
                return None
            self.api = _Win32()
        return self.api

    def update(self, p, g, now: float):
        if not self.s.get("enabled", True) or now < self._next:
            return
        self._next = now + CHECK_S
        api = self._api()
        if api is None:
            return
        fg = api.foreground()
        if fg and api.exe(fg).lower() == ACC_EXE:
            self.acc, self._lost, self._thief = fg, 0, None
            return
        driving = (int(getattr(g, "status", 0)) == 2 and float(getattr(p, "speedKmh", 0.0)) > MIN_KMH
                   and not int(getattr(g, "isInPitLane", 0)) and not int(getattr(g, "isInPit", 0)))
        if not driving or not api.is_window(self.acc):
            self._lost = 0
            return
        self._lost += 1
        if self._thief is None and fg:
            self._thief = (api.exe(fg) or "?") + (" (dieses Programm)" if api.own_process(fg) else "")
            t = api.title(fg)
            if t:
                self._thief += f" „{t[:60]}“"
        if self._lost < LOST_CHECKS or now - self._fixed_at < RETRY_S:
            return
        self._fixed_at = now
        ok = bool(api.restore(self.acc))
        self.count += ok
        msg = f"{time.strftime('%H:%M:%S', time.localtime(now))} {self._thief or 'unbekannt'}" + ("" if ok else " – ging nicht")
        self.events = (self.events + [msg])[-20:]
        self._write(now, ok)

    def _write(self, now: float, ok: bool):
        try:
            f = self.log or log_path()
            f.parent.mkdir(parents=True, exist_ok=True)
            with open(f, "a", encoding="utf-8") as fh:
                fh.write(f"{datetime.fromtimestamp(now):%Y-%m-%d %H:%M:%S}  Fokus genommen von: {self._thief or 'unbekannt'}"
                         f"  ->  {'ACC zurückgeholt' if ok else 'Zurückholen ging nicht'}\n")
        except OSError as e:
            self.error = str(e)

    def status_text(self) -> str:
        if not self.events:
            return ""
        return f"Fokus {self.count}× zurückgeholt, zuletzt {self.events[-1]}"
