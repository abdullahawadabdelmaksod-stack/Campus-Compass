"""Left sidebar: route planner, search strategy and road closures."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING

from core.campus import CampusEdge
from core.search_algorithms import ALGORITHM_NAMES
from ui.design import (
    ALGORITHM_INFO,
    DEFAULT_ALGORITHM,
    DEFAULT_DESTINATION_NAME,
    DEFAULT_START_NAME,
    AlgorithmSelector,
    Palette,
    ToggleRow,
    field_label,
    make_button,
    new_card,
    pluralise,
    section_heading,
)

if TYPE_CHECKING:
    from ui.app import CampusNavigationApp


def build_left_sidebar(app: "CampusNavigationApp", parent: "tk.Frame") -> "None":
    route_card = _build_route_card(app, parent)
    route_card.pack(fill="x", pady=(0, 7))
    settings_card = _build_settings_card(app, parent)
    settings_card.pack(fill="x", pady=(0, 7))
    closure_card = _build_road_closure_card(app, parent)
    closure_card.pack(fill="x")


def _build_route_card(app: "CampusNavigationApp", parent: "tk.Frame") -> "tk.Frame":
    card, inner = new_card(parent)
    section_heading(inner, "Route planner", app._font).pack(fill="x")
    field_label(inner, "Start location", app._font, Palette.GREEN).pack(
        fill="x", pady=(10, 3)
    )
    app._start_combo = ttk.Combobox(
        inner,
        textvariable=app._start_var,
        values=app._location_names,
        state="readonly",
        style="Campus.TCombobox",
        font=(app._font, 10),
    )
    app._start_combo.pack(fill="x")
    app._start_combo.bind(
        "<<ComboboxSelected>>", (lambda event: on_location_changed(app, event))
    )
    field_label(inner, "Destination", app._font, Palette.CORAL).pack(
        fill="x", pady=(9, 3)
    )
    app._destination_combo = ttk.Combobox(
        inner,
        textvariable=app._destination_var,
        values=app._location_names,
        state="readonly",
        style="Campus.TCombobox",
        font=(app._font, 10),
    )
    app._destination_combo.pack(fill="x")
    app._destination_combo.bind(
        "<<ComboboxSelected>>", (lambda event: on_location_changed(app, event))
    )
    swap_button = make_button(
        inner,
        "⇅   Swap locations",
        (lambda: swap_locations(app)),
        font=(app._font, 9, "bold"),
        fg=Palette.MUTED,
        active_fg=Palette.TEXT,
        pady=5,
    )
    swap_button.pack(fill="x", pady=(9, 0))
    return card


def _build_settings_card(app: "CampusNavigationApp", parent: "tk.Frame") -> "tk.Frame":
    card, inner = new_card(parent)
    section_heading(inner, "Search strategy", app._font).pack(fill="x")
    app._algorithm_selector = AlgorithmSelector(
        inner,
        font_family=app._font,
        command=(lambda algorithm: on_algorithm_selected(app, algorithm)),
        initial=app._algorithm,
    )
    app._algorithm_selector.pack(fill="x", pady=(9, 7))
    app._algorithm_description = tk.Label(
        inner,
        text="",
        bg=Palette.CARD,
        fg=Palette.MUTED,
        font=(app._font, 8),
        justify="left",
        anchor="nw",
        wraplength=258,
        height=2,
    )
    app._algorithm_description.pack(fill="x")
    toggles = tk.Frame(inner, bg=Palette.CARD)
    toggles.pack(fill="x", pady=(7, 7))
    ToggleRow(
        toggles,
        "Show explored nodes",
        app._show_explored_var,
        (lambda: on_visual_option_changed(app)),
        app._font,
    ).pack(fill="x", pady=(0, 4))
    ToggleRow(
        toggles,
        "Show walkway distances",
        app._show_weights_var,
        (lambda: on_visual_option_changed(app)),
        app._font,
    ).pack(fill="x", pady=(0, 4))
    ToggleRow(
        toggles,
        "Step-free routes only",
        app._step_free_only_var,
        (lambda: on_step_free_changed(app)),
        app._font,
    ).pack(fill="x")
    find_button = make_button(
        inner,
        "Show route   →",
        app.find_route,
        font=(app._font, 10, "bold"),
        bg=Palette.ACCENT,
        fg=Palette.CARD,
        active_bg=Palette.ACCENT_HOVER,
        active_fg=Palette.CARD,
        bordered=False,
        pady=9,
    )
    find_button.pack(fill="x")
    animate_button = make_button(
        inner,
        "▶   Animate search",
        (lambda: app.find_route(animate=True)),
        font=(app._font, 9, "bold"),
        pady=7,
    )
    animate_button.pack(fill="x", pady=(6, 0))
    return card


def _build_road_closure_card(
    app: "CampusNavigationApp", parent: "tk.Frame"
) -> "tk.Frame":
    card, inner = new_card(parent)
    section_heading(inner, "Road closures", app._font).pack(fill="x")
    tk.Label(
        inner,
        text="Choose a walkway to close it or bring it back.",
        bg=Palette.CARD,
        fg=Palette.SUBTLE,
        font=(app._font, 8),
        anchor="w",
        justify="left",
        wraplength=258,
    ).pack(fill="x", pady=(6, 4))
    app._edge_combo = ttk.Combobox(
        inner,
        textvariable=app._edge_var,
        values=app._edge_labels,
        state="readonly",
        style="Campus.TCombobox",
        font=(app._font, 8),
        height=12,
    )
    app._edge_combo.pack(fill="x")
    app._edge_combo.bind(
        "<<ComboboxSelected>>", (lambda _event: update_closure_ui(app))
    )
    if app._edge_labels:
        preferred = app._edge_key_to_label.get(
            frozenset(("main_gate", "security_office")), app._edge_labels[0]
        )
        app._edge_var.set(preferred)
    app._block_button = make_button(
        inner,
        "Block selected path",
        (lambda: toggle_selected_edge(app)),
        font=(app._font, 9, "bold"),
    )
    app._block_button.pack(fill="x", pady=(7, 0))
    app._closure_status_label = tk.Label(
        inner,
        text="0 blocked walkways",
        bg=Palette.CARD,
        fg=Palette.SUBTLE,
        font=(app._font, 8),
        anchor="w",
    )
    app._closure_status_label.pack(fill="x", pady=(4, 0))
    update_closure_ui(app)
    return card


def selected_edge(app: "CampusNavigationApp") -> "CampusEdge | None":
    key = app._edge_label_to_key.get(app._edge_var.get())
    if key is None:
        return
    first, second = tuple(key)
    return app.graph.get_edge(first, second)


def update_closure_ui(app: "CampusNavigationApp") -> "None":
    """Synchronise the closure button and counter with the graph state."""

    if not hasattr(app, "_closure_status_label"):
        return
    blocked_count = len(app.graph.blocked_edges)
    app._closure_status_label.configure(
        text=pluralise(blocked_count, "blocked walkway"),
        fg=Palette.CORAL if blocked_count else Palette.SUBTLE,
    )
    edge = selected_edge(app)
    if edge is None:
        app._block_button.configure(text="Block selected path", state="disabled")
        return
    app._block_button.configure(
        text="Unblock selected path" if edge.is_blocked else "Block selected path",
        state="normal",
    )


def toggle_selected_edge(app: "CampusNavigationApp") -> "None":
    """Block or reopen the selected walkway and recompute the route."""

    edge = selected_edge(app)
    if edge is None:
        app._set_status("Select a walkway to block or unblock.", "warning")
        return
    edge = app.graph.toggle_edge_blocked(edge.source, edge.target)
    update_closure_ui(app)
    label = app._edge_key_to_label.get(edge.key, "walkway")
    if edge.is_blocked:
        app._set_status(f"Blocked: {label}. Route recalculated.", "warning")
    else:
        app._set_status(f"Reopened: {label}. Route recalculated.", "ok")
    app.find_route()


def on_location_changed(
    app: "CampusNavigationApp", _event: "tk.Event | None" = None
) -> "None":
    if app._start_var.get() and app._destination_var.get():
        app.find_route()


def swap_locations(app: "CampusNavigationApp") -> "None":
    start = app._start_var.get()
    destination = app._destination_var.get()
    app._start_var.set(destination)
    app._destination_var.set(start)
    app.find_route()


def on_algorithm_selected(app: "CampusNavigationApp", algorithm: "str") -> "None":
    app._algorithm = algorithm
    refresh_algorithm_ui(app)
    if app._start_var.get() and app._destination_var.get():
        app.find_route()


def set_algorithm(
    app: "CampusNavigationApp", algorithm: "str", rerun: "bool" = True
) -> "None":
    if algorithm not in ALGORITHM_NAMES:
        return
    app._algorithm_selector.set_value(algorithm, notify=False)
    app._algorithm = algorithm
    refresh_algorithm_ui(app)
    if rerun:
        app.find_route()


def refresh_algorithm_ui(app: "CampusNavigationApp") -> "None":
    full_name, description, (badge_bg, badge_fg) = ALGORITHM_INFO[app._algorithm]
    app._algorithm_description.configure(text=f"{full_name} · {description}")
    app._header_algo_label.configure(
        text=f"{app._algorithm} ACTIVE", bg=badge_bg, fg=badge_fg
    )
    app._header_algo_badge.configure(bg=badge_bg)
    app._summary_algo_badge.configure(text=app._algorithm, bg=badge_bg, fg=badge_fg)


def on_visual_option_changed(app: "CampusNavigationApp") -> "None":
    app._cancel_animation(render=False)
    app._map_view.set_show_explored(app._show_explored_var.get())
    app._map_view.set_show_weights(app._show_weights_var.get())
    app._map_view.render()


def on_step_free_changed(app: "CampusNavigationApp") -> "None":
    app.find_route()


def reset_map_state(app: "CampusNavigationApp") -> "None":
    """Reopen every walkway and restore the default route selections."""

    app._cancel_animation(render=False)
    app.graph.clear_blocked_edges()
    app._start_var.set(DEFAULT_START_NAME)
    app._destination_var.set(DEFAULT_DESTINATION_NAME)
    app._step_free_only_var.set(False)
    set_algorithm(app, DEFAULT_ALGORITHM, rerun=False)
    app._no_route_signature = None
    preferred = app._edge_key_to_label.get(
        frozenset(("main_gate", "security_office")),
        app._edge_labels[0] if app._edge_labels else "",
    )
    app._edge_var.set(preferred)
    update_closure_ui(app)
    app._map_view.reset_view()
    app.find_route()
    app._set_status("Map reset: all walkways reopened and selections restored.", "ok")
