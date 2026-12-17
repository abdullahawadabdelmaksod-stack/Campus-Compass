"""Application shell and controller for the Smart Campus Navigation System."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from core.campus import CampusGraph, CampusNode, create_default_campus
from core.search_algorithms import SearchResult, compare_algorithms, run_search
from ui.animation import SearchReplay
from ui.comparison import ComparisonDialog
from ui.map_view import CampusMapView
from ui.sidebar_left import (
    build_left_sidebar,
    refresh_algorithm_ui,
    reset_map_state,
    set_algorithm,
)
from ui.sidebar_right import (
    build_right_sidebar,
    update_diagnostics,
    update_directions,
    update_summary,
)
from ui.design import (
    ALGORITHM_INFO,
    CATEGORY_META,
    DEFAULT_ALGORITHM,
    DEFAULT_DESTINATION_NAME,
    DEFAULT_START_NAME,
    Palette,
    STATUS_COLOURS,
    ScrollablePanel,
    configure_styles,
    enable_high_dpi,
    format_distance,
    make_button,
    pick_font,
    pluralise,
    section_heading,
)

SEARCH_REPLAY_DELAY_MS = 180


class CampusNavigationApp(tk.Tk):
    """Desktop application for interactive campus route planning."""

    def __init__(self) -> "None":
        super().__init__()
        self.graph = create_default_campus()
        self._id_to_node = {node.node_id: node for node in self.graph.nodes}
        self._name_to_id = {node.name: node.node_id for node in self.graph.nodes}
        self._location_names = sorted(self._name_to_id)
        self._edge_label_to_key = {}
        self._edge_key_to_label = {}
        for edge in self.graph.edges:
            source_name = self._id_to_node[edge.source].name
            target_name = self._id_to_node[edge.target].name
            label = f"{source_name}  ↔  {target_name}"
            self._edge_label_to_key[label] = edge.key
            self._edge_key_to_label[edge.key] = label
        self._edge_labels = list(self._edge_label_to_key)
        self._start_var = tk.StringVar(value=DEFAULT_START_NAME)
        self._destination_var = tk.StringVar(value=DEFAULT_DESTINATION_NAME)
        self._show_explored_var = tk.BooleanVar(value=True)
        self._show_weights_var = tk.BooleanVar(value=False)
        self._step_free_only_var = tk.BooleanVar(value=False)
        self._edge_var = tk.StringVar()
        self._algorithm = DEFAULT_ALGORITHM
        self._result = None
        self._no_route_signature = None
        self._comparison = None
        self._replay = SearchReplay(
            self.after, self.after_cancel, step_delay_ms=SEARCH_REPLAY_DELAY_MS
        )
        self._font = pick_font(
            self,
            ["Segoe UI Variable Text", "Segoe UI", "Helvetica Neue", "Arial"],
            "TkDefaultFont",
        )
        self._display_font = pick_font(
            self,
            [
                "Segoe UI Variable Display",
                "Segoe UI Semibold",
                "Segoe UI",
                "Helvetica Neue",
                "Arial",
            ],
            self._font,
        )
        self._mono_font = pick_font(
            self, ["Cascadia Mono", "Consolas", "SF Mono", "Courier New"], "TkFixedFont"
        )
        self._configure_window()
        self.style = configure_styles(self, self._font)
        self._build_ui()
        self._bind_shortcuts()
        refresh_algorithm_ui(self)
        self.after(180, self.find_route)

    def _configure_window(self) -> "None":
        self.title("Campus Compass — Find your way around campus")
        self.configure(bg=Palette.BG)
        self.option_add("*tearOff", False)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = min(1720, max(1180, screen_width - 40))
        height = min(920, max(740, screen_height - 60))
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(min(1320, width), min(760, height))
        try:
            self.state("zoomed")
        except tk.TclError:
            pass
        self.option_add("*TCombobox*Listbox.background", Palette.CARD_ALT)
        self.option_add("*TCombobox*Listbox.foreground", Palette.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", Palette.ACCENT)
        self.option_add("*TCombobox*Listbox.selectForeground", Palette.TEXT)
        self.option_add("*TCombobox*Listbox.borderWidth", 0)
        self._make_window_icon()

    def _make_window_icon(self) -> "None":
        icon = tk.PhotoImage(width=32, height=32)
        icon.put(Palette.CARD_ALT, to=(0, 0, 32, 32))
        icon.put(Palette.ACCENT, to=(4, 4, 28, 28))
        icon.put(Palette.CARD, to=(7, 7, 25, 25))
        for x, y in ((10, 21), (14, 17), (18, 19), (22, 12)):
            icon.put(Palette.ACCENT, to=(x, y, x + 3, y + 3))
        icon.put(Palette.GREEN, to=(8, 22, 12, 26))
        icon.put(Palette.CORAL, to=(21, 9, 25, 13))
        self._window_icon = icon
        self.iconphoto(True, icon)

    def _build_ui(self) -> "None":
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        header = tk.Frame(self, bg=Palette.BG, height=82)
        self._header = header
        header.grid(row=0, column=0, sticky="ew")
        header.pack_propagate(False)
        self._build_header(header)
        header_rule = tk.Frame(self, bg=Palette.BORDER, height=1)
        self._header_rule = header_rule
        header_rule.grid(row=1, column=0, sticky="ew")
        body = tk.Frame(self, bg=Palette.BG)
        self._body = body
        body.grid(row=2, column=0, sticky="nsew", padx=16, pady=(11, 9))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, minsize=270)
        body.grid_columnconfigure(1, weight=1)
        body.grid_columnconfigure(2, minsize=300)
        left = ScrollablePanel(body)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 11))
        self._left_panel = left
        build_left_sidebar(self, left.inner)
        map_card = self._build_map_card(body)
        self._map_card = map_card
        map_card.grid(row=0, column=1, sticky="nsew")
        right = tk.Frame(body, bg=Palette.BG)
        right.grid(row=0, column=2, sticky="nsew", padx=(11, 0))
        self._right_panel = right
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        build_right_sidebar(self, right)
        footer_rule = tk.Frame(self, bg=Palette.BORDER, height=1)
        self._footer_rule = footer_rule
        footer_rule.grid(row=3, column=0, sticky="ew")
        footer = tk.Frame(self, bg=Palette.BG, height=32)
        self._footer = footer
        footer.grid(row=4, column=0, sticky="ew")
        footer.pack_propagate(False)
        self._build_footer(footer)

    def _build_header(self, parent: "tk.Frame") -> "None":
        left = tk.Frame(parent, bg=Palette.BG)
        left.pack(side="left", fill="y", padx=22)
        logo = tk.Canvas(left, width=46, height=46, bg=Palette.BG, highlightthickness=0)
        logo.pack(side="left", pady=18, padx=(0, 13))
        logo.create_oval(
            2, 2, 44, 44, fill=Palette.CARD_ALT, outline=Palette.BORDER, width=1
        )
        logo.create_line(
            12, 33, 20, 24, 28, 27, 35, 14, fill=Palette.ACCENT, width=2, smooth=True
        )
        logo.create_oval(9, 30, 15, 36, fill=Palette.GREEN, outline=Palette.BG, width=1)
        logo.create_oval(
            32, 11, 38, 17, fill=Palette.CORAL, outline=Palette.BG, width=1
        )
        title_wrap = tk.Frame(left, bg=Palette.BG)
        title_wrap.pack(side="left", pady=(8, 4))
        tk.Label(
            title_wrap,
            text="Campus Compass",
            bg=Palette.BG,
            fg=Palette.TEXT,
            font=(self._display_font, 18, "bold"),
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_wrap,
            text="Find a clear path across campus",
            bg=Palette.BG,
            fg=Palette.MUTED,
            font=(self._font, 8),
            anchor="w",
        ).pack(anchor="w", pady=(1, 0))
        right = tk.Frame(parent, bg=Palette.BG)
        right.pack(side="right", fill="y", padx=22)
        badge_bg, badge_fg = ALGORITHM_INFO[self._algorithm][2]
        self._header_algo_badge = tk.Frame(
            right, bg=badge_bg, highlightthickness=1, highlightbackground=Palette.BORDER
        )
        self._header_algo_badge.pack(side="right", pady=24, padx=(10, 0))
        self._header_algo_label = tk.Label(
            self._header_algo_badge,
            text=f"{self._algorithm} ACTIVE",
            bg=badge_bg,
            fg=badge_fg,
            font=(self._font, 8, "bold"),
            padx=10,
            pady=4,
        )
        self._header_algo_label.pack()
        location_badge = tk.Frame(
            right,
            bg=Palette.CARD,
            highlightthickness=1,
            highlightbackground=Palette.BORDER,
        )
        location_badge.pack(side="right", pady=24)
        tk.Label(
            location_badge,
            text="●",
            bg=Palette.CARD,
            fg=Palette.GREEN,
            font=(self._font, 8),
            padx=0,
        ).pack(side="left", padx=(9, 4), pady=4)
        tk.Label(
            location_badge,
            text=f"{len(self.graph)} LOCATIONS  ·  {len(self.graph.edges)} WALKWAYS",
            bg=Palette.CARD,
            fg=Palette.MUTED,
            font=(self._font, 8, "bold"),
            padx=0,
            pady=4,
        ).pack(side="left", padx=(0, 9))

    def _build_map_card(self, parent: "tk.Frame") -> "tk.Frame":
        card = tk.Frame(
            parent,
            bg=Palette.CARD,
            highlightbackground=Palette.BORDER,
            highlightthickness=1,
            bd=0,
        )
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)
        header = tk.Frame(card, bg=Palette.CARD)
        header.grid(row=0, column=0, sticky="ew", padx=15, pady=(12, 9))
        header.grid_columnconfigure(0, weight=1)
        title_wrap = tk.Frame(header, bg=Palette.CARD)
        title_wrap.grid(row=0, column=0, sticky="w")
        section_heading(title_wrap, "Interactive campus map", self._font).pack(
            anchor="w"
        )
        tk.Label(
            title_wrap,
            text="Click a place for your destination  ·  right-click for your start  ·  drag to move the map",
            bg=Palette.CARD,
            fg=Palette.SUBTLE,
            font=(self._font, 8),
            anchor="w",
        ).pack(anchor="w", pady=(3, 0))
        reset_map_button = make_button(
            header,
            "Reset map",
            (lambda: reset_map_state(self)),
            font=(self._font, 8, "bold"),
            fg=Palette.TEXT,
            active_fg=Palette.ACCENT,
            padx=10,
            pady=5,
        )
        self._map_expand_button = make_button(
            header,
            "Expand map",
            self._toggle_map_expanded,
            font=(self._font, 8, "bold"),
            fg=Palette.ACCENT,
            active_fg=Palette.TEXT,
            padx=10,
            pady=5,
        )
        self._map_expand_button.grid(row=0, column=1, sticky="e", padx=(0, 6))
        reset_map_button.grid(row=0, column=2, sticky="e", padx=(0, 6))
        reset_view_button = make_button(
            header,
            "Reset view",
            (lambda: self._map_view.reset_view()),
            font=(self._font, 8, "bold"),
            fg=Palette.MUTED,
            active_fg=Palette.TEXT,
            padx=10,
            pady=5,
        )
        reset_view_button.grid(row=0, column=3, sticky="e")
        canvas_holder = tk.Frame(card, bg=Palette.MAP_BG)
        canvas_holder.grid(row=1, column=0, sticky="nsew")
        canvas_holder.grid_rowconfigure(0, weight=1)
        canvas_holder.grid_columnconfigure(0, weight=1)
        self._map_view = CampusMapView(
            canvas_holder, self.graph, self._on_map_node_clicked
        )
        self._map_view.grid(row=0, column=0, sticky="nsew")
        self._map_view.set_endpoints(*self._current_endpoint_ids())
        self._map_view.render()
        self._build_map_legend(card)
        return card

    def _toggle_map_expanded(self) -> "None":
        """Give the map the full body width while keeping controls one click away."""

        expanded = self._map_expand_button.cget("text") == "Expand map"
        if expanded:
            self._left_panel.grid_remove()
            self._right_panel.grid_remove()
            self._header.grid_remove()
            self._header_rule.grid_remove()
            self._footer_rule.grid_remove()
            self._footer.grid_remove()
            self._body.grid_configure(padx=0, pady=0)
            self._body.grid_columnconfigure(0, minsize=0)
            self._body.grid_columnconfigure(2, minsize=0)
            self._map_card.grid_configure(column=0, columnspan=3)
            self._map_expand_button.configure(text="Show panels")
            self.attributes("-fullscreen", True)
            return
        self.attributes("-fullscreen", False)
        self._map_card.grid_configure(column=1, columnspan=1)
        self._body.grid_configure(padx=16, pady=(11, 9))
        self._body.grid_columnconfigure(0, minsize=270)
        self._body.grid_columnconfigure(2, minsize=300)
        self._left_panel.grid()
        self._right_panel.grid()
        self._header.grid()
        self._header_rule.grid()
        self._footer_rule.grid()
        self._footer.grid()
        self._map_expand_button.configure(text="Expand map")

    def _build_map_legend(self, parent: "tk.Frame") -> "None":
        legend_bar = tk.Frame(parent, bg=Palette.CARD)
        legend_bar.grid(row=2, column=0, sticky="ew")
        tk.Frame(legend_bar, bg=Palette.BORDER, height=1).pack(fill="x")
        inner = tk.Frame(legend_bar, bg=Palette.CARD)
        inner.pack(fill="x", padx=15, pady=6)
        for column in range(4):
            inner.grid_columnconfigure(column, weight=1)
        for index, category in enumerate(CATEGORY_META):
            row = index // 4
            column = index % 4
            item = tk.Frame(inner, bg=Palette.CARD)
            item.grid(row=row, column=column, sticky="w", pady=1)
            dot = tk.Canvas(
                item, width=9, height=9, bg=Palette.CARD, highlightthickness=0
            )
            dot.pack(side="left", padx=(0, 5))
            dot.create_oval(1, 1, 8, 8, fill=CATEGORY_META[category][1], outline="")
            tk.Label(
                item,
                text=CATEGORY_META[category][0],
                bg=Palette.CARD,
                fg=Palette.MUTED,
                font=(self._font, 8),
            ).pack(side="left")
            continue
        route_item = tk.Frame(inner, bg=Palette.CARD)
        route_item.grid(row=1, column=3, sticky="w", pady=1)
        sample = tk.Canvas(
            route_item, width=14, height=9, bg=Palette.CARD, highlightthickness=0
        )
        sample.pack(side="left", padx=(0, 3))
        sample.create_line(1, 4, 13, 4, fill=Palette.ACCENT, width=3, capstyle="round")
        tk.Label(
            route_item,
            text="Active route",
            bg=Palette.CARD,
            fg=Palette.MUTED,
            font=(self._font, 8),
        ).pack(side="left")
        blocked_item = tk.Frame(inner, bg=Palette.CARD)
        blocked_item.grid(row=2, column=0, sticky="w", pady=1)
        blocked_sample = tk.Canvas(
            blocked_item, width=14, height=9, bg=Palette.CARD, highlightthickness=0
        )
        blocked_sample.pack(side="left", padx=(0, 3))
        blocked_sample.create_line(
            1, 4, 13, 4, fill=Palette.CORAL, width=2, dash=(3, 2)
        )
        tk.Label(
            blocked_item,
            text="Blocked walkway",
            bg=Palette.CARD,
            fg=Palette.MUTED,
            font=(self._font, 8),
        ).pack(side="left")

    def _build_footer(self, parent: "tk.Frame") -> "None":
        left = tk.Frame(parent, bg=Palette.BG)
        left.pack(side="left", fill="y", padx=20)
        self._status_dot = tk.Label(
            left, text="●", bg=Palette.BG, fg=Palette.GREEN, font=(self._font, 8)
        )
        self._status_dot.pack(side="left", pady=7, padx=(0, 6))
        self._status_var = tk.StringVar(
            value="Ready · choose two locations to plan a route."
        )
        self._status_label = tk.Label(
            left,
            textvariable=self._status_var,
            bg=Palette.BG,
            fg=Palette.MUTED,
            font=(self._font, 8),
            anchor="w",
        )
        self._status_label.pack(side="left", pady=7)
        right = tk.Label(
            parent,
            text="BFS  ·  UCS  ·  A*    |    implemented from scratch in pure Python",
            bg=Palette.BG,
            fg=Palette.SUBTLE,
            font=(self._font, 8),
        )
        right.pack(side="right", padx=20, pady=7)

    def _bind_shortcuts(self) -> "None":
        self.bind("<Control-Return>", self.find_route)
        self.bind("<F5>", self.find_route)
        self.bind("<Control-Shift-C>", (lambda _event: self.open_comparison()))

    def _cancel_animation(self, render: "bool" = True) -> "None":
        replay = getattr(self, "_replay", None)
        if replay is not None:
            replay.cancel()
        map_view = getattr(self, "_map_view", None)
        if map_view is None:
            return
        map_view.clear_replay_state()
        if render:
            map_view.render()

    def _start_animation(self, result: "SearchResult") -> "None":
        self._map_view.set_replay_state([], show_route=False)
        self._map_view.render()
        self._replay.start(
            result.explored_ids, self._on_animation_step, self._on_animation_finished
        )

    def _on_animation_step(
        self, revealed_ids: "tuple[str, ...]", revealed: "int", total: "int"
    ) -> "None":
        self._map_view.set_replay_state(revealed_ids, show_route=False)
        self._map_view.render()
        algorithm = self._result.algorithm if self._result is not None else "search"
        self._set_status(
            f"Animating {algorithm}: expanded {revealed} of {total} nodes…", "ok"
        )

    def _on_animation_finished(self) -> "None":
        self._map_view.clear_replay_state()
        self._map_view.render()
        if self._result is not None and self._result.found:
            self._set_route_status(self._result)

    def _current_endpoint_ids(self) -> "tuple[str | None, str | None]":
        start_id = self._name_to_id.get(self._start_var.get())
        destination_id = self._name_to_id.get(self._destination_var.get())
        return start_id, destination_id

    def find_route(
        self, _event: "tk.Event | None" = None, *, animate: "bool" = False
    ) -> "None":
        """Run the active algorithm for the current start and destination."""

        self._cancel_animation(render=True)
        start_id, destination_id = self._current_endpoint_ids()
        if start_id is None or destination_id is None:
            self._set_status("Choose a valid start and destination.", "warning")
            return
        step_free_only = self._step_free_only_var.get()
        try:
            result = run_search(
                self.graph,
                self._algorithm,
                start_id,
                destination_id,
                step_free_only=step_free_only,
            )
        except ValueError as exc:
            self._set_status(str(exc), "error")
            return
        self._result = result
        self._map_view.set_result(result)
        self._map_view.set_endpoints(start_id, destination_id)
        update_summary(self, result)
        update_directions(self, result)
        update_diagnostics(self, result)
        if result.found:
            self._no_route_signature = None
            if animate and result.explored_ids:
                self._start_animation(result)
                return
            self._map_view.clear_replay_state()
            self._map_view.render()
            self._set_route_status(result)
            return
        self._map_view.clear_replay_state()
        self._map_view.render()
        self._set_no_route_status()
        self._notify_no_route(start_id, destination_id)

    def _set_route_status(self, result: "SearchResult") -> "None":
        start_name = self._id_to_node[result.start].name
        destination_name = self._id_to_node[result.goal].name
        constraint = " · step-free" if self._step_free_only_var.get() else ""
        self._set_status(
            f"{result.algorithm}: {start_name} → {destination_name}{constraint} · {format_distance(result.total_cost)} · {pluralise(result.path_length, 'leg')} · {pluralise(result.explored_nodes, 'node')} expanded.",
            "ok",
        )

    def _set_no_route_status(self) -> "None":
        if self._step_free_only_var.get():
            message = "No step-free walking route connects these locations. Reopen a walkway or turn off 'Step-free routes only'."
        elif self.graph.blocked_edges:
            message = "No walking route connects these locations while these walkways are blocked."
        else:
            message = "No walking route connects these locations."
        self._set_status(message, "warning")

    def _notify_no_route(self, start_id: "str", destination_id: "str") -> "None":
        """Show one warning per start, destination, filter and closure set."""

        blocked = frozenset((edge.key for edge in self.graph.blocked_edges))
        step_free_only = self._step_free_only_var.get()
        signature = self._algorithm, start_id, destination_id, step_free_only, blocked
        if signature == self._no_route_signature:
            return
        self._no_route_signature = signature
        start_name = self._id_to_node[start_id].name
        destination_name = self._id_to_node[destination_id].name
        if step_free_only:
            if blocked:
                detail = "No step-free route remains: walkways may be closed or may include steps.\n\nReopen a walkway, or turn off 'Step-free routes only' to allow stair walkways."
            else:
                detail = "These locations are not connected by step-free walkways.\n\nTurn off 'Step-free routes only' to allow stair walkways."
        elif blocked:
            detail = "Every walking route between these locations is currently blocked.\n\nUse the Road closures panel to reopen a walkway, or press Reset map."
        else:
            detail = "These two locations are not connected in the campus graph."
        messagebox.showwarning(
            "No route available",
            f"No route from {start_name} to {destination_name}.\n\n{detail}",
            parent=self,
        )

    def _set_status(self, message: "str", tone: "str" = "ok") -> "None":
        self._status_var.set(message)
        self._status_dot.configure(fg=STATUS_COLOURS.get(tone, Palette.MUTED))

    def open_comparison(self) -> "None":
        """Open a modal table comparing BFS, UCS and A* on the current route."""

        if self._comparison is not None:
            self._comparison.lift()
            return
        start_id, destination_id = self._current_endpoint_ids()
        if start_id is None or destination_id is None:
            self._set_status("Choose a valid start and destination first.", "warning")
            return
        results = compare_algorithms(
            self.graph,
            start_id,
            destination_id,
            step_free_only=self._step_free_only_var.get(),
        )
        self._comparison = ComparisonDialog(
            self,
            start=self._id_to_node[start_id],
            destination=self._id_to_node[destination_id],
            results=results,
            current_algorithm=self._algorithm,
            font_family=self._font,
            display_font=self._display_font,
            on_use=self._use_compared_algorithm,
            on_closed=self._clear_comparison,
        )

    def _clear_comparison(self) -> "None":
        self._comparison = None

    def _use_compared_algorithm(self, algorithm: "str") -> "None":
        set_algorithm(self, algorithm, rerun=True)
        self._set_status(f"Switched to {algorithm} and recomputed the route.", "ok")

    def _on_map_node_clicked(self, node: "CampusNode", button: "int") -> "None":
        if button == 1:
            self._destination_var.set(node.name)
            self._set_status(f"Destination set to {node.name}.", "ok")
        elif button == 3:
            self._start_var.set(node.name)
            self._set_status(f"Start set to {node.name}.", "ok")
        else:
            return
        self.find_route()

    def destroy(self) -> "None":
        replay = getattr(self, "_replay", None)
        if replay is not None:
            replay.cancel()
        super().destroy()


def run_app() -> "None":
    """Create and run the Tkinter application."""

    enable_high_dpi()
    app = CampusNavigationApp()
    app.mainloop()
