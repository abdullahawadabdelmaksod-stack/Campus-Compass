"""Breadth-first, uniform-cost and A-star campus route searches."""

from __future__ import annotations

import heapq
import math
import time
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from core.campus import CampusGraph

ALGORITHM_NAMES: tuple[str, str, str] = ("BFS", "UCS", "A*")
Heuristic = Callable[[CampusGraph, str, str], float]


@dataclass(slots=True)
class SearchResult:
    """One route and the work the selected search performed."""

    algorithm: str
    start: str
    goal: str
    path: list[str]
    total_cost: float
    path_length: int
    explored_nodes: int
    explored_order: list[str]
    execution_time_ms: float
    frontier_peak: int
    path_ids: list[str]
    explored_ids: list[str]

    @property
    def found(self) -> bool:
        return bool(self.path)


def _validate_endpoints(graph: CampusGraph, start: str, goal: str) -> None:
    if start not in graph:
        raise ValueError(f"Unknown start location: {start!r}")
    if goal not in graph:
        raise ValueError(f"Unknown destination: {goal!r}")


def _reconstruct_path(
    parents: Mapping[str, str | None],
    goal: str,
) -> tuple[str, ...]:
    """Follow parent links back from the goal, then reverse the result."""
    path: list[str] = []
    current: str | None = goal
    while current is not None:
        path.append(current)
        current = parents[current]
    path.reverse()
    return tuple(path)


def _build_result(
    graph: CampusGraph,
    algorithm: str,
    start: str,
    goal: str,
    path_ids: tuple[str, ...],
    total_cost: float,
    explored_ids: list[str],
    frontier_peak: int,
    started_at: float,
) -> SearchResult:
    # Stop the timer before formatting names so this measures the search itself.
    elapsed_ms = (time.perf_counter() - started_at) * 1000.0
    return SearchResult(
        algorithm=algorithm,
        start=start,
        goal=goal,
        path=[graph.get_node(node_id).name for node_id in path_ids],
        total_cost=float(total_cost),
        path_length=max(0, len(path_ids) - 1),
        explored_nodes=len(explored_ids),
        explored_order=[graph.get_node(node_id).name for node_id in explored_ids],
        execution_time_ms=elapsed_ms,
        frontier_peak=frontier_peak,
        path_ids=list(path_ids),
        explored_ids=list(explored_ids),
    )


def breadth_first_search(
    graph: CampusGraph,
    start: str,
    goal: str,
    step_free_only: bool = False,
) -> SearchResult:
    """Find a route with the fewest walkways; edge distances do not matter."""
    _validate_endpoints(graph, start, goal)
    started_at = time.perf_counter()

    # FIFO order explores every route with k edges before any route with k+1.
    frontier: deque[str] = deque([start])
    parents: dict[str, str | None] = {start: None}
    explored: list[str] = []
    frontier_peak = 1

    while frontier:
        current = frontier.popleft()
        explored.append(current)
        if current == goal:
            path_ids = _reconstruct_path(parents, goal)
            return _build_result(
                graph,
                "BFS",
                start,
                goal,
                path_ids,
                graph.path_cost(path_ids),
                explored,
                frontier_peak,
                started_at,
            )

        # Mark when queued, not when popped, so each place enters once.
        for neighbour, _distance in graph.neighbors(
            current,
            step_free_only=step_free_only,
        ):
            if neighbour not in parents:
                parents[neighbour] = current
                frontier.append(neighbour)
        frontier_peak = max(frontier_peak, len(frontier))

    return _build_result(
        graph, "BFS", start, goal, (), math.inf, explored, frontier_peak, started_at
    )


def _best_first_search(
    graph: CampusGraph,
    algorithm: str,
    start: str,
    goal: str,
    step_free_only: bool,
    heuristic: Heuristic,
) -> SearchResult:
    """Shared priority-queue loop used by UCS and A*."""
    _validate_endpoints(graph, start, goal)
    started_at = time.perf_counter()

    # Entries sort by f-score, then known distance, then stable insertion order.
    insertion_order = 0
    frontier: list[tuple[float, float, int, str]] = [
        (heuristic(graph, start, goal), 0.0, insertion_order, start)
    ]
    best_cost: dict[str, float] = {start: 0.0}
    parents: dict[str, str | None] = {start: None}
    explored: list[str] = []
    closed: set[str] = set()
    frontier_peak = 1

    while frontier:
        _estimate, current_cost, _order, current = heapq.heappop(frontier)
        if current in closed:
            continue
        closed.add(current)
        explored.append(current)

        # With non-negative walkway costs and a consistent heuristic, the first
        # time the goal leaves the heap its route cost is final.
        if current == goal:
            path_ids = _reconstruct_path(parents, goal)
            return _build_result(
                graph,
                algorithm,
                start,
                goal,
                path_ids,
                current_cost,
                explored,
                frontier_peak,
                started_at,
            )

        # Keep only a cheaper known route to each neighbour. CampusGraph already
        # removes closed walkways and, when requested, stair-only walkways.
        for neighbour, distance in graph.neighbors(
            current,
            step_free_only=step_free_only,
        ):
            if neighbour in closed:
                continue
            tentative_cost = current_cost + distance
            if tentative_cost >= best_cost.get(neighbour, math.inf):
                continue

            best_cost[neighbour] = tentative_cost
            parents[neighbour] = current
            insertion_order += 1
            priority = tentative_cost + heuristic(graph, neighbour, goal)
            heapq.heappush(
                frontier,
                (priority, tentative_cost, insertion_order, neighbour),
            )
        frontier_peak = max(frontier_peak, len(frontier))

    return _build_result(
        graph, algorithm, start, goal, (), math.inf, explored, frontier_peak, started_at
    )


def _euclidean(graph: CampusGraph, node: str, goal: str) -> float:
    """Straight-line distance is a lower bound on any walk along paths."""
    return graph.straight_line_distance(node, goal)


def uniform_cost_search(
    graph: CampusGraph,
    start: str,
    goal: str,
    step_free_only: bool = False,
) -> SearchResult:
    """Find the shortest walking distance without using a heuristic."""
    return _best_first_search(
        graph, "UCS", start, goal, step_free_only, lambda _g, _n, _t: 0.0
    )


def a_star_search(
    graph: CampusGraph,
    start: str,
    goal: str,
    step_free_only: bool = False,
) -> SearchResult:
    """Find the shortest walking distance, guided by straight-line distance."""
    return _best_first_search(graph, "A*", start, goal, step_free_only, _euclidean)


SEARCH_ALGORITHMS: dict[str, Callable[[CampusGraph, str, str, bool], SearchResult]] = {
    "BFS": breadth_first_search,
    "UCS": uniform_cost_search,
    "A*": a_star_search,
}


def run_search(
    graph: CampusGraph,
    algorithm: str,
    start: str,
    goal: str,
    step_free_only: bool = False,
) -> SearchResult:
    """Run one named algorithm and report a useful error for unknown names."""
    try:
        search_function = SEARCH_ALGORITHMS[algorithm]
    except KeyError as exc:
        choices = ", ".join(ALGORITHM_NAMES)
        raise ValueError(
            f"Unknown algorithm {algorithm!r}; choose one of: {choices}"
        ) from exc
    return search_function(graph, start, goal, step_free_only)


def compare_algorithms(
    graph: CampusGraph,
    start: str,
    goal: str,
    step_free_only: bool = False,
) -> dict[str, SearchResult]:
    """Run BFS, UCS and A* against the same current campus conditions."""
    return {
        name: run_search(graph, name, start, goal, step_free_only)
        for name in ALGORITHM_NAMES
    }
