"""Unit tests for BFS, UCS and A* search implementations."""

from __future__ import annotations
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.campus import create_default_campus
from core.campus import CampusGraph
from core.search_algorithms import (
    ALGORITHM_NAMES,
    a_star_search,
    breadth_first_search,
    compare_algorithms,
    run_search,
    uniform_cost_search,
)


def make_hop_vs_distance_graph() -> "CampusGraph":
    """Create a graph where the fewest-stop route is not the shortest one.

    The direct two-edge route costs 20 metres, while a three-edge route costs
    only 6 metres.  BFS should choose the former; UCS and A* the latter.
    """

    graph = CampusGraph(metres_per_unit=1.0)
    graph.add_node("s", "Start", "entrance", 0, 0)
    graph.add_node("a", "Detour", "service", 1, 0)
    graph.add_node("b", "Path B", "academic", 0, 1)
    graph.add_node("c", "Path C", "academic", 1, 1)
    graph.add_node("g", "Goal", "residence", 2, 0)
    graph.add_edge("s", "a", distance=10.0)
    graph.add_edge("a", "g", distance=10.0)
    graph.add_edge("s", "b", distance=2.0)
    graph.add_edge("b", "c", distance=2.0)
    graph.add_edge("c", "g", distance=2.0)
    graph.validate()
    return graph


class SearchAlgorithmTests(unittest.TestCase):
    """Check correctness, metrics and failure behaviour of every solver."""

    def setUp(self) -> "None":
        self.graph = make_hop_vs_distance_graph()

    def test_bfs_minimises_stops_not_distance(self) -> "None":
        result = breadth_first_search(self.graph, "s", "g")
        self.assertTrue(result.found)
        self.assertEqual(result.path, ["Start", "Detour", "Goal"])
        self.assertEqual(result.path_ids, ["s", "a", "g"])
        self.assertEqual(result.path_length, 2)
        self.assertAlmostEqual(result.total_cost, 20.0)
        self.assertEqual(result.algorithm, "BFS")

    def test_ucs_minimises_distance(self) -> "None":
        result = uniform_cost_search(self.graph, "s", "g")
        self.assertTrue(result.found)
        self.assertEqual(result.path, ["Start", "Path B", "Path C", "Goal"])
        self.assertEqual(result.path_ids, ["s", "b", "c", "g"])
        self.assertEqual(result.path_length, 3)
        self.assertAlmostEqual(result.total_cost, 6.0)
        self.assertEqual(result.algorithm, "UCS")

    def test_a_star_finds_same_optimal_cost_as_ucs(self) -> "None":
        ucs = uniform_cost_search(self.graph, "s", "g")
        a_star = a_star_search(self.graph, "s", "g")
        self.assertTrue(a_star.found)
        self.assertAlmostEqual(a_star.total_cost, ucs.total_cost)
        self.assertEqual(a_star.path_ids, ucs.path_ids)
        self.assertEqual(a_star.algorithm, "A*")

    def test_all_algorithms_report_valid_paths_and_metrics(self) -> "None":
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                result = run_search(self.graph, name, "s", "g")
                self.assertTrue(result.found)
                self.assertEqual(result.path_ids[0], "s")
                self.assertEqual(result.path_ids[-1], "g")
                self.assertEqual(result.path[0], "Start")
                self.assertEqual(result.path[-1], "Goal")
                self.assertAlmostEqual(
                    result.total_cost, self.graph.path_cost(result.path_ids)
                )
                self.assertEqual(result.explored_order[-1], "Goal")
                self.assertEqual(result.explored_nodes, len(result.explored_order))
                self.assertEqual(result.path_length, len(result.path_ids) - 1)
                self.assertGreaterEqual(result.frontier_peak, 1)
                self.assertGreaterEqual(result.execution_time_ms, 0.0)
            continue

    def test_same_start_and_goal(self) -> "None":
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                result = run_search(self.graph, name, "s", "s")
                self.assertTrue(result.found)
                self.assertEqual(result.path, ["Start"])
                self.assertEqual(result.path_ids, ["s"])
                self.assertEqual(result.total_cost, 0.0)
                self.assertEqual(result.path_length, 0)
                self.assertEqual(result.explored_nodes, 1)

    def test_unreachable_goal(self) -> "None":
        self.graph.add_node("island", "Island", "service", 20, 20)
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                result = run_search(self.graph, name, "s", "island")
                self.assertFalse(result.found)
                self.assertEqual(result.path, [])
                self.assertEqual(result.path_ids, [])
                self.assertTrue(math.isinf(result.total_cost))
                self.assertGreater(result.explored_nodes, 0)

    def test_blocked_edges_are_avoided(self) -> "None":
        self.graph.set_edge_blocked("s", "a", True)
        result = uniform_cost_search(self.graph, "s", "g")
        self.assertTrue(result.found)
        self.assertNotIn("a", result.path_ids)
        self.assertAlmostEqual(result.total_cost, 6.0)

    def test_blocking_every_route_reports_unreachable(self) -> "None":
        self.graph.set_edge_blocked("s", "a", True)
        self.graph.set_edge_blocked("s", "b", True)
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                result = run_search(self.graph, name, "s", "g")
                self.assertFalse(result.found)
                self.assertEqual(result.path, [])
                self.assertTrue(math.isinf(result.total_cost))

    def test_unblocking_restores_the_route(self) -> "None":
        self.graph.toggle_edge_blocked("s", "a")
        self.graph.toggle_edge_blocked("s", "b")
        self.assertFalse(uniform_cost_search(self.graph, "s", "g").found)
        self.graph.toggle_edge_blocked("s", "a")
        self.graph.toggle_edge_blocked("s", "b")
        self.assertTrue(uniform_cost_search(self.graph, "s", "g").found)

    def test_unknown_endpoint_raises_value_error(self) -> "None":
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                with self.assertRaises(ValueError):
                    run_search(self.graph, name, "missing", "g")

    def test_unknown_algorithm_raises_value_error(self) -> "None":
        with self.assertRaises(ValueError):
            run_search(self.graph, "Dijkstra?", "s", "g")

    def test_default_campus_all_pairs_agree_on_optimal_cost(self) -> "None":
        campus = create_default_campus()
        nodes = campus.nodes
        for index, start in enumerate(nodes):
            for goal in nodes[index + 1 :]:
                ucs = uniform_cost_search(campus, start.node_id, goal.node_id)
                a_star = a_star_search(campus, start.node_id, goal.node_id)
                bfs = breadth_first_search(campus, start.node_id, goal.node_id)
                self.assertTrue(ucs.found)
                self.assertTrue(a_star.found)
                self.assertTrue(bfs.found)
                self.assertAlmostEqual(a_star.total_cost, ucs.total_cost, places=9)
                self.assertGreaterEqual(bfs.total_cost + 1e-9, ucs.total_cost)
                self.assertLessEqual(bfs.path_length, ucs.path_length)
                continue
            continue

    def test_default_campus_bfs_tradeoff_is_visible(self) -> "None":
        campus = create_default_campus()
        results = compare_algorithms(campus, "main_gate", "residence_north")
        self.assertLess(results["BFS"].path_length, results["UCS"].path_length)
        self.assertGreater(results["BFS"].total_cost, results["UCS"].total_cost)
        self.assertAlmostEqual(results["A*"].total_cost, results["UCS"].total_cost)

    def test_compare_algorithms_returns_every_algorithm(self) -> "None":
        results = compare_algorithms(self.graph, "s", "g")
        self.assertEqual(tuple(results), ALGORITHM_NAMES)

    def test_step_free_only_avoids_non_accessible_edges(self) -> "None":
        graph = CampusGraph(metres_per_unit=1.0)
        graph.add_node("s", "Start", "entrance", 0, 0)
        graph.add_node("x", "Stairs", "service", 3, 0)
        graph.add_node("m", "Middle", "service", 2, 2)
        graph.add_node("g", "Goal", "entrance", 6, 0)
        graph.add_edge("s", "x", distance=3.0, step_free=False)
        graph.add_edge("x", "g", distance=3.0)
        graph.add_edge("s", "m", distance=3.0)
        graph.add_edge("m", "g", distance=5.0)
        graph.validate()
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                result = run_search(graph, name, "s", "g", step_free_only=True)
                self.assertTrue(result.found)
                self.assertNotIn("x", result.path_ids)
                self.assertEqual(result.path_ids, ["s", "m", "g"])
                self.assertAlmostEqual(result.total_cost, 8.0)

    def test_step_free_only_unreachable(self) -> "None":
        graph = CampusGraph()
        graph.add_node("s", "Start", "entrance", 0, 0)
        graph.add_node("g", "Goal", "entrance", 10, 0)
        graph.add_edge("s", "g", distance=10.0, step_free=False)
        graph.validate()
        for name in ALGORITHM_NAMES:
            with self.subTest(algorithm=name):
                result = run_search(graph, name, "s", "g", step_free_only=True)
                self.assertFalse(result.found)
                self.assertEqual(result.path, [])
                self.assertEqual(result.path_ids, [])
                self.assertTrue(math.isinf(result.total_cost))


if __name__ == "__main__":
    unittest.main()
