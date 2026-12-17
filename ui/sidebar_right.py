"""Right sidebar: route summary, directions and search diagnostics."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from core.search_algorithms import SearchResult
from ui.design import (
    ALGORITHM_INFO,
    Palette,
    make_button,
    new_card,
    pluralise,
    section_heading,
)

if TYPE_CHECKING:
    from ui.app import CampusNavigationApp


def build_right_sidebar(app: CampusNavigationApp, parent: tk.Frame) -> None:
    summary = _build_summary_card(app, parent)
    summary.grid(row=0, column=0, sticky="ew", pady=(0, 9))

    directions = _build_directions_card(app, parent)
    directions.grid(row=1, column=0, sticky="nsew", pady=(0, 9))

    diagnostics = _build_diagnostics_card(app, parent)
    diagnostics.grid(row=2, column=0, sticky="ew")


def _build_summary_card(app: CampusNavigationApp, parent: tk.Frame) -> tk.Frame:
    card, inner = new_card(parent)
    heading_row = tk.Frame(inner, bg=Palette.CARD)
    heading_row.pack(fill="x")
    section_heading(heading_row, "Route summary", app._font).pack(side="left")

    badge_bg, badge_fg = ALGORITHM_INFO[app._algorithm][2]
    app._summary_algo_badge = tk.Label(
        heading_row,
        text=app._algorithm,
        bg=badge_bg,
        fg=badge_fg,
        font=(app._font, 8, "bold"),
        padx=8,
        pady=3,
    )
    app._summary_algo_badge.pack(side="right")

    cost_row = tk.Frame(inner, bg=Palette.CARD)
    cost_row.pack(fill="x", pady=(8, 0))
    app._cost_value_label = tk.Label(
        cost_row,
        text="—",
        bg=Palette.CARD,
        fg=Palette.TEXT,
        font=(app._display_font, 29, "bold"),
        anchor="w",
    )
    app._cost_value_label.pack(side="left")
    app._cost_unit_label = tk.Label(
        cost_row,
        text="m",
        bg=Palette.CARD,
        fg=Palette.MUTED,
        font=(app._font, 11, "bold"),
        anchor="sw",
    )
    app._cost_unit_label.pack(side="left", padx=(4, 0), pady=(0, 5))

    app._cost_caption_label = tk.Label(
        inner,
        text="SHORTEST WALKING DISTANCE",
        bg=Palette.CARD,
        fg=Palette.SUBTLE,
        font=(app._font, 7, "bold"),
        anchor="w",
    )
    app._cost_caption_label.pack(fill="x", pady=(0, 5))

    app._route_label = tk.Label(
        inner,
        text="Main Gate  →  Residence North",
        bg=Palette.CARD,
        fg=Palette.MUTED,
        font=(app._font, 9),
        anchor="w",
        justify="left",
        wraplength=310,
    )
    app._route_label.pack(fill="x", pady=(0, 7))

    chips = tk.Frame(inner, bg=Palette.CARD)
    chips.pack(fill="x")
    app._stops_chip = tk.Label(
        chips,
        text="—",
        bg=Palette.CARD_ALT,
        fg=Palette.TEXT,
        font=(app._font, 8, "bold"),
        padx=8,
        pady=3,
    )
    app._stops_chip.pack(side="left")
    app._quality_chip = tk.Label(
        chips,
        text="READY",
        bg=Palette.CARD_ALT,
        fg=Palette.MUTED,
        font=(app._font, 8, "bold"),
        padx=8,
        pady=3,
    )
    app._quality_chip.pack(side="left", padx=(6, 0))
    return card


def _build_directions_card(app: CampusNavigationApp, parent: tk.Frame) -> tk.Frame:
    card, inner = new_card(parent, padding=(14, 12))
    heading_row = tk.Frame(inner, bg=Palette.CARD)
    heading_row.pack(fill="x")
    section_heading(heading_row, "Turn-by-turn", app._font).pack(side="left")
    app._directions_meta_label = tk.Label(
        heading_row,
        text="",
        bg=Palette.CARD,
        fg=Palette.SUBTLE,
        font=(app._font, 8),
    )
    app._directions_meta_label.pack(side="right")

    text_wrap = tk.Frame(inner, bg=Palette.CARD)
    text_wrap.pack(fill="both", expand=True, pady=(8, 0))
    text_wrap.grid_rowconfigure(0, weight=1)
    text_wrap.grid_columnconfigure(0, weight=1)

    app._directions_text = tk.Text(
        text_wrap,
        bg=Palette.CARD,
        fg=Palette.TEXT,
        insertbackground=Palette.TEXT,
        selectbackground=Palette.ACCENT_DARK,
        selectforeground=Palette.TEXT,
        relief="flat",
        bd=0,
        highlightthickness=0,
        wrap="word",
        width=1,
        padx=1,
        pady=0,
        height=8,
        font=(app._font, 9),
        spacing1=0,
        spacing3=0,
        cursor="arrow",
    )
    app._directions_text.grid(row=0, column=0, sticky="nsew")
    scrollbar = ttk.Scrollbar(
        text_wrap,
        orient="vertical",
        command=app._directions_text.yview,
        style="Campus.Vertical.TScrollbar",
    )
    scrollbar.grid(row=0, column=1, sticky="ns", padx=(5, 0))
    app._directions_text.configure(yscrollcommand=scrollbar.set)

    app._directions_text.tag_configure(
        "index",
        foreground=Palette.ACCENT,
        font=(app._mono_font, 8, "bold"),
    )
    app._directions_text.tag_configure(
        "node",
        foreground=Palette.TEXT,
        font=(app._font, 10, "bold"),
        spacing1=5,
    )
    app._directions_text.tag_configure(
        "node_start",
        foreground=Palette.GREEN,
        font=(app._font, 10, "bold"),
        spacing1=5,
    )
    app._directions_text.tag_configure(
        "node_end",
        foreground=Palette.CORAL,
        font=(app._font, 10, "bold"),
        spacing1=5,
    )
    app._directions_text.tag_configure(
        "leg",
        foreground=Palette.SUBTLE,
        font=(app._font, 8),
        lmargin1=20,
        lmargin2=20,
        spacing3=1,
    )
    app._directions_text.tag_configure(
        "micro_start",
        foreground=Palette.GREEN,
        font=(app._font, 7, "bold"),
    )
    app._directions_text.tag_configure(
        "micro_end",
        foreground=Palette.CORAL,
        font=(app._font, 7, "bold"),
    )
    app._directions_text.tag_configure(
        "note",
        foreground=Palette.SUBTLE,
        font=(app._font, 8, "italic"),
        spacing1=9,
        justify="left",
    )
    app._directions_text.tag_configure(
        "placeholder",
        foreground=Palette.SUBTLE,
        font=(app._font, 9),
        justify="center",
        spacing1=24,
    )
    app._directions_text.configure(state="disabled")
    return card


def _build_diagnostics_card(app: CampusNavigationApp, parent: tk.Frame) -> tk.Frame:
    card, inner = new_card(parent)
    section_heading(inner, "Search diagnostics", app._font).pack(fill="x")

    grid = tk.Frame(inner, bg=Palette.CARD)
    grid.pack(fill="x", pady=(8, 7))
    for column in range(2):
        grid.grid_columnconfigure(column, weight=1)

    app._stat_values: dict[str, tk.Label] = {}
    stat_specs = [
        ("expanded", "NODES EXPANDED"),
        ("frontier", "FRONTIER PEAK"),
        ("time", "SEARCH TIME"),
        ("stops", "STOPS"),
    ]
    for index, (key, caption) in enumerate(stat_specs):
        row = index // 2
        column = index % 2
        tile = tk.Frame(
            grid,
            bg=Palette.CARD_ALT,
            highlightbackground=Palette.BORDER,
            highlightthickness=1,
        )
        tile.grid(
            row=row,
            column=column,
            sticky="ew",
            padx=(0, 3) if column == 0 else (3, 0),
            pady=(0, 5) if row == 0 else 0,
        )
        value = tk.Label(
            tile,
            text="—",
            bg=Palette.CARD_ALT,
            fg=Palette.TEXT,
            font=(app._display_font, 13, "bold"),
            anchor="w",
        )
        value.pack(fill="x", padx=9, pady=(5, 0))
        tk.Label(
            tile,
            text=caption,
            bg=Palette.CARD_ALT,
            fg=Palette.SUBTLE,
            font=(app._font, 7, "bold"),
            anchor="w",
        ).pack(fill="x", padx=9, pady=(0, 5))
        app._stat_values[key] = value

    compare_button = make_button(
        inner,
        "Compare all algorithms  ↗",
        app.open_comparison,
        font=(app._font, 9, "bold"),
    )
    compare_button.pack(fill="x")
    return card


def update_summary(app: CampusNavigationApp, result: SearchResult) -> None:
    if not result.found:
        show_empty_route(app, "No route is available between these locations.")
        return

    start = app._id_to_node[result.start]
    destination = app._id_to_node[result.goal]
    app._cost_value_label.configure(text=f"{result.total_cost:,.0f}")
    app._cost_unit_label.configure(text="m")
    app._route_label.configure(text=f"{start.name}  →  {destination.name}")
    app._stops_chip.configure(text=pluralise(result.path_length, "stop"))
    badge_bg, badge_fg = ALGORITHM_INFO[result.algorithm][2]
    app._summary_algo_badge.configure(
        text=result.algorithm,
        bg=badge_bg,
        fg=badge_fg,
    )

    if result.path_length == 0:
        app._cost_caption_label.configure(text="START AND DESTINATION MATCH")
        app._quality_chip.configure(
            text="ZERO DISTANCE",
            bg=Palette.CARD_ALT,
            fg=Palette.GREEN,
        )
        return

    if result.algorithm == "BFS":
        app._cost_caption_label.configure(text="ROUTE DISTANCE  ·  BFS MINIMISES STOPS")
        app._quality_chip.configure(
            text="FEWEST STOPS",
            bg=ALGORITHM_INFO["BFS"][2][0],
            fg=ALGORITHM_INFO["BFS"][2][1],
        )
    elif result.algorithm == "UCS":
        app._cost_caption_label.configure(text="SHORTEST WALKING DISTANCE")
        app._quality_chip.configure(
            text="DISTANCE OPTIMAL",
            bg=ALGORITHM_INFO["UCS"][2][0],
            fg=ALGORITHM_INFO["UCS"][2][1],
        )
    else:
        app._cost_caption_label.configure(text="SHORTEST WALKING DISTANCE")
        app._quality_chip.configure(
            text="OPTIMAL + GUIDED",
            bg=ALGORITHM_INFO["A*"][2][0],
            fg=ALGORITHM_INFO["A*"][2][1],
        )


def show_empty_route(app: CampusNavigationApp, message: str) -> None:
    app._cost_value_label.configure(text="—")
    app._cost_unit_label.configure(text="m")
    app._cost_caption_label.configure(text="ROUTE DISTANCE")
    app._route_label.configure(
        text=f"{app._start_var.get()}  →  {app._destination_var.get()}"
    )
    app._stops_chip.configure(text="—")
    app._quality_chip.configure(text="NO ROUTE", bg=Palette.CARD_ALT, fg=Palette.MUTED)
    app._directions_meta_label.configure(text="")
    set_directions_placeholder(app, message)
    for value in app._stat_values.values():
        value.configure(text="—")


def set_directions_placeholder(app: CampusNavigationApp, message: str) -> None:
    app._directions_text.configure(state="normal")
    app._directions_text.delete("1.0", "end")
    app._directions_text.insert("end", message, "placeholder")
    app._directions_text.configure(state="disabled")


def update_directions(app: CampusNavigationApp, result: SearchResult) -> None:
    if not result.found:
        app._directions_meta_label.configure(text="No route")
        set_directions_placeholder(app, "No route could be found for this journey.")
        return

    app._directions_meta_label.configure(
        text=(
            f"{pluralise(len(result.path_ids), 'location')} · "
            f"{pluralise(result.path_length, 'leg')}"
        )
    )
    app._directions_text.configure(state="normal")
    app._directions_text.delete("1.0", "end")

    last_index = len(result.path_ids) - 1
    for index, node_id in enumerate(result.path_ids):
        node = app._id_to_node[node_id]
        if last_index == 0:
            node_tag = "node_start"
            marker_tag = "micro_start"
            marker = "START · DESTINATION"
        elif index == 0:
            node_tag = "node_start"
            marker_tag = "micro_start"
            marker = "START"
        elif index == last_index:
            node_tag = "node_end"
            marker_tag = "micro_end"
            marker = "DESTINATION"
        else:
            node_tag = "node"
            marker_tag = ""
            marker = ""

        app._directions_text.insert("end", f"{index + 1:02d}  ", "index")
        app._directions_text.insert("end", node.name, node_tag)
        if marker:
            app._directions_text.insert("end", f"   {marker}", marker_tag)
        app._directions_text.insert("end", "\n")

        if index < last_index:
            next_node = result.path_ids[index + 1]
            distance = app.graph.edge_between(node_id, next_node)
            if distance is not None:
                app._directions_text.insert(
                    "end", f"      │  {distance:,.0f} m walk\n", "leg"
                )

    if result.path_length == 0:
        note = "Start and destination are the same location, so no walking is required."
    elif result.algorithm == "BFS":
        note = "BFS minimises the number of stops. Compare with UCS or A* for the shortest walk."
    elif result.algorithm == "UCS":
        note = "UCS guarantees the shortest walking distance for this campus network."
    else:
        note = "A* guarantees the shortest walk and uses straight-line distance as its heuristic."
    app._directions_text.insert("end", note, "note")

    app._directions_text.configure(state="disabled")
    app._directions_text.see("1.0")


def update_diagnostics(app: CampusNavigationApp, result: SearchResult) -> None:
    time_text = (
        f"{result.execution_time_ms:.3f} ms"
        if result.execution_time_ms >= 0.001
        else "<0.001 ms"
    )
    app._stat_values["expanded"].configure(text=str(result.explored_nodes))
    app._stat_values["frontier"].configure(text=str(result.frontier_peak))
    app._stat_values["time"].configure(text=time_text)
    app._stat_values["stops"].configure(
        text=str(result.path_length) if result.found else "—"
    )
