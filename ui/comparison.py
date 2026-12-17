"""Modal dialog that compares BFS, UCS and A* on the current route."""

from __future__ import annotations
import math
import tkinter as tk
from tkinter import ttk
from typing import Callable
from core.campus import CampusNode
from core.search_algorithms import ALGORITHM_NAMES, SearchResult
from ui.design import Palette, compact_route, format_distance, make_button

INSIGHT_TEXT = "BFS optimises the number of stops and ignores distance. UCS optimises walking distance by expanding cheapest routes first. A* returns the same optimal distance as UCS, but its admissible straight-line heuristic usually expands fewer nodes. Times are single-run wall-clock measurements and are intentionally tiny."


class ComparisonDialog(tk.Toplevel):
    """A self-contained comparison table with a 'use this algorithm' action."""

    def __init__(
        self,
        master: "tk.Misc",
        *,
        start: "CampusNode",
        destination: "CampusNode",
        results: "dict[str, SearchResult]",
        current_algorithm: "str",
        font_family: "str",
        display_font: "str",
        on_use: "Callable[[str], None]",
        on_closed: "Callable[[], None]",
    ) -> "None":
        super().__init__(master)
        self._results = results
        self._on_use = on_use
        self._on_closed = on_closed
        self._font = font_family
        self._display_font = display_font
        self._tree = None
        self._path_label = None
        self.title("Algorithm comparison")
        self.configure(bg=Palette.BG)
        self.transient(master)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", (lambda _event: self.close()))
        width = min(1280, max(1040, self.winfo_screenwidth() - 80))
        height = 450
        self.update_idletasks()
        x = master.winfo_rootx() + max(0, (master.winfo_width() - width) // 2)
        y = master.winfo_rooty() + max(0, (master.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        outer = tk.Frame(self, bg=Palette.BG)
        outer.pack(fill="both", expand=True, padx=22, pady=18)
        tk.Label(
            outer,
            text="Algorithm comparison",
            bg=Palette.BG,
            fg=Palette.TEXT,
            font=(self._display_font, 19, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            outer,
            text=f"{start.name}  →  {destination.name}  ·  same campus graph, same endpoints, three search strategies",
            bg=Palette.BG,
            fg=Palette.MUTED,
            font=(self._font, 9),
            anchor="w",
        ).pack(fill="x", pady=(3, 13))
        self._tree = self._build_tree(outer, width)
        self._tree.bind("<<TreeviewSelect>>", self._on_selected)
        self._tree.bind("<Double-1>", (lambda _event: self._use_selected()))
        self._tree.selection_set(current_algorithm)
        self._tree.focus(current_algorithm)
        self._path_label = tk.Label(
            outer,
            text="",
            bg=Palette.BG,
            fg=Palette.MUTED,
            font=(self._font, 9),
            justify="left",
            anchor="w",
            wraplength=max(960, width - 80),
        )
        self._path_label.pack(fill="x", pady=(10, 9))
        self._build_insight(outer, width)
        self._build_buttons(outer)
        self._on_selected()
        self.grab_set()
        self.focus_force()

    def _build_tree(self, parent: "tk.Misc", dialog_width: "int") -> "ttk.Treeview":
        table_frame = tk.Frame(
            parent,
            bg=Palette.CARD,
            highlightbackground=Palette.BORDER,
            highlightthickness=1,
        )
        table_frame.pack(fill="x")
        columns = ("algorithm", "cost", "hops", "expanded", "time", "route")
        tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=3,
            style="Comparison.Treeview",
            selectmode="browse",
        )
        headings = {
            "algorithm": "ALGORITHM",
            "cost": "TOTAL TRAVEL COST",
            "hops": "PATH LENGTH (HOPS)",
            "expanded": "EXPLORED NODES",
            "time": "EXECUTION TIME (MS)",
            "route": "ROUTE",
        }
        fixed_width = 755
        widths = {
            "algorithm": 110,
            "cost": 160,
            "hops": 170,
            "expanded": 145,
            "time": 170,
            "route": max(280, dialog_width - 44 - fixed_width),
        }
        for column in columns:
            tree.heading(column, text=headings[column])
            tree.column(
                column,
                width=widths[column],
                minwidth=80,
                anchor="w" if column in ("algorithm", "route") else "center",
                stretch=column == "route",
            )
        tree.tag_configure(
            "optimal", background=Palette.ACCENT_DARK, foreground=Palette.TEXT
        )
        tree.pack(fill="x")
        finite_costs = [
            result.total_cost
            for result in self._results.values()
            if math.isfinite(result.total_cost)
        ]
        best_cost = min(finite_costs) if finite_costs else math.inf
        for algorithm in ALGORITHM_NAMES:
            result = self._results[algorithm]
            is_optimal = (
                math.isfinite(result.total_cost)
                and math.isfinite(best_cost)
                and abs(result.total_cost - best_cost) < 0.01
            )
            if result.found:
                cost_text = format_distance(result.total_cost)
                route_text = compact_route(result.path)
                hops_text = str(result.path_length)
            else:
                cost_text = "Unreachable"
                route_text = "No route with the current closures"
                hops_text = "—"
            values = (
                algorithm,
                cost_text,
                hops_text,
                str(result.explored_nodes),
                f"{result.execution_time_ms:.3f}",
                route_text,
            )
            tree.insert(
                "",
                "end",
                iid=algorithm,
                values=values,
                tags=("optimal",) if is_optimal else (),
            )
            continue
        return tree

    def _build_insight(self, parent: "tk.Misc", dialog_width: "int") -> "None":
        insight = tk.Frame(parent, bg=Palette.CARD_ALT)
        insight.pack(fill="x")
        tk.Frame(insight, bg=Palette.AMBER, width=3).pack(side="left", fill="y")
        tk.Label(
            insight,
            text=INSIGHT_TEXT,
            bg=Palette.CARD_ALT,
            fg=Palette.MUTED,
            font=(self._font, 9),
            justify="left",
            anchor="w",
            wraplength=max(920, dialog_width - 120),
        ).pack(side="left", fill="x", expand=True, padx=11, pady=9)

    def _build_buttons(self, parent: "tk.Misc") -> "None":
        buttons = tk.Frame(parent, bg=Palette.BG)
        buttons.pack(fill="x", side="bottom", pady=(14, 0))
        close_button = make_button(
            buttons,
            "Close",
            self.close,
            font=(self._font, 9, "bold"),
            fg=Palette.MUTED,
            active_fg=Palette.TEXT,
            padx=18,
            pady=8,
        )
        close_button.pack(side="right")
        use_button = make_button(
            buttons,
            "Use selected algorithm",
            self._use_selected,
            font=(self._font, 9, "bold"),
            bg=Palette.ACCENT,
            fg=Palette.CARD,
            active_bg=Palette.ACCENT_HOVER,
            active_fg=Palette.CARD,
            bordered=False,
            padx=18,
            pady=8,
        )
        use_button.pack(side="right", padx=(0, 8))

    def _selected_algorithm(self) -> "str | None":
        if self._tree is None:
            return
        selection = self._tree.selection()
        if selection:
            return selection[0]

    def _on_selected(self, _event: "tk.Event | None" = None) -> "None":
        if self._tree is None or self._path_label is None:
            return None
        algorithm = self._selected_algorithm()
        if algorithm is None:
            return
        result = self._results.get(algorithm)
        if result is None:
            return
        if result.found:
            names = "  →  ".join(result.path)
            self._path_label.configure(
                text=f"{algorithm} path:  {names}", fg=Palette.MUTED
            )
            return
        self._path_label.configure(
            text=f"{algorithm} did not find a route.", fg=Palette.CORAL
        )

    def _use_selected(self) -> "None":
        algorithm = self._selected_algorithm()
        if algorithm is None:
            return
        self.close()
        self._on_use(algorithm)

    def close(self) -> "None":
        """Release the modal grab and destroy the dialog."""

        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            self.destroy()
        except tk.TclError:
            pass
        self._on_closed()
