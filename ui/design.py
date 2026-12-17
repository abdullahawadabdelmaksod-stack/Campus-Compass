"""Visual design tokens shared by the Tkinter and Matplotlib layers.

Keeping colours, labels and layout constants in one place means the interface
can be re-themed without touching widget or rendering code.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from tkinter import font as tkfont
from typing import Callable

from core.search_algorithms import ALGORITHM_NAMES

# The default campus is roughly 600 m across.  The map is drawn on a compact
# 0-104 plan grid so labels remain readable; six metres correspond to one grid
# unit.  Graph coordinates themselves are stored in real metres.
MAP_METRES_PER_UNIT: float = 6.0
MAP_GRID_MIN: float = 0.0
MAP_GRID_MAX: float = 104.0

DEFAULT_START_NAME = "Main Gate"
DEFAULT_DESTINATION_NAME = "Residence North"
DEFAULT_ALGORITHM = "A*"


class Palette:
    """Warm campus colours shared by widgets and the Matplotlib map."""

    BG = "#F4F5F0"
    BG_SOFT = "#EDF2EC"
    CARD = "#FFFFFF"
    CARD_ALT = "#EDF2EC"
    CARD_HOVER = "#E4ECE5"
    BORDER = "#DCE5DC"
    TEXT = "#18312D"
    MUTED = "#65756F"
    SUBTLE = "#81918A"
    ACCENT = "#176B55"
    ACCENT_HOVER = "#22856A"
    ACCENT_DARK = "#DFF2E9"
    GREEN = "#287653"
    AMBER = "#A96A12"
    CORAL = "#C25B4F"
    BLUE = "#467A93"
    PURPLE = "#76628F"
    MAP_BG = "#E9F0E6"
    MAP_LAND = "#F1F4EE"
    MAP_EDGE = "#D6DED5"
    MAP_EDGE_CASING = "#F4F5F0"
    MAP_GREEN = "#DCEBD9"
    MAP_GREEN_EDGE = "#C8DDC6"
    MAP_GREEN_TEXT = "#63846A"
    MAP_BLUE = "#E8F0F0"
    MAP_BLUE_EDGE = "#CADDDD"
    MAP_BLUE_TEXT = "#628C91"
    MAP_PURPLE = "#EEE9F1"
    MAP_PURPLE_EDGE = "#D8CCE2"
    MAP_PURPLE_TEXT = "#89779D"
    MAP_QUAD = "#E4EFE6"
    MAP_QUAD_EDGE = "#CEE2D1"
    MAP_CLOSED = "#F4D0CA"


WALKWAY_INACTIVE: str = "#C7D4C9"
"""Muted colour for walkways that are not part of the active route."""

NODE_DIM: str = "#AAB8AD"
"""Dimmed colour for nodes that are off the current emphasis set."""


CATEGORY_META: dict[str, tuple[str, str]] = {
    "entrance": ("Entrances", "#2B8390"),
    "academic": ("Academic", "#477EA0"),
    "service": ("Services", "#7A68A2"),
    "dining": ("Dining", "#B07C16"),
    "residence": ("Residence", "#C36D7B"),
    "recreation": ("Recreation", "#3B815F"),
    "transport": ("Transport", "#718179"),
}

ALGORITHM_INFO: dict[str, tuple[str, str, tuple[str, str]]] = {
    "BFS": (
        "Breadth-First Search",
        "Fewest walkways; the total distance can be longer.",
        ("#EEE9F4", "#6E5D91"),
    ),
    "UCS": (
        "Uniform Cost Search",
        "Shortest distance; checks the cheapest partial route first.",
        ("#E7F0F5", "#426D86"),
    ),
    "A*": (
        "A* Search",
        "Shortest distance, guided by straight-line distance to the goal.",
        ("#DFF2E9", "#176B55"),
    ),
}

# Manual label positions keep dense areas of the map legible.
LABEL_OFFSETS: dict[str, tuple[int, int, str, str]] = {
    "main_gate": (0, 8, "center", "bottom"),
    "visitor_parking": (8, 0, "left", "center"),
    "security_office": (0, 8, "center", "bottom"),
    "administration": (0, 8, "center", "bottom"),
    "auditorium": (0, 8, "center", "bottom"),
    "arts_centre": (8, 0, "left", "center"),
    "east_gate": (-8, 0, "right", "center"),
    "bus_stop": (8, 0, "left", "center"),
    "library": (-8, 0, "right", "center"),
    "innovation_hub": (-8, 0, "right", "center"),
    "central_plaza": (0, 10, "center", "bottom"),
    "student_union": (0, 10, "center", "bottom"),
    "cafeteria": (9, 0, "left", "center"),
    "medical_centre": (-8, 0, "right", "center"),
    "west_parking": (8, 0, "left", "center"),
    "engineering": (-8, 0, "right", "center"),
    "science_labs": (0, -9, "center", "top"),
    "computer_science": (0, 9, "center", "bottom"),
    "lecture_hall": (0, 9, "center", "bottom"),
    "business_school": (9, 0, "left", "center"),
    "sports_complex": (0, 9, "center", "bottom"),
    "gymnasium": (0, 9, "center", "bottom"),
    "north_gate": (0, -9, "center", "top"),
    "dining_hall": (-8, 0, "right", "center"),
    "residence_west": (0, 9, "center", "bottom"),
    "residence_north": (0, 13, "center", "bottom"),
}

# Status-bar tones map a semantic state to its indicator colour.
STATUS_COLOURS: dict[str, str] = {
    "ok": Palette.GREEN,
    "warning": Palette.AMBER,
    "error": Palette.CORAL,
}


def configure_styles(root: tk.Misc, font_family: str) -> ttk.Style:
    """Configure the shared ttk styles and return the style object."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        "Campus.TCombobox",
        fieldbackground=Palette.CARD_ALT,
        background=Palette.CARD_ALT,
        foreground=Palette.TEXT,
        arrowcolor=Palette.MUTED,
        bordercolor=Palette.BORDER,
        lightcolor=Palette.CARD_ALT,
        darkcolor=Palette.CARD_ALT,
        insertcolor=Palette.TEXT,
        padding=6,
        font=(font_family, 10),
    )
    style.map(
        "Campus.TCombobox",
        fieldbackground=[("readonly", Palette.CARD_ALT), ("disabled", Palette.CARD)],
        foreground=[("readonly", Palette.TEXT), ("disabled", Palette.SUBTLE)],
        selectbackground=[("readonly", Palette.CARD_ALT)],
        selectforeground=[("readonly", Palette.TEXT)],
        bordercolor=[("focus", Palette.ACCENT), ("active", Palette.BORDER)],
        arrowcolor=[("active", Palette.TEXT)],
    )

    style.configure(
        "Campus.Vertical.TScrollbar",
        background=Palette.CARD_ALT,
        troughcolor=Palette.CARD,
        bordercolor=Palette.CARD,
        arrowcolor=Palette.MUTED,
        darkcolor=Palette.CARD_ALT,
        lightcolor=Palette.CARD_ALT,
        width=10,
    )
    style.map(
        "Campus.Vertical.TScrollbar",
        background=[("active", Palette.CARD_HOVER)],
        arrowcolor=[("active", Palette.TEXT)],
    )

    style.configure(
        "Comparison.Treeview",
        background=Palette.CARD,
        fieldbackground=Palette.CARD,
        foreground=Palette.TEXT,
        borderwidth=0,
        rowheight=34,
        font=(font_family, 9),
    )
    style.configure(
        "Comparison.Treeview.Heading",
        background=Palette.CARD_ALT,
        foreground=Palette.MUTED,
        relief="flat",
        borderwidth=0,
        padding=(7, 9),
        font=(font_family, 8, "bold"),
    )
    style.map(
        "Comparison.Treeview",
        background=[("selected", Palette.ACCENT_DARK)],
        foreground=[("selected", Palette.TEXT)],
    )
    style.map(
        "Comparison.Treeview.Heading",
        background=[("active", Palette.CARD_HOVER)],
    )
    return style


def bind_hover(widget: "tk.Widget", normal: "str", hover: "str") -> "None":
    """Change a widget's background colour while the pointer is over it."""

    widget.bind("<Enter>", (lambda _event: widget.configure(bg=hover)))
    widget.bind("<Leave>", (lambda _event: widget.configure(bg=normal)))


def make_button(
    master: "tk.Misc",
    text: "str",
    command: "Callable[[], None]",
    *,
    font: "tuple",
    bg: "str" = Palette.CARD_ALT,
    fg: "str" = Palette.TEXT,
    active_bg: "str" = Palette.CARD_HOVER,
    active_fg: "str" = Palette.ACCENT,
    bordered: "bool" = True,
    hover: "bool" = True,
    padx: "int" = 0,
    pady: "int" = 6,
) -> "tk.Button":
    """Create a flat, dark-themed button with consistent interaction states.

    Centralising these options keeps every button in the application visually
    consistent and makes future theme changes a one-line edit.
    """

    button = tk.Button(
        master,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        activebackground=active_bg,
        activeforeground=active_fg,
        relief="flat",
        bd=0,
        font=font,
        cursor="hand2",
        padx=padx,
        pady=pady,
    )
    if bordered:
        button.configure(highlightthickness=1, highlightbackground=Palette.BORDER)
    if hover:
        bind_hover(button, bg, active_bg)
    return button


def new_card(
    parent: "tk.Misc", padding: "tuple[int, int]" = (14, 13)
) -> "tuple[tk.Frame, tk.Frame]":
    """Create a bordered card and return its outer and inner frames."""

    outer = tk.Frame(
        parent,
        bg=Palette.CARD,
        highlightbackground=Palette.BORDER,
        highlightthickness=1,
        bd=0,
    )
    inner = tk.Frame(outer, bg=Palette.CARD)
    inner.pack(fill="both", expand=True, padx=padding[0], pady=padding[1])
    return outer, inner


def section_heading(parent: "tk.Misc", text: "str", font_family: "str") -> "tk.Frame":
    row = tk.Frame(parent, bg=Palette.CARD)
    accent = tk.Frame(row, bg=Palette.ACCENT, width=3, height=11)
    accent.pack(side="left", padx=(0, 7))
    accent.pack_propagate(False)
    tk.Label(
        row,
        text=text.upper(),
        bg=Palette.CARD,
        fg=Palette.TEXT,
        font=(font_family, 9, "bold"),
        anchor="w",
    ).pack(side="left")
    return row


def field_label(
    parent: "tk.Misc", text: "str", font_family: "str", colour: "str" = Palette.MUTED
) -> "tk.Label":
    return tk.Label(
        parent,
        text=text.upper(),
        bg=Palette.CARD,
        fg=colour,
        font=(font_family, 8, "bold"),
        anchor="w",
    )


class AlgorithmSelector(tk.Frame):
    """A compact three-way segmented selector for BFS, UCS and A*."""

    def __init__(
        self,
        master: "tk.Misc",
        font_family: "str",
        command: "Callable[[str], None]",
        initial: "str" = "A*",
    ) -> "None":
        super().__init__(master, bg=Palette.CARD)
        self._command = command
        self._value = initial if initial in ALGORITHM_NAMES else "A*"
        self._buttons = {}
        for column, name in enumerate(ALGORITHM_NAMES):
            button = tk.Button(
                self,
                text=name,
                command=(lambda selected=name: self.select(selected)),
                bg=Palette.CARD_ALT,
                fg=Palette.MUTED,
                activebackground=Palette.CARD_HOVER,
                activeforeground=Palette.TEXT,
                relief="flat",
                bd=0,
                highlightthickness=1,
                highlightbackground=Palette.BORDER,
                highlightcolor=Palette.BORDER,
                font=(font_family, 10, "bold"),
                cursor="hand2",
                padx=4,
                pady=7,
                takefocus=True,
            )
            button.grid(
                row=0, column=column, sticky="ew", padx=(0, 6) if column < 2 else 0
            )
            self._buttons[name] = button
            self.grid_columnconfigure(column, weight=1)
        self._paint()

    @property
    def value(self) -> "str":
        """Currently selected algorithm name."""

        return self._value

    def select(self, algorithm: "str") -> "None":
        """Select an algorithm and notify the owner if it changed."""

        if algorithm not in self._buttons or algorithm == self._value:
            return None
        self._value = algorithm
        self._paint()
        self._command(algorithm)

    def set_value(self, algorithm: "str", notify: "bool" = False) -> "None":
        """Set the selection programmatically."""

        if algorithm not in self._buttons:
            return
        changed = algorithm != self._value
        self._value = algorithm
        self._paint()
        if notify and changed:
            self._command(algorithm)

    def _paint(self) -> "None":
        for name, button in self._buttons.items():
            if name == self._value:
                button.configure(
                    bg=Palette.ACCENT,
                    fg=Palette.CARD,
                    activebackground=Palette.ACCENT_HOVER,
                    activeforeground=Palette.CARD,
                    highlightbackground=Palette.ACCENT,
                )
            else:
                button.configure(
                    bg=Palette.CARD_ALT,
                    fg=Palette.MUTED,
                    activebackground=Palette.CARD_HOVER,
                    activeforeground=Palette.TEXT,
                    highlightbackground=Palette.BORDER,
                )


class ToggleRow(tk.Frame):
    """A small, fully themed on/off switch with a label."""

    def __init__(
        self,
        master: "tk.Misc",
        text: "str",
        variable: "tk.BooleanVar",
        command: "Callable[[], None]",
        font_family: "str",
    ) -> "None":
        super().__init__(master, bg=Palette.CARD, cursor="hand2")
        self._variable = variable
        self._command = command
        self._canvas = tk.Canvas(
            self,
            width=32,
            height=18,
            bg=Palette.CARD,
            highlightthickness=0,
            cursor="hand2",
        )
        self._canvas.pack(side="left", padx=(0, 9))
        self._label = tk.Label(
            self,
            text=text,
            bg=Palette.CARD,
            fg=Palette.TEXT,
            font=(font_family, 9),
            cursor="hand2",
            anchor="w",
        )
        self._label.pack(side="left", fill="x", expand=True)
        for widget in self, self._canvas, self._label:
            widget.bind("<Button-1>", self._toggle)
        self._variable.trace_add("write", self._on_variable_changed)
        self._draw()

    def _on_variable_changed(self, *_args: "object") -> "None":
        self._draw()

    def _toggle(self, _event: "tk.Event | None" = None) -> "None":
        self._variable.set(not self._variable.get())
        self._command()

    def _draw(self) -> "None":
        self._canvas.delete("all")
        enabled = self._variable.get()
        track = Palette.ACCENT if enabled else Palette.BORDER
        self._canvas.create_oval(1, 1, 17, 17, fill=track, outline=track)
        self._canvas.create_oval(15, 1, 31, 17, fill=track, outline=track)
        self._canvas.create_rectangle(9, 1, 23, 17, fill=track, outline=track)
        knob_left = 17 if enabled else 3
        knob_colour = "#F8FAFC" if enabled else Palette.MUTED
        self._canvas.create_oval(
            knob_left, 3, knob_left + 12, 15, fill=knob_colour, outline=""
        )


class ScrollablePanel(tk.Frame):
    """A vertically scrollable column that hides its scrollbar when unnecessary.

    Tkinter has no native scrollable frame.  This small wrapper places an inner
    frame on a canvas and keeps the inner frame's width synchronised with the
    visible area.  It is used for the left sidebar so the controls remain
    reachable on shorter displays.
    """

    def __init__(self, master: "tk.Misc") -> "None":
        super().__init__(master, bg=Palette.BG)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            self,
            bg=Palette.BG,
            highlightthickness=0,
            bd=0,
            width=1,
            height=1,
            yscrollincrement=24,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview,
            style="Campus.Vertical.TScrollbar",
        )
        self.scrollbar.grid(row=0, column=1, sticky="ns", padx=(5, 0))
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self._scrollbar_visible = True
        self.inner = tk.Frame(self.canvas, bg=Palette.BG)
        self._inner_window = self.canvas.create_window(
            (0, 0), window=self.inner, anchor="nw"
        )
        self.inner.bind("<Configure>", self._on_inner_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        self.after_idle(self._sync_scrollbar)

    def _on_inner_configure(self, _event: "tk.Event") -> "None":
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.after_idle(self._sync_scrollbar)

    def _on_canvas_configure(self, event: "tk.Event") -> "None":
        self.canvas.itemconfigure(self._inner_window, width=event.width)
        self.after_idle(self._sync_scrollbar)

    def _sync_scrollbar(self) -> "None":
        """Show the scrollbar only while the sidebar content overflows."""

        if not (self.winfo_ismapped() and self.canvas.winfo_ismapped()):
            return None
        needed = self.inner.winfo_reqheight() > self.canvas.winfo_height() + 2
        if needed and not self._scrollbar_visible:
            self.scrollbar.grid()
            self._scrollbar_visible = True
            self.canvas.yview_moveto(0.0)
            return
        if not needed:
            if self._scrollbar_visible:
                self.scrollbar.grid_remove()
                self._scrollbar_visible = False
                self.canvas.yview_moveto(0.0)

    def _pointer_inside(self, event: "tk.Event") -> "bool":
        """Return whether a wheel event happened over this sidebar."""

        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except (AttributeError, tk.TclError):
            pass
        else:
            while widget is not None:
                if widget is self:
                    return True
                widget = widget.master
        return False

    def _on_mousewheel(self, event: "tk.Event") -> "str | None":
        if not self._pointer_inside(event):
            return
        if self.inner.winfo_reqheight() <= self.canvas.winfo_height() + 2:
            return
        delta = getattr(event, "delta", 0)
        if delta == 0:
            return
        step = -1 if delta > 0 else 1
        self.canvas.yview_scroll(step * 3, "units")
        return "break"


def enable_high_dpi() -> None:
    """Enable crisp native rendering on high-DPI Windows displays."""
    import ctypes
    import sys

    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def pick_font(root: tk.Misc, candidates: list[str], fallback: str) -> str:
    """Return the first installed font from ``candidates``."""
    available = set(tkfont.families(root))
    for family in candidates:
        if family in available:
            return family
    return fallback


def pluralise(value: int, singular: str, plural: str | None = None) -> str:
    return f"{value} {singular if value == 1 else (plural or singular + 's')}"


def format_distance(metres: float) -> str:
    return f"{metres:,.0f} m"


def compact_route(names: list[str]) -> str:
    """Return a table-friendly route summary that still shows both endpoints."""
    if len(names) <= 4:
        return "  →  ".join(names)
    return f"{names[0]}  →  {names[1]}  →  …  →  {names[-1]}"
