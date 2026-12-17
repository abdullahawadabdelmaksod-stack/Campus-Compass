"""Tests for the shared UI configuration and text helpers.

These tests deliberately avoid creating Tkinter or Matplotlib windows so they
stay fast and run in headless environments.
"""

from __future__ import annotations
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.campus import create_default_campus
from core.search_algorithms import ALGORITHM_NAMES
from ui.animation import SearchReplay
from ui.design import compact_route, format_distance, pluralise
from ui.design import ALGORITHM_INFO, CATEGORY_META, LABEL_OFFSETS


class FormattingHelperTests(unittest.TestCase):
    """Check the small helpers that build interface text."""

    def test_pluralise_uses_singular_for_one(self) -> "None":
        self.assertEqual(pluralise(1, "node"), "1 node")

    def test_pluralise_uses_plural_for_other_counts(self) -> "None":
        self.assertEqual(pluralise(0, "node"), "0 nodes")
        self.assertEqual(pluralise(2, "node"), "2 nodes")

    def test_pluralise_accepts_custom_plural(self) -> "None":
        self.assertEqual(pluralise(3, "walkway", "walkways"), "3 walkways")

    def test_format_distance_rounds_to_whole_metres(self) -> "None":
        self.assertEqual(format_distance(819.6), "820 m")
        self.assertEqual(format_distance(1500), "1,500 m")

    def test_compact_route_keeps_short_routes_complete(self) -> "None":
        self.assertEqual(compact_route(["A", "B", "C"]), "A  →  B  →  C")

    def test_compact_route_summarises_long_routes(self) -> "None":
        route = ["Start", "One", "Two", "Three", "Goal"]
        self.assertEqual(compact_route(route), "Start  →  One  →  …  →  Goal")


class ThemeConfigurationTests(unittest.TestCase):
    """Keep presentation metadata in sync with the campus dataset."""

    def test_algorithm_info_covers_every_algorithm(self) -> "None":
        self.assertEqual(tuple(ALGORITHM_INFO), ALGORITHM_NAMES)

    def test_every_default_category_has_metadata(self) -> "None":
        campus = create_default_campus()
        for category in campus.categories:
            self.assertIn(category, CATEGORY_META)

    def test_every_default_node_has_a_label_offset(self) -> "None":
        campus = create_default_campus()
        for node in campus.nodes:
            self.assertIn(node.node_id, LABEL_OFFSETS)


class AnimationTests(unittest.TestCase):
    """Verify SearchReplay scheduling, advancement, and cancellation."""

    @staticmethod
    def _make_scheduler():
        jobs = []
        cancelled = []
        counter = [0]

        def mock_schedule(delay_ms: "int", callback):
            counter[0] += 1
            token = counter[0]
            jobs.append((token, callback))
            return token

        def mock_cancel(token: "object") -> "None":
            cancelled.append(token)

        return jobs, cancelled, mock_schedule, mock_cancel

    def test_search_replay_lifecycle(self) -> "None":
        jobs, cancelled, mock_schedule, mock_cancel = self._make_scheduler()
        replay = SearchReplay(mock_schedule, mock_cancel, step_delay_ms=100)
        self.assertFalse(replay.active)
        steps_seen = []
        finished = []
        replay.start(
            ["a", "b", "c"],
            on_step=(lambda ids, r, t: steps_seen.append((ids, r, t))),
            on_finish=(lambda: finished.append(True)),
        )
        self.assertTrue(replay.active)
        self.assertEqual(replay.total, 3)
        while jobs:
            _token, cb = jobs.pop(0)
            cb()
        self.assertTrue(finished)
        self.assertFalse(replay.active)
        self.assertEqual(len(steps_seen), 3)
        self.assertEqual(
            steps_seen, [(("a",), 1, 3), (("a", "b"), 2, 3), (("a", "b", "c"), 3, 3)]
        )
        self.assertEqual(cancelled, [])

    def test_search_replay_cancel_clears_state(self) -> "None":
        jobs, cancelled, mock_schedule, mock_cancel = self._make_scheduler()
        replay = SearchReplay(mock_schedule, mock_cancel, step_delay_ms=100)
        steps_seen = []
        finished = []
        replay.start(
            ["a", "b", "c"],
            on_step=(lambda ids, r, t: steps_seen.append((ids, r, t))),
            on_finish=(lambda: finished.append(True)),
        )
        self.assertTrue(replay.active)
        self.assertEqual(len(jobs), 1)
        scheduled_token = jobs[0][0]
        replay.cancel()
        self.assertFalse(replay.active)
        self.assertEqual(replay.total, 0)
        self.assertEqual(replay.revealed, 0)
        self.assertEqual(cancelled, [scheduled_token])
        for _token, cb in jobs:
            cb()
        self.assertEqual(steps_seen, [])
        self.assertEqual(finished, [])


if __name__ == "__main__":
    unittest.main()
