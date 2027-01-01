"""Farbschema für alle Reiter: hell oder dunkel (ttk-Theme „clam“ mit eigenen Farben).

Die Farben stehen als Modulvariablen bereit (theme.BG, theme.TEXT, theme.DIM …) und gelten für das aktuell gewählte
Schema. Neue Elemente nehmen beim Erzeugen die aktuellen Werte; beim Umschalten färbt retint() alle schon vorhandenen
Elemente um (Farbe für Farbe: alte Palette -> neue Palette).

Stilnamen:  Accent.TButton (Hauptaktion), Head/Dim/Good/Bad/Bold.TLabel, Sub.TNotebook (Unterreiter).
"""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

FONT = "Segoe UI"
MODES = {"light": "Hell", "dark": "Dunkel"}

LIGHT = dict(
    BG="#eef1f5", CARD="#ffffff", LINE="#d5dbe3", TEXT="#1d2733", DIM="#66707c", MUTED="#9aa3ad",
    ACCENT="#1f6feb", ACCENT_D="#1858c4", ACCENT_H="#3b82f0", ACCENT_OFF="#9fbff5",
    GOOD="#1e8e3e", BAD="#c62828", BLUE="#1c5fd1", ORANGE="#e65100", FLASH="#ffcdd2", BEST="#d8f5d0",
    HEAD_BG="#1b2430", HEAD_FG="#ffffff", HEAD_SUB="#aab4c0",
    BTN="#e4e9f0", BTN_ACT="#d9e0ea", BTN_PRS="#cfd7e2", TAB="#dde3ea", TAB_ACT="#e9eef4", STATUS="#e4e9f0",
    CAR_BODY="#e9ecef", CAR_LINE="#6c757d", CAR_GLASS="#adb5bd", GRID="#bbbbbb",
)
DARK = dict(
    BG="#1d2127", CARD="#262b32", LINE="#3a414b", TEXT="#e3e7ec", DIM="#9ba5b0", MUTED="#69727c",
    ACCENT="#2f74e0", ACCENT_D="#7fb0ff", ACCENT_H="#4a88ee", ACCENT_OFF="#34496b",
    GOOD="#56c271", BAD="#ff6b6b", BLUE="#7fb0ff", ORANGE="#ffa24d", FLASH="#5d1f1f", BEST="#24442c",
    HEAD_BG="#111418", HEAD_FG="#ffffff", HEAD_SUB="#8792a0",
    BTN="#323942", BTN_ACT="#3c4450", BTN_PRS="#47515e", TAB="#2a3038", TAB_ACT="#333a43", STATUS="#16191d",
    CAR_BODY="#434b56", CAR_LINE="#8c96a2", CAR_GLASS="#5b6571", GRID="#5a626c",
)
PALETTES = {"light": LIGHT, "dark": DARK}
# Farben, die an Elementen selbst hängen (nicht nur im ttk-Stil) – die tauscht retint() aus
WIDGET_KEYS = ("BG", "CARD", "LINE", "TEXT", "DIM", "MUTED", "GOOD", "BAD", "BLUE", "ORANGE", "FLASH", "BEST", "ACCENT",
               "CAR_BODY", "CAR_LINE", "CAR_GLASS", "GRID")

mode = "light"
globals().update(LIGHT)


def set_mode(m: str):
    global mode
    mode = m if m in PALETTES else "light"
    globals().update(PALETTES[mode])


def apply(root: tk.Tk, m: str | None = None):
    """ttk-Stile für das gewählte Schema setzen (wirkt sofort auf alle ttk-Elemente)."""
    if m is not None:
        set_mode(m)
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        return st
    root.configure(background=BG)
    root.option_add("*Font", (FONT, 10))
    root.option_add("*TCombobox*Listbox.font", (FONT, 10))
    root.option_add("*TCombobox*Listbox.background", CARD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "white")
    st.configure(".", background=BG, foreground=TEXT, font=(FONT, 10), bordercolor=LINE, lightcolor=CARD,
                 darkcolor=LINE, troughcolor=BG, focuscolor=ACCENT, selectbackground=ACCENT, selectforeground="white",
                 fieldbackground=CARD, insertcolor=TEXT, arrowcolor=TEXT)
    st.configure("TFrame", background=BG)
    st.configure("TLabel", background=BG, foreground=TEXT)
    for name, fg, font in (("Head", TEXT, (FONT, 12, "bold")), ("Dim", DIM, (FONT, 9)), ("Good", GOOD, (FONT, 10)),
                           ("Bad", BAD, (FONT, 10, "bold")), ("Bold", TEXT, (FONT, 10, "bold"))):
        st.configure(f"{name}.TLabel", background=BG, foreground=fg, font=font)
    st.configure("TLabelframe", background=BG, bordercolor=LINE, relief="solid", borderwidth=1, padding=(8, 4, 8, 6))
    st.configure("TLabelframe.Label", background=BG, foreground=ACCENT_D, font=(FONT, 10, "bold"))
    st.configure("TCheckbutton", background=BG, foreground=TEXT, indicatorbackground=CARD, indicatorforeground=TEXT)
    st.map("TCheckbutton", background=[("active", BG)], indicatorbackground=[("pressed", BTN_PRS), ("active", CARD)])
    st.configure("TRadiobutton", background=BG, foreground=TEXT, indicatorbackground=CARD, indicatorforeground=TEXT)
    st.map("TRadiobutton", background=[("active", BG)], indicatorbackground=[("pressed", BTN_PRS), ("active", CARD)])
    st.configure("TButton", padding=(10, 4), background=BTN, foreground=TEXT, bordercolor=LINE, relief="flat")
    st.map("TButton", background=[("disabled", BG), ("pressed", BTN_PRS), ("active", BTN_ACT)],
           foreground=[("disabled", MUTED)])
    st.configure("Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT, font=(FONT, 10, "bold"))
    st.map("Accent.TButton", background=[("disabled", ACCENT_OFF), ("pressed", ACCENT), ("active", ACCENT_H)],
           foreground=[("disabled", "white")])
    st.configure("TEntry", padding=3, fieldbackground=CARD, foreground=TEXT)
    st.map("TEntry", fieldbackground=[("disabled", BG)])
    st.configure("TCombobox", padding=2, fieldbackground=CARD, foreground=TEXT, background=BTN)
    st.map("TCombobox", fieldbackground=[("readonly", CARD), ("disabled", BG)],
           selectbackground=[("readonly", CARD)], selectforeground=[("readonly", TEXT)])
    st.configure("TSpinbox", fieldbackground=CARD, foreground=TEXT, background=BTN, arrowcolor=TEXT)
    st.configure("TScrollbar", background=BTN, troughcolor=BG, bordercolor=LINE, arrowcolor=DIM)
    st.map("TScrollbar", background=[("active", BTN_ACT)])
    st.configure("TSeparator", background=LINE)
    st.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(6, 6, 6, 0))
    st.configure("TNotebook.Tab", padding=(16, 7), font=(FONT, 10, "bold"), background=TAB, foreground=DIM,
                 bordercolor=LINE)
    st.map("TNotebook.Tab", background=[("selected", CARD), ("active", TAB_ACT)],
           foreground=[("selected", ACCENT_D), ("active", TEXT)], expand=[("selected", (1, 2, 1, 0))])
    st.configure("Sub.TNotebook", background=BG)
    st.configure("Sub.TNotebook.Tab", padding=(12, 4), font=(FONT, 9, "bold"))
    st.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT, rowheight=24, bordercolor=LINE)
    st.configure("Treeview.Heading", background=BTN, foreground=TEXT, font=(FONT, 9, "bold"), relief="flat")
    st.map("Treeview.Heading", background=[("active", BTN_ACT)])
    st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "white")])
    st.configure("TPanedwindow", background=BG)
    st.configure("Sash", sashthickness=6, gripcount=0, background=BG)
    st.configure("Head.TFrame", background=HEAD_BG)
    st.configure("HeadTitle.TLabel", background=HEAD_BG, foreground=HEAD_FG, font=(FONT, 13, "bold"))
    st.configure("HeadSub.TLabel", background=HEAD_BG, foreground=HEAD_SUB, font=(FONT, 9))
    st.configure("Status.TFrame", background=STATUS)
    st.configure("Status.TLabel", background=STATUS, foreground=DIM, font=(FONT, 9))
    return st


def pill(master, **kw) -> tk.Label:
    """Farbiges Statusfeld in der Kopfleiste (z. B. ● LIVE)."""
    return tk.Label(master, font=(FONT, 10, "bold"), padx=10, pady=3, bg="#3a4656", fg="white", **kw)


# ---------------------------------------------------------------------------------------------- Umschalten

def _norm(c) -> str:
    return str(c).strip().lower()


def color_map(old: str, new: str) -> dict:
    a, b = PALETTES[old], PALETTES[new]
    return {_norm(a[k]): b[k] for k in WIDGET_KEYS}


def _swap(get, put, opt, cmap):
    try:
        v = get(opt)
    except (tk.TclError, AttributeError):
        return
    new = cmap.get(_norm(v)) if v else None
    if new:
        try:
            put(**{opt: new})
        except tk.TclError:
            pass


def retint(root: tk.Misc, old: str, new: str, skip=()):
    """Alle vorhandenen Elemente unter root von der alten auf die neue Palette umfärben. skip: Klassen, deren
    Unterbaum nicht angefasst wird (z. B. die ohnehin dunkle Renn-Anzeige)."""
    if old == new:
        return
    cmap = color_map(old, new)

    def walk(w):
        if skip and isinstance(w, skip):
            return
        if isinstance(w, tk.Text):
            for opt in ("background", "foreground", "insertbackground", "selectbackground", "highlightbackground",
                        "highlightcolor"):
                _swap(w.cget, w.configure, opt, cmap)
            for tag in w.tag_names():
                for opt in ("foreground", "background"):
                    _swap(lambda o, t=tag: w.tag_cget(t, o), lambda t=tag, **kw: w.tag_configure(t, **kw), opt, cmap)
        elif isinstance(w, tk.Canvas):
            _swap(w.cget, w.configure, "background", cmap)
            for item in w.find_all():
                for opt in ("fill", "outline"):
                    _swap(lambda o, i=item: w.itemcget(i, o), lambda i=item, **kw: w.itemconfigure(i, **kw), opt, cmap)
        elif isinstance(w, ttk.Treeview):
            try:
                tags = w.tk.splitlist(w.tk.call(w, "tag", "names"))
            except tk.TclError:
                tags = ()
            for tag in tags:
                for opt in ("foreground", "background"):
                    _swap(lambda o, t=tag: w.tag_configure(t, o), lambda t=tag, **kw: w.tag_configure(t, **kw), opt, cmap)
        elif isinstance(w, ttk.Label):
            _swap(w.cget, w.configure, "foreground", cmap)
        elif isinstance(w, (tk.Label, tk.Frame, tk.Button)) and not isinstance(w, ttk.Widget):
            for opt in ("background", "foreground"):
                _swap(w.cget, w.configure, opt, cmap)
        for c in w.winfo_children():
            walk(c)

    walk(root)


def text_colors() -> dict:
    """Farben für tk.Text (ScrolledText) im aktuellen Schema."""
    return dict(background=CARD, foreground=TEXT, insertbackground=TEXT, selectbackground=ACCENT,
                selectforeground="white")


def style_axes(fig, axes):
    """Matplotlib-Diagramm an das Schema anpassen (Hintergrund, Achsen, Beschriftung)."""
    fig.set_facecolor(CARD)
    for ax in axes:
        ax.set_facecolor(CARD)
        ax.tick_params(colors=DIM, which="both")
        for s in ax.spines.values():
            s.set_color(LINE)
        ax.xaxis.label.set_color(TEXT)
        ax.yaxis.label.set_color(TEXT)
        ax.title.set_color(TEXT)
        leg = ax.get_legend()
        if leg is not None:
            leg.get_frame().set_facecolor(CARD)
            leg.get_frame().set_edgecolor(LINE)
            for t in leg.get_texts():
                t.set_color(TEXT)
