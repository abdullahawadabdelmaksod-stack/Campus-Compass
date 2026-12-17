"""Campus graph model and default campus dataset."""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from math import hypot
from os import PathLike
from pathlib import Path
from typing import Any, Final


@dataclass(frozen=True, slots=True)
class CampusNode:
    node_id: str
    name: str
    category: str
    x: float
    y: float
    description: str = ""


@dataclass(slots=True)
class CampusEdge:
    source: str
    target: str
    distance: float
    is_blocked: bool = False
    step_free: bool = True

    @property
    def key(self) -> frozenset[str]:
        return frozenset((self.source, self.target))

    def other(self, node_id: str) -> str:
        if node_id == self.source:
            return self.target
        if node_id == self.target:
            return self.source
        raise ValueError(
            f"{node_id!r} is not an endpoint of {self.source!r}-{self.target!r}"
        )


class CampusGraph:
    def __init__(self, metres_per_unit: float = 1.0) -> None:
        if not math.isfinite(metres_per_unit) or metres_per_unit <= 0:
            raise ValueError("metres_per_unit must be a finite positive number")
        self.metres_per_unit: Final[float] = float(metres_per_unit)
        self._nodes: dict[str, CampusNode] = {}
        self._adjacency: dict[str, list[CampusEdge]] = {}
        self._edge_lookup: dict[frozenset[str], CampusEdge] = {}

    def add_node(
        self,
        node_id: str,
        name: str,
        category: str,
        x: float,
        y: float,
        description: str = "",
    ) -> CampusNode:
        node_id = node_id.strip()
        if not node_id:
            raise ValueError("node_id cannot be empty")
        if node_id in self._nodes:
            raise ValueError(f"Duplicate node id: {node_id!r}")
        x_value, y_value = float(x), float(y)
        if not math.isfinite(x_value) or not math.isfinite(y_value):
            raise ValueError(f"Coordinates for node {node_id!r} must be finite numbers")
        node = CampusNode(node_id, name, category, x_value, y_value, description)
        self._nodes[node_id] = node
        self._adjacency[node_id] = []
        return node

    def add_edge(
        self,
        source: str,
        target: str,
        distance: float | None = None,
        detour_factor: float = 1.0,
        step_free: bool = True,
    ) -> CampusEdge:
        for endpoint in (source, target):
            if endpoint not in self._nodes:
                raise ValueError(f"Unknown edge endpoint: {endpoint!r}")
        if source == target:
            raise ValueError("A walkway cannot connect a location to itself")
        if not math.isfinite(detour_factor) or detour_factor < 1.0:
            raise ValueError("detour_factor must be finite and at least 1.0")
        key = frozenset((source, target))
        if key in self._edge_lookup:
            raise ValueError(f"Duplicate walkway: {source!r}-{target!r}")

        straight_line = self.straight_line_distance(source, target)
        resolved = float(
            straight_line * detour_factor if distance is None else distance
        )
        if not math.isfinite(resolved) or resolved <= 0:
            raise ValueError("Edge distance must be a finite positive number")
        if resolved + 1e-9 < straight_line:
            raise ValueError(
                f"Edge distance {resolved:.3f} m is shorter than the "
                f"{straight_line:.3f} m straight line between {source!r} and {target!r}"
            )
        edge = CampusEdge(source, target, resolved, step_free=bool(step_free))
        self._edge_lookup[key] = edge
        self._adjacency[source].append(edge)
        self._adjacency[target].append(edge)
        return edge

    @property
    def nodes(self) -> tuple[CampusNode, ...]:
        return tuple(self._nodes.values())

    @property
    def edges(self) -> tuple[CampusEdge, ...]:
        return tuple(self._edge_lookup.values())

    @property
    def categories(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(node.category for node in self._nodes.values()))

    @property
    def blocked_edges(self) -> tuple[CampusEdge, ...]:
        return tuple(edge for edge in self._edge_lookup.values() if edge.is_blocked)

    def get_node(self, node_id: str) -> CampusNode:
        return self._nodes[node_id]

    def neighbors(
        self,
        node_id: str,
        include_blocked: bool = False,
        step_free_only: bool = False,
    ) -> tuple[tuple[str, float], ...]:
        if node_id not in self._adjacency:
            raise KeyError(f"Unknown campus node: {node_id!r}")
        return tuple(
            (edge.other(node_id), edge.distance)
            for edge in self._adjacency[node_id]
            if (include_blocked or not edge.is_blocked)
            and (not step_free_only or edge.step_free)
        )

    def get_edge(self, first: str, second: str) -> CampusEdge | None:
        return self._edge_lookup.get(frozenset((first, second)))

    def edge_between(self, first: str, second: str) -> float | None:
        edge = self.get_edge(first, second)
        return edge.distance if edge is not None else None

    def is_edge_blocked(self, first: str, second: str) -> bool:
        edge = self.get_edge(first, second)
        return bool(edge and edge.is_blocked)

    def set_edge_blocked(self, first: str, second: str, blocked: bool) -> CampusEdge:
        edge = self.get_edge(first, second)
        if edge is None:
            raise KeyError(f"No walkway between {first!r} and {second!r}")
        edge.is_blocked = bool(blocked)
        return edge

    def toggle_edge_blocked(self, first: str, second: str) -> CampusEdge:
        edge = self.get_edge(first, second)
        if edge is None:
            raise KeyError(f"No walkway between {first!r} and {second!r}")
        edge.is_blocked = not edge.is_blocked
        return edge

    def clear_blocked_edges(self) -> None:
        for edge in self._edge_lookup.values():
            edge.is_blocked = False

    def straight_line_distance(self, first: str, second: str) -> float:
        first_node, second_node = self.get_node(first), self.get_node(second)
        return (
            hypot(first_node.x - second_node.x, first_node.y - second_node.y)
            * self.metres_per_unit
        )

    def path_cost(self, path: Iterable[str]) -> float:
        nodes = tuple(path)
        total = 0.0
        for current, following in zip(nodes, nodes[1:]):
            edge = self.get_edge(current, following)
            if edge is None:
                raise ValueError(
                    f"No direct walkway between {current!r} and {following!r}"
                )
            if edge.is_blocked:
                raise ValueError(
                    f"Path traverses blocked walkway between {current!r} and {following!r}"
                )
            total += edge.distance
        return total

    def validate(self, require_open_connectivity: bool = False) -> None:
        if not self._nodes:
            raise ValueError("The campus graph is empty")
        for edge in self._edge_lookup.values():
            if edge.source not in self._nodes or edge.target not in self._nodes:
                raise ValueError(
                    f"Edge {edge.source!r}-{edge.target!r} has an unknown endpoint"
                )
            if edge.source == edge.target:
                raise ValueError(f"Edge {edge.source!r}-{edge.target!r} is a self-loop")
            if not math.isfinite(edge.distance) or edge.distance <= 0:
                raise ValueError(
                    f"Edge {edge.source!r}-{edge.target!r} has an invalid distance"
                )
            if edge.distance + 1e-9 < self.straight_line_distance(
                edge.source, edge.target
            ):
                raise ValueError(
                    f"Edge {edge.source!r}-{edge.target!r} is shorter than its Euclidean distance"
                )
        self._assert_connected(include_blocked=True)
        if require_open_connectivity:
            self._assert_connected(include_blocked=False)

    def _assert_connected(self, include_blocked: bool) -> None:
        start = next(iter(self._nodes))
        visited: set[str] = set()
        stack = [start]
        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)
            stack.extend(
                edge.other(current)
                for edge in self._adjacency[current]
                if include_blocked or not edge.is_blocked
            )
        if len(visited) != len(self._nodes):
            missing = sorted(set(self._nodes) - visited)
            label = (
                "Disconnected campus nodes"
                if include_blocked
                else "Disconnected open walkways"
            )
            raise ValueError(f"{label}: {missing}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "metres_per_unit": self.metres_per_unit,
            "nodes": [
                {
                    "id": n.node_id,
                    "name": n.name,
                    "category": n.category,
                    "x": n.x,
                    "y": n.y,
                    "description": n.description,
                }
                for n in self._nodes.values()
            ],
            "edges": [
                {
                    "source": e.source,
                    "target": e.target,
                    "distance": e.distance,
                    "is_blocked": e.is_blocked,
                    "step_free": e.step_free,
                }
                for e in self._edge_lookup.values()
            ],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CampusGraph:
        try:
            graph = cls(metres_per_unit=data.get("metres_per_unit", 1.0))
            for n in data["nodes"]:
                graph.add_node(
                    n["id"],
                    n["name"],
                    n["category"],
                    n["x"],
                    n["y"],
                    n.get("description", ""),
                )
            for e in data["edges"]:
                graph.add_edge(
                    e["source"],
                    e["target"],
                    distance=e["distance"],
                    step_free=e.get("step_free", True),
                )
                if e.get("is_blocked", False):
                    graph.set_edge_blocked(e["source"], e["target"], True)
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError(f"Invalid campus data: {exc}") from exc
        graph.validate()
        return graph

    def to_json(self, path: str | PathLike[str]) -> None:
        Path(path).write_text(
            json.dumps(self.to_dict(), indent=2) + "\n", encoding="utf-8"
        )

    @classmethod
    def from_json(cls, path: str | PathLike[str]) -> CampusGraph:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, Mapping):
            raise ValueError("Invalid campus data: root JSON value must be an object")
        return cls.from_dict(data)

    def __len__(self) -> int:
        return len(self._nodes)

    def __contains__(self, node_id: object) -> bool:
        return node_id in self._nodes


# Default campus dataset
DEFAULT_DETOUR_FACTOR: Final[float] = 1.08
"""Walkway detour applied to straight-line distances in the default campus."""

NON_STEP_FREE_WALKWAYS: Final[frozenset[frozenset[str]]] = frozenset(
    {
        frozenset(("library", "engineering")),
        frozenset(("arts_centre", "east_gate")),
        frozenset(("science_labs", "dining_hall")),
        frozenset(("gymnasium", "north_gate")),
    }
)
"""Walkways that include steps; each has a step-free alternative."""

NODES: Final[tuple[tuple[str, str, str, float, float, str], ...]] = (
    (
        "main_gate",
        "Main Gate",
        "entrance",
        48,
        60,
        "Primary visitor entrance on the south side of campus.",
    ),
    (
        "visitor_parking",
        "Visitor Parking",
        "transport",
        30,
        156,
        "Short-stay parking beside the main entrance.",
    ),
    (
        "security_office",
        "Security Office",
        "service",
        102,
        120,
        "24-hour campus security and lost property desk.",
    ),
    (
        "administration",
        "Administration",
        "service",
        174,
        90,
        "Admissions, finance and student records.",
    ),
    (
        "auditorium",
        "Auditorium",
        "recreation",
        288,
        96,
        "Main venue for lectures, concerts and ceremonies.",
    ),
    (
        "arts_centre",
        "Arts Centre",
        "recreation",
        408,
        138,
        "Studios, gallery space and rehearsal rooms.",
    ),
    (
        "east_gate",
        "East Gate",
        "entrance",
        564,
        210,
        "Eastern vehicle and pedestrian entrance.",
    ),
    (
        "bus_stop",
        "Campus Bus Stop",
        "transport",
        42,
        264,
        "Shuttle stop for the city centre and train station.",
    ),
    (
        "library",
        "Central Library",
        "academic",
        204,
        204,
        "Study spaces, book collections and research support.",
    ),
    (
        "innovation_hub",
        "Innovation Hub",
        "academic",
        132,
        234,
        "Start-up incubator and maker laboratories.",
    ),
    (
        "central_plaza",
        "Central Plaza",
        "service",
        300,
        276,
        "The social heart of campus and a useful meeting point.",
    ),
    (
        "student_union",
        "Student Union",
        "service",
        390,
        240,
        "Clubs, student support and event spaces.",
    ),
    (
        "cafeteria",
        "Cafeteria",
        "dining",
        432,
        312,
        "Grab-and-go meals and barista coffee.",
    ),
    (
        "medical_centre",
        "Medical Centre",
        "service",
        96,
        342,
        "First aid, counselling and wellbeing appointments.",
    ),
    (
        "west_parking",
        "West Parking",
        "transport",
        36,
        396,
        "Long-stay staff and student parking.",
    ),
    (
        "engineering",
        "Engineering Block",
        "academic",
        192,
        360,
        "Engineering teaching labs and workshops.",
    ),
    (
        "science_labs",
        "Science Labs",
        "academic",
        270,
        384,
        "Chemistry, physics and biology laboratories.",
    ),
    (
        "computer_science",
        "Computer Science",
        "academic",
        360,
        402,
        "Computing labs, lecture rooms and research offices.",
    ),
    (
        "lecture_hall",
        "Lecture Hall A",
        "academic",
        456,
        372,
        "Large-tiered lecture theatre.",
    ),
    (
        "business_school",
        "Business School",
        "academic",
        522,
        414,
        "Business, management and entrepreneurship teaching.",
    ),
    (
        "sports_complex",
        "Sports Complex",
        "recreation",
        102,
        486,
        "Indoor courts, fitness suite and changing rooms.",
    ),
    (
        "gymnasium",
        "Gymnasium",
        "recreation",
        186,
        540,
        "Multi-use sports hall beside the north playing fields.",
    ),
    (
        "north_gate",
        "North Gate",
        "entrance",
        312,
        570,
        "Northern pedestrian entrance and cycle route.",
    ),
    (
        "dining_hall",
        "Dining Hall",
        "dining",
        384,
        510,
        "Main dining hall with hot meals and late opening.",
    ),
    (
        "residence_west",
        "Residence West",
        "residence",
        444,
        558,
        "First-year student accommodation and common rooms.",
    ),
    (
        "residence_north",
        "Residence North",
        "residence",
        528,
        504,
        "Postgraduate residences and study lounges.",
    ),
)

WALKWAYS: Final[tuple[tuple[str, str], ...]] = (
    ("main_gate", "visitor_parking"),
    ("main_gate", "security_office"),
    ("visitor_parking", "security_office"),
    ("visitor_parking", "bus_stop"),
    ("security_office", "administration"),
    ("security_office", "innovation_hub"),
    ("administration", "auditorium"),
    ("administration", "library"),
    ("bus_stop", "innovation_hub"),
    ("bus_stop", "medical_centre"),
    ("innovation_hub", "library"),
    ("innovation_hub", "medical_centre"),
    ("library", "central_plaza"),
    ("library", "auditorium"),
    ("library", "engineering"),
    ("auditorium", "central_plaza"),
    ("auditorium", "student_union"),
    ("auditorium", "arts_centre"),
    ("arts_centre", "student_union"),
    ("arts_centre", "east_gate"),
    ("student_union", "central_plaza"),
    ("student_union", "cafeteria"),
    ("central_plaza", "engineering"),
    ("central_plaza", "science_labs"),
    ("engineering", "science_labs"),
    ("engineering", "medical_centre"),
    ("engineering", "west_parking"),
    ("west_parking", "medical_centre"),
    ("west_parking", "sports_complex"),
    ("medical_centre", "sports_complex"),
    ("science_labs", "computer_science"),
    ("science_labs", "cafeteria"),
    ("science_labs", "dining_hall"),
    ("computer_science", "cafeteria"),
    ("computer_science", "lecture_hall"),
    ("computer_science", "dining_hall"),
    ("cafeteria", "lecture_hall"),
    ("cafeteria", "dining_hall"),
    ("cafeteria", "business_school"),
    ("lecture_hall", "business_school"),
    ("business_school", "east_gate"),
    ("business_school", "residence_north"),
    ("business_school", "dining_hall"),
    ("dining_hall", "residence_north"),
    ("dining_hall", "residence_west"),
    ("dining_hall", "north_gate"),
    ("residence_north", "residence_west"),
    ("residence_north", "east_gate"),
    ("residence_west", "north_gate"),
    ("sports_complex", "gymnasium"),
    ("gymnasium", "north_gate"),
)


def create_default_campus() -> CampusGraph:
    """Build and validate the demonstration campus."""
    graph = CampusGraph(metres_per_unit=1.0)

    for node_data in NODES:
        graph.add_node(*node_data)

    for source, target in WALKWAYS:
        graph.add_edge(
            source,
            target,
            detour_factor=DEFAULT_DETOUR_FACTOR,
            step_free=frozenset((source, target)) not in NON_STEP_FREE_WALKWAYS,
        )

    graph.validate()
    return graph
