"""Interactive Matplotlib map embedded in a Tkinter frame.

The view owns rendering and pointer interaction only.  It never runs a search
or edits application state; clicks are reported through ``on_node_click`` so the
application shell stays the single source of truth.
"""

from __future__ import annotations

import math
import tkinter as tk
from collections.abc import Callable, Sequence

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.patheffects import withStroke
from core.campus import CampusGraph, CampusNode
from core.search_algorithms import SearchResult
from ui.design import (
    CATEGORY_META,
    LABEL_OFFSETS,
    MAP_GRID_MAX,
    MAP_GRID_MIN,
    MAP_METRES_PER_UNIT,
    NODE_DIM,
    Palette,
    WALKWAY_INACTIVE,
)

NodeClickHandler = Callable[[CampusNode, int], None]


class CampusMapView(tk.Frame):
    """Rendered campus map with hover, pan, zoom and node-click support."""

    def __init__(
        self, master: "tk.Misc", graph: "CampusGraph", on_node_click: "NodeClickHandler"
    ) -> "None":
        super().__init__(master, bg=Palette.MAP_BG)
        self._graph = graph
        self._id_to_node = {node.node_id: node for node in graph.nodes}
        self._on_node_click = on_node_click
        self._result = None
        self._start_id = None
        self._goal_id = None
        self._show_explored = True
        self._show_weights = False
        self._replay_ids = None
        self._replay_show_route = False
        self._map_ready = False
        self._hover_node = None
        self._hover_marker = None
        self._hover_annotation = None
        self._pan_active = False
        self._pan_start_px = (0, 0)
        self._pan_start_xlim = MAP_GRID_MIN, MAP_GRID_MAX
        self._pan_start_ylim = MAP_GRID_MIN, MAP_GRID_MAX
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.figure = Figure(figsize=(7.2, 6.6), dpi=100, facecolor=Palette.MAP_BG)
        self.figure.subplots_adjust(left=0.012, right=0.988, bottom=0.012, top=0.988)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor(Palette.MAP_BG)
        self.ax.set_xlim(MAP_GRID_MIN, MAP_GRID_MAX)
        self.ax.set_ylim(MAP_GRID_MIN, MAP_GRID_MAX)
        self.ax.set_aspect("equal", adjustable="box")
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        for spine in self.ax.spines.values():
            spine.set_visible(False)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self.canvas.mpl_connect("motion_notify_event", self._on_map_motion)
        self.canvas.mpl_connect("button_press_event", self._on_map_click)
        self.canvas.mpl_connect("button_release_event", self._on_map_release)
        self.canvas.mpl_connect("scroll_event", self._on_map_scroll)
        self.canvas.get_tk_widget().bind("<Leave>", (lambda _event: self.clear_hover()))
        self.render()

    def set_result(self, result: "SearchResult | None") -> "None":
        """Store the result whose explored set and route should be drawn."""

        self._result = result

    def set_endpoints(self, start_id: "str | None", goal_id: "str | None") -> "None":
        """Store the endpoint identifiers highlighted with S/D rings."""

        self._start_id = start_id
        self._goal_id = goal_id

    def set_show_explored(self, enabled: "bool") -> "None":
        """Show or hide the expanded-node overlay."""

        self._show_explored = enabled

    def set_show_weights(self, enabled: "bool") -> "None":
        """Show or hide walkway distance labels."""

        self._show_weights = enabled

    def set_replay_state(
        self, explored_ids: "Sequence[str] | None", show_route: "bool" = False
    ) -> "None":
        """Override the explored overlay while a search replay is running.

        ``None`` restores normal rendering from the current search result.
        """

        self._replay_ids = None if explored_ids is None else list(explored_ids)
        self._replay_show_route = show_route

    def clear_replay_state(self) -> "None":
        """Return the map overlay to the normal completed-result view."""

        self._replay_ids = None
        self._replay_show_route = False

    def reset_view(self) -> "None":
        """Restore the full-campus viewport."""

        self.ax.set_xlim(MAP_GRID_MIN, MAP_GRID_MAX)
        self.ax.set_ylim(MAP_GRID_MIN, MAP_GRID_MAX)
        self.canvas.draw_idle()

    def render(self) -> "None":
        """Redraw the complete campus visualisation."""

        if self._map_ready:
            saved_xlim = self.ax.get_xlim()
            saved_ylim = self.ax.get_ylim()
        else:
            saved_xlim = MAP_GRID_MIN, MAP_GRID_MAX
            saved_ylim = MAP_GRID_MIN, MAP_GRID_MAX
        self.ax.clear()
        self.ax.set_facecolor(Palette.MAP_BG)
        self.ax.set_aspect("equal", adjustable="box")
        self.ax.set_xticks([])
        self.ax.set_yticks([])
        for spine in self.ax.spines.values():
            spine.set_visible(False)
        self._draw_campus_backdrop()
        self._draw_walkways()
        self._draw_search_overlay()
        self._draw_nodes()
        self._draw_ornaments()
        self._create_hover_artists()
        self.ax.set_xlim(*saved_xlim)
        self.ax.set_ylim(*saved_ylim)
        self._map_ready = True
        self.canvas.draw_idle()

    def _map_xy(self, node: "CampusNode") -> "tuple[float, float]":
        """Convert a node's coordinates to the compact drawing grid.

        The graph may store coordinates in metres (the default) or in a scaled
        plan grid.  Multiplying by ``metres_per_unit`` normalises either case
        before the GUI applies its own metres-to-grid factor.
        """

        scale = self._graph.metres_per_unit / MAP_METRES_PER_UNIT
        return node.x * scale, node.y * scale

    def _draw_campus_backdrop(self) -> "None":
        """Draw soft campus greens behind the walkway network."""
        self.ax.add_patch(
            FancyBboxPatch(
                (2, 3),
                98,
                98,
                boxstyle="round,pad=0,rounding_size=3.2",
                facecolor=Palette.MAP_LAND,
                edgecolor=Palette.MAP_EDGE,
                linewidth=1.0,
                zorder=0,
            )
        )
        zones = (
            (Ellipse, (48, 47), 34, 24, Palette.MAP_GREEN, Palette.MAP_GREEN_EDGE, 0.9),
            (
                Rectangle,
                (6.5, 72),
                33,
                26,
                Palette.MAP_BLUE,
                Palette.MAP_BLUE_EDGE,
                1.0,
            ),
            (
                Ellipse,
                (82, 88),
                27,
                16,
                Palette.MAP_PURPLE,
                Palette.MAP_PURPLE_EDGE,
                0.9,
            ),
            (Ellipse, (47, 82), 24, 10, Palette.MAP_QUAD, Palette.MAP_QUAD_EDGE, 0.75),
        )
        for shape, position, width, height, fill, edge, alpha in zones:
            self.ax.add_patch(
                shape(
                    position,
                    width,
                    height,
                    facecolor=fill,
                    edgecolor=edge,
                    linewidth=0.8,
                    alpha=alpha,
                    zorder=0.2,
                )
            )
        for x, y, name, colour in (
            (48, 38.8, "CENTRAL GREEN", Palette.MAP_GREEN_TEXT),
            (22.5, 74.1, "SPORTS GROUNDS", Palette.MAP_BLUE_TEXT),
            (82, 80.7, "RESIDENCE GARDENS", Palette.MAP_PURPLE_TEXT),
            (47, 82, "NORTH QUAD", Palette.MAP_GREEN_TEXT),
        ):
            self.ax.text(
                x,
                y,
                name,
                ha="center",
                va="center",
                fontsize=5.2,
                color=colour,
                fontweight="bold",
                zorder=0.3,
            )

    def _draw_walkways(self) -> "None":
        """Draw walkways muted unless they belong to the active route."""

        result = self._result
        show_route = False
        if result is not None:
            show_route = (
                self._replay_show_route if self._replay_ids is not None else True
            )
        route_keys = set()
        if show_route:
            if result is not None:
                if result.found and len(result.path_ids) > 1:
                    for source_id, target_id in zip(
                        result.path_ids, result.path_ids[1:]
                    ):
                        route_keys.add(frozenset((source_id, target_id)))
        for edge in self._graph.edges:
            first = self._id_to_node[edge.source]
            second = self._id_to_node[edge.target]
            first_x, first_y = self._map_xy(first)
            second_x, second_y = self._map_xy(second)
            xs = first_x, second_x
            ys = first_y, second_y
            if edge.is_blocked:
                self.ax.plot(
                    xs,
                    ys,
                    color=Palette.MAP_CLOSED,
                    linewidth=4.6,
                    solid_capstyle="round",
                    zorder=1.8,
                )
                self.ax.plot(
                    xs,
                    ys,
                    color=Palette.CORAL,
                    linewidth=1.7,
                    linestyle=(0, (3.2, 2.2)),
                    solid_capstyle="round",
                    zorder=1.9,
                )
                mid_x = (first_x + second_x) / 2
                mid_y = (first_y + second_y) / 2
                self.ax.scatter(
                    [mid_x],
                    [mid_y],
                    marker="x",
                    s=30,
                    color=Palette.CORAL,
                    linewidths=1.4,
                    zorder=4.4,
                )
                self.ax.annotate(
                    "BLOCKED",
                    xy=(mid_x, mid_y),
                    xytext=(0, 5),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=4.9,
                    fontweight="bold",
                    color=Palette.CORAL,
                    zorder=4.5,
                    bbox={
                        "boxstyle": "round,pad=0.16",
                        "facecolor": Palette.MAP_LAND,
                        "edgecolor": "none",
                        "alpha": 0.9,
                    },
                )
                continue
            if edge.key in route_keys:
                self.ax.plot(
                    xs,
                    ys,
                    color=Palette.ACCENT,
                    linewidth=3.0,
                    alpha=0.14,
                    solid_capstyle="round",
                    zorder=3.0,
                )
                self.ax.plot(
                    xs,
                    ys,
                    color=Palette.ACCENT,
                    linewidth=2.8,
                    solid_capstyle="round",
                    zorder=3.1,
                )
            else:
                self.ax.plot(
                    xs,
                    ys,
                    color=WALKWAY_INACTIVE,
                    linewidth=1.0,
                    solid_capstyle="round",
                    zorder=1.8,
                )
            if not self._show_weights:
                continue
            self.ax.annotate(
                f"{edge.distance:.0f}",
                xy=((first_x + second_x) / 2, (first_y + second_y) / 2),
                ha="center",
                va="center",
                fontsize=5.1,
                color=Palette.ACCENT if edge.key in route_keys else Palette.MUTED,
                zorder=2.2,
                bbox={
                    "boxstyle": "round,pad=0.16",
                    "facecolor": Palette.MAP_LAND,
                    "edgecolor": "none",
                    "alpha": 0.82,
                },
            )
            continue

    def _draw_search_overlay(self) -> "None":
        """Draw explored nodes and the active route above the walkway network."""

        result = self._result
        if result is None:
            return
        if self._replay_ids is not None:
            explored_ids = self._replay_ids
            show_route = self._replay_show_route
        else:
            explored_ids = list(result.explored_ids) if self._show_explored else []
            show_route = True
        if explored_ids:
            points = [
                self._map_xy(self._id_to_node[node_id]) for node_id in explored_ids
            ]
            xs = [point[0] for point in points]
            ys = [point[1] for point in points]
            self.ax.scatter(
                xs,
                ys,
                s=118,
                facecolors="none",
                edgecolors=Palette.AMBER,
                linewidths=0.9,
                alpha=0.58,
                zorder=2.7,
            )
            self.ax.scatter(
                xs,
                ys,
                s=11,
                facecolors=Palette.AMBER,
                edgecolors="none",
                alpha=0.45,
                zorder=2.8,
            )
        if not show_route or not result.found or len(result.path_ids) < 2:
            return None
        route_points = [
            self._map_xy(self._id_to_node[node_id]) for node_id in result.path_ids
        ]
        xs = [point[0] for point in route_points]
        ys = [point[1] for point in route_points]
        self.ax.plot(
            xs,
            ys,
            color=Palette.ACCENT,
            linewidth=11.0,
            alpha=0.14,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3.0,
        )
        self.ax.plot(
            xs,
            ys,
            color=Palette.ACCENT,
            linewidth=2.8,
            alpha=0.98,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3.1,
        )
        for first, second in zip(route_points, route_points[1:]):
            arrow = FancyArrowPatch(
                first,
                second,
                arrowstyle="-|>",
                mutation_scale=11,
                color=Palette.ACCENT,
                linewidth=1.6,
                shrinkA=8,
                shrinkB=9,
                zorder=3.2,
            )
            self.ax.add_patch(arrow)

    def _draw_nodes(self) -> "None":
        """Draw campus locations, labels, endpoint rings and hover target."""

        emphasised = set()
        result = self._result
        if result is not None:
            if self._replay_ids is not None:
                emphasised = set(self._replay_ids)
            else:
                emphasised = set(result.explored_ids) if self._show_explored else set()
                if result.found and len(result.path_ids) > 1:
                    emphasised |= set(result.path_ids)
        for node in self._graph.nodes:
            colour = CATEGORY_META[node.category][1]
            if node.node_id not in emphasised:
                colour = NODE_DIM
            x, y = self._map_xy(node)
            self.ax.scatter(
                [x],
                [y],
                s=102,
                facecolors=colour,
                edgecolors=Palette.MAP_BG,
                linewidths=1.3,
                zorder=5,
            )
        for node in self._graph.nodes:
            offset_x, offset_y, horizontal, vertical = LABEL_OFFSETS.get(
                node.node_id, (0, 7, "center", "bottom")
            )
            self.ax.annotate(
                node.name,
                xy=self._map_xy(node),
                xytext=(offset_x, offset_y),
                textcoords="offset points",
                ha=horizontal,
                va=vertical,
                fontsize=8.0,
                color=Palette.TEXT,
                zorder=6,
                annotation_clip=False,
                path_effects=[withStroke(linewidth=2.8, foreground=Palette.MAP_BG)],
            )
        endpoint_markers = []
        if self._start_id is not None:
            endpoint_markers.append(
                (self._id_to_node[self._start_id], "S", Palette.GREEN)
            )
        if self._goal_id is not None and self._goal_id != self._start_id:
            endpoint_markers.append(
                (self._id_to_node[self._goal_id], "D", Palette.CORAL)
            )
        for node, letter, colour in endpoint_markers:
            x, y = self._map_xy(node)
            self.ax.scatter(
                [x],
                [y],
                s=520,
                facecolors="none",
                edgecolors=colour,
                linewidths=1.2,
                alpha=0.34,
                zorder=7,
            )
            self.ax.scatter(
                [x],
                [y],
                s=360,
                facecolors="none",
                edgecolors=colour,
                linewidths=2.4,
                zorder=7.1,
            )
            self.ax.text(
                x,
                y,
                letter,
                ha="center",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=colour,
                zorder=7.2,
                path_effects=[withStroke(linewidth=2.2, foreground=Palette.MAP_BG)],
            )

    def _draw_ornaments(self) -> "None":
        """Draw the compass, scale bar and small endpoint key."""

        self.ax.annotate(
            "",
            xy=(99, 98.7),
            xytext=(99, 94.7),
            arrowprops={
                "arrowstyle": "-|>",
                "color": Palette.SUBTLE,
                "linewidth": 1.0,
                "mutation_scale": 8,
            },
            zorder=2,
        )
        self.ax.text(
            99,
            100.1,
            "N",
            ha="center",
            va="bottom",
            fontsize=6.2,
            color=Palette.MUTED,
            fontweight="bold",
            zorder=2,
        )
        x_start = 5.2
        y = 6.3
        x_end = x_start + 100.0 / MAP_METRES_PER_UNIT
        self.ax.plot(
            [x_start, x_end],
            [y, y],
            color=Palette.MUTED,
            linewidth=1.4,
            solid_capstyle="butt",
            zorder=2,
        )
        for x in x_start, x_end:
            self.ax.plot(
                [x, x],
                [y - 0.55, y + 0.55],
                color=Palette.MUTED,
                linewidth=1.1,
                zorder=2,
            )
        self.ax.text(
            (x_start + x_end) / 2,
            y + 1.0,
            "100 m",
            ha="center",
            va="bottom",
            fontsize=5.3,
            color=Palette.MUTED,
            zorder=2,
        )
        self.ax.text(
            99,
            6.1,
            "S  start   ·   D  destination",
            ha="right",
            va="center",
            fontsize=5.5,
            color=Palette.SUBTLE,
            zorder=2,
        )

    def _create_hover_artists(self) -> "None":
        self._hover_marker = self.ax.scatter(
            [],
            [],
            s=180,
            facecolors="none",
            edgecolors=Palette.CARD,
            linewidths=1.2,
            zorder=9,
        )
        self._hover_marker.set_visible(False)
        self._hover_annotation = self.ax.annotate(
            "",
            xy=(0, 0),
            xytext=(11, 12),
            textcoords="offset points",
            fontsize=8.0,
            color=Palette.TEXT,
            zorder=10,
            annotation_clip=False,
            bbox={
                "boxstyle": "round,pad=0.45",
                "facecolor": Palette.CARD_ALT,
                "edgecolor": Palette.BORDER,
                "linewidth": 0.8,
                "alpha": 0.98,
            },
        )
        self._hover_annotation.set_visible(False)
        self._hover_node = None

    def _nearest_node(self, event: "object") -> "CampusNode | None":
        """Return the campus node under a Matplotlib mouse event, if any."""

        if getattr(event, "inaxes", None) is not self.ax:
            return
        x = getattr(event, "xdata", None)
        y = getattr(event, "ydata", None)
        if x is None or y is None:
            return None
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        tolerance = max(
            0.75, min(3.0, max(xlim[1] - xlim[0], ylim[1] - ylim[0]) * 0.022)
        )
        tolerance_squared = tolerance * tolerance
        nearest = None
        nearest_distance = math.inf
        for node in self._graph.nodes:
            node_x, node_y = self._map_xy(node)
            distance_squared = (node_x - x) ** 2 + (node_y - y) ** 2
            if (
                distance_squared <= tolerance_squared
                and distance_squared < nearest_distance
            ):
                nearest = node
                nearest_distance = distance_squared
        return nearest

    def _on_map_motion(self, event: "object") -> "None":
        if self._pan_active:
            self._pan_map(event)
            return
        node = self._nearest_node(event)
        if node is self._hover_node:
            return
        self._hover_node = node
        if node is None:
            self._hide_hover_artists()
            return
        if self._hover_marker is None or self._hover_annotation is None:
            return None
        node_x, node_y = self._map_xy(node)
        self._hover_marker.set_offsets([[node_x, node_y]])
        self._hover_marker.set_visible(True)
        category = CATEGORY_META.get(
            node.category, (node.category.title(), Palette.MUTED)
        )[0]
        self._hover_annotation.xy = node_x, node_y
        self._hover_annotation.set_text(f"{node.name}\n{category}")
        self._hover_annotation.set_visible(True)
        self.canvas.get_tk_widget().configure(cursor="hand2")
        self.canvas.draw_idle()

    def _hide_hover_artists(self) -> "None":
        if self._hover_marker is not None:
            self._hover_marker.set_visible(False)
        if self._hover_annotation is not None:
            self._hover_annotation.set_visible(False)
        self.canvas.get_tk_widget().configure(cursor="")
        self.canvas.draw_idle()

    def clear_hover(self) -> "None":
        """Hide the hover highlight and restore the default cursor."""

        was_visible = self._hover_node is not None
        if self._hover_marker is not None and self._hover_marker.get_visible():
            was_visible = True
        self._hover_node = None
        if not was_visible:
            return
        self._hide_hover_artists()

    def _on_map_click(self, event: "object") -> "None":
        button = getattr(event, "button", None)
        if button == 2:
            self._start_pan(event)
            return
        node = self._nearest_node(event)
        if node is None:
            if button == 1:
                self._start_pan(event)
            return
        if button in (1, 3):
            self._on_node_click(node, button)

    def _on_map_release(self, _event: "object") -> "None":
        if not self._pan_active:
            return
        self._pan_active = False
        self.canvas.get_tk_widget().configure(cursor="")
        self.clear_hover()

    def _start_pan(self, event: "object") -> "None":
        if getattr(event, "inaxes", None) is not self.ax:
            return
        if getattr(event, "x", None) is None or getattr(event, "y", None) is None:
            return None
        self._pan_active = True
        self._pan_start_px = float(event.x), float(event.y)
        self._pan_start_xlim = self.ax.get_xlim()
        self._pan_start_ylim = self.ax.get_ylim()
        self.clear_hover()
        self.canvas.get_tk_widget().configure(cursor="fleur")

    def _pan_map(self, event: "object") -> "None":
        x_pixel = getattr(event, "x", None)
        y_pixel = getattr(event, "y", None)
        if x_pixel is None or y_pixel is None:
            return None
        bbox = self.ax.bbox
        if bbox.width <= 0 or bbox.height <= 0:
            return None
        start_x, start_y = self._pan_start_px
        start_xlim = self._pan_start_xlim
        start_ylim = self._pan_start_ylim
        dx = float(x_pixel) - start_x
        dy = float(y_pixel) - start_y
        x_per_pixel = (start_xlim[1] - start_xlim[0]) / bbox.width
        y_per_pixel = (start_ylim[1] - start_ylim[0]) / bbox.height
        new_xlim = start_xlim[0] - dx * x_per_pixel, start_xlim[1] - dx * x_per_pixel
        new_ylim = start_ylim[0] - dy * y_per_pixel, start_ylim[1] - dy * y_per_pixel
        self.ax.set_xlim(self._clamp_view(new_xlim, MAP_GRID_MIN, MAP_GRID_MAX))
        self.ax.set_ylim(self._clamp_view(new_ylim, MAP_GRID_MIN, MAP_GRID_MAX))
        self.canvas.draw_idle()

    @staticmethod
    def _clamp_view(
        limits: "tuple[float, float]", lower: "float", upper: "float"
    ) -> "tuple[float, float]":
        """Keep a panning viewport inside the campus bounds."""

        start, end = limits
        span = end - start
        full_span = upper - lower
        if span >= full_span:
            return lower, upper
        if start < lower:
            end += lower - start
            start = lower
        if end > upper:
            start -= end - upper
            end = upper
        return start, end

    def _on_map_scroll(self, event: "object") -> "None":
        if getattr(event, "inaxes", None) is not self.ax:
            return
        button = getattr(event, "button", None)
        if button not in ("up", "down"):
            return
        x = getattr(event, "xdata", None)
        y = getattr(event, "ydata", None)
        if x is None or y is None:
            return None
        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        factor = 0.82 if button == "up" else 1.22
        full_span = MAP_GRID_MAX - MAP_GRID_MIN
        current_x_span = xlim[1] - xlim[0]
        new_x_span = current_x_span * factor
        if new_x_span < 18:
            return
        if new_x_span >= full_span:
            if abs(current_x_span - full_span) < 1e-6:
                return
            self.ax.set_xlim(MAP_GRID_MIN, MAP_GRID_MAX)
            self.ax.set_ylim(MAP_GRID_MIN, MAP_GRID_MAX)
            self.canvas.draw_idle()
            return
        new_xlim = x - (x - xlim[0]) * factor, x + (xlim[1] - x) * factor
        new_ylim = y - (y - ylim[0]) * factor, y + (ylim[1] - y) * factor
        self.ax.set_xlim(self._clamp_view(new_xlim, MAP_GRID_MIN, MAP_GRID_MAX))
        self.ax.set_ylim(self._clamp_view(new_ylim, MAP_GRID_MIN, MAP_GRID_MAX))
        self.canvas.draw_idle()
