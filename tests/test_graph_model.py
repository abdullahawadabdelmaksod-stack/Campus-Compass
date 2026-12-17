"""Unit tests for the graph data model."""

from __future__ import annotations
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.campus import NON_STEP_FREE_WALKWAYS, create_default_campus
from core.campus import CampusGraph


class CampusGraphTests(unittest.TestCase):
    """Behavioural tests for graph construction and geometric helpers."""

    def setUp(self) -> "None":
        self.graph = CampusGraph(metres_per_unit=1.0)
        self.graph.add_node("a", "Alpha", "academic", 0, 0)
        self.graph.add_node("b", "Beta", "service", 3, 4)
        self.graph.add_node("c", "Gamma", "dining", 6, 0)
        self.graph.add_edge("a", "b")
        self.graph.add_edge("b", "c")
        self.graph.validate()

    def test_node_and_edge_counts(self) -> "None":
        self.assertEqual(len(self.graph), 3)
        self.assertEqual(len(self.graph.nodes), 3)
        self.assertEqual(len(self.graph.edges), 2)

    def test_undirected_adjacency(self) -> "None":
        a_neighbours = dict(self.graph.neighbors("a"))
        b_neighbours = dict(self.graph.neighbors("b"))
        self.assertAlmostEqual(a_neighbours["b"], 5.0)
        self.assertAlmostEqual(b_neighbours["a"], 5.0)
        self.assertEqual(
            self.graph.edge_between("b", "a"), self.graph.edge_between("a", "b")
        )

    def test_path_cost(self) -> "None":
        self.assertAlmostEqual(self.graph.path_cost(["a", "b", "c"]), 10.0)
        self.assertEqual(self.graph.path_cost(["a"]), 0.0)

    def test_path_cost_rejects_missing_walkway(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.path_cost(["a", "c"])

    def test_straight_line_distance_and_heuristic(self) -> "None":
        self.assertAlmostEqual(self.graph.straight_line_distance("a", "c"), 6.0)
        self.assertAlmostEqual(self.graph.straight_line_distance("b", "b"), 0.0)

    def test_duplicate_node_is_rejected(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_node("a", "Another Alpha", "academic", 1, 1)

    def test_duplicate_edge_is_rejected(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_edge("b", "a")

    def test_self_loop_is_rejected(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_edge("a", "a")

    def test_unknown_endpoint_is_rejected(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_edge("a", "missing")

    def test_validate_detects_disconnected_graph(self) -> "None":
        self.graph.add_node("island", "Island", "service", 20, 20)
        with self.assertRaises(ValueError):
            self.graph.validate()

    def test_default_campus_is_connected(self) -> "None":
        campus = create_default_campus()
        campus.validate()
        self.assertEqual(len(campus), 26)
        self.assertEqual(len(campus.edges), 51)

    def test_default_campus_heuristic_is_consistent(self) -> "None":
        campus = create_default_campus()
        for goal in campus.nodes:
            for edge in campus.edges:
                left = campus.straight_line_distance(edge.source, goal.node_id)
                right = edge.distance + campus.straight_line_distance(
                    edge.target, goal.node_id
                )
                self.assertLessEqual(left, right + 1e-9)
                reverse_left = campus.straight_line_distance(edge.target, goal.node_id)
                reverse_right = edge.distance + campus.straight_line_distance(
                    edge.source, goal.node_id
                )
                self.assertLessEqual(reverse_left, reverse_right + 1e-9)
            continue

    def test_invalid_metres_per_unit(self) -> "None":
        with self.assertRaises(ValueError):
            CampusGraph(metres_per_unit=0)

    def test_all_default_edges_have_finite_positive_distances(self) -> "None":
        campus = create_default_campus()
        for edge in campus.edges:
            self.assertTrue(math.isfinite(edge.distance))
            self.assertGreater(edge.distance, 0)
            self.assertFalse(edge.is_blocked)

    def test_edges_are_unblocked_by_default(self) -> "None":
        edge = self.graph.get_edge("a", "b")
        self.assertIsNotNone(edge)
        assert edge is not None
        self.assertFalse(edge.is_blocked)
        self.assertFalse(self.graph.is_edge_blocked("a", "b"))

    def test_blocking_hides_edge_from_neighbours_by_default(self) -> "None":
        self.graph.set_edge_blocked("a", "b", True)
        visible = dict(self.graph.neighbors("a"))
        full = dict(self.graph.neighbors("a", include_blocked=True))
        self.assertNotIn("b", visible)
        self.assertIn("b", full)
        self.assertTrue(self.graph.is_edge_blocked("a", "b"))

    def test_toggle_and_clear_blocked_edges(self) -> "None":
        self.graph.toggle_edge_blocked("a", "b")
        self.assertEqual(len(self.graph.blocked_edges), 1)
        self.graph.toggle_edge_blocked("a", "b")
        self.assertEqual(len(self.graph.blocked_edges), 0)
        self.graph.set_edge_blocked("a", "b", True)
        self.graph.set_edge_blocked("b", "c", True)
        self.assertEqual(len(self.graph.blocked_edges), 2)
        self.graph.clear_blocked_edges()
        self.assertEqual(len(self.graph.blocked_edges), 0)
        self.graph.validate()

    def test_blocking_does_not_change_structural_connectivity(self) -> "None":
        self.graph.set_edge_blocked("a", "b", True)
        self.graph.set_edge_blocked("b", "c", True)
        self.graph.validate()

    def test_edge_shorter_than_straight_line_is_rejected(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_edge("a", "c", distance=5.0)

    def test_invalid_detour_factor_is_rejected(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_edge("a", "c", detour_factor=0.9)

    def test_default_coordinates_are_in_metres(self) -> "None":
        campus = create_default_campus()
        self.assertEqual(campus.metres_per_unit, 1.0)
        self.assertGreater(max((node.x for node in campus.nodes)), 500)
        self.assertGreater(max((node.y for node in campus.nodes)), 500)
        for edge in campus.edges:
            self.assertGreaterEqual(
                edge.distance + 1e-9,
                campus.straight_line_distance(edge.source, edge.target),
            )

    def test_path_cost_rejects_blocked_walkway(self) -> "None":
        self.graph.set_edge_blocked("a", "b", True)
        with self.assertRaisesRegex(ValueError, "blocked"):
            self.graph.path_cost(["a", "b", "c"])

    def test_add_node_rejects_nan_coordinates(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_node("d", "D", "dining", float("nan"), 0)

    def test_add_node_rejects_inf_coordinates(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_node("d", "D", "dining", float("inf"), 0)

    def test_add_edge_rejects_nan_distance(self) -> "None":
        self.graph.add_node("d", "D", "dining", 10, 0)
        with self.assertRaises(ValueError):
            self.graph.add_edge("a", "d", distance=float("nan"))

    def test_add_edge_rejects_inf_distance(self) -> "None":
        self.graph.add_node("d", "D", "dining", 10, 0)
        with self.assertRaises(ValueError):
            self.graph.add_edge("a", "d", distance=float("inf"))

    def test_add_node_strips_whitespace_id(self) -> "None":
        self.graph.add_node("  d  ", "D", "dining", 10, 0)
        self.assertTrue("d" in self.graph)
        self.assertEqual(self.graph.get_node("d").node_id, "d")

    def test_add_node_rejects_whitespace_only_id(self) -> "None":
        with self.assertRaises(ValueError):
            self.graph.add_node("   ", "Empty", "dining", 10, 0)

    def test_validate_require_open_connectivity(self) -> "None":
        self.graph.set_edge_blocked("a", "b", True)
        self.graph.set_edge_blocked("b", "c", True)
        self.graph.validate()
        with self.assertRaises(ValueError):
            self.graph.validate(require_open_connectivity=True)

    def test_json_round_trip(self) -> "None":
        campus = create_default_campus()
        data = campus.to_dict()
        loaded = CampusGraph.from_dict(data)
        self.assertEqual(len(loaded), len(campus))
        self.assertEqual(len(loaded.edges), len(campus.edges))
        with tempfile.TemporaryDirectory() as tmpdir:
            json_path = Path(tmpdir) / "campus.json"
            campus.to_json(json_path)
            with json_path.open(encoding="utf-8") as handle:
                raw_data = json.load(handle)
            self.assertEqual(len(raw_data["nodes"]), len(campus))
            reloaded = CampusGraph.from_json(json_path)
        self.assertEqual(len(reloaded), len(campus))
        self.assertEqual(len(reloaded.edges), len(campus.edges))

    def test_step_free_flag_on_default_campus(self) -> "None":
        campus = create_default_campus()
        non_step_free = [edge for edge in campus.edges if not edge.step_free]
        step_free = [edge for edge in campus.edges if edge.step_free]
        self.assertGreater(len(non_step_free), 0)
        self.assertGreater(len(step_free), 0)
        self.assertEqual(len(non_step_free), len(NON_STEP_FREE_WALKWAYS))

    def test_neighbours_step_free_only(self) -> "None":
        edge = self.graph.get_edge("a", "b")
        self.assertIsNotNone(edge)
        assert edge is not None
        edge.step_free = False
        step_free_neighbours = dict(self.graph.neighbors("a", step_free_only=True))
        all_neighbours = dict(self.graph.neighbors("a"))
        self.assertNotIn("b", step_free_neighbours)
        self.assertIn("b", all_neighbours)

    def test_metres_per_unit_rejects_nan(self) -> "None":
        with self.assertRaises(ValueError):
            CampusGraph(metres_per_unit=float("nan"))

    def test_metres_per_unit_rejects_inf(self) -> "None":
        with self.assertRaises(ValueError):
            CampusGraph(metres_per_unit=float("inf"))


if __name__ == "__main__":
    unittest.main()
