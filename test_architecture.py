"""Tests for the object-oriented architecture and controller."""
import unittest
from abc import ABC
from algorithms import (RoutingAlgorithm, BFSAlgorithm, DijkstraAlgorithm,
                        BellmanFordAlgorithm, RouterService)
from controller import RoutingController
from network import demo_network
from analysis import NetworkAnalyzer


class ArchitectureTests(unittest.TestCase):
    def test_inheritance_and_polymorphism(self):
        self.assertTrue(issubclass(RoutingAlgorithm, ABC))
        for cls in (BFSAlgorithm, DijkstraAlgorithm, BellmanFordAlgorithm):
            self.assertTrue(issubclass(cls, RoutingAlgorithm))
            self.assertIsNotNone(cls().find_route(demo_network(), 'A', 'G'))
        self.assertEqual(set(RouterService().strategies), {'BFS', 'Dijkstra', 'Bellman-Ford'})

    def test_controller_preserves_baseline_after_failure(self):
        c = RoutingController()
        c.calculate('A', 'G', 'Dijkstra', reset_baseline=True)
        self.assertEqual(c.before.cost, 11)
        self.assertEqual(c.current.cost, 11)
        c.network.toggle_link('E', 'F')
        c.calculate('A', 'G', 'Dijkstra')
        self.assertEqual(c.before.cost, 11)
        self.assertEqual(c.current.cost, 12)
        self.assertEqual(c.current.path, ['A','C','E','D','F','G'])
        c.reset_failures('A', 'G', 'Dijkstra')
        self.assertEqual(c.current.cost, 11)

    def test_controller_baseline_recalculation_does_not_remove_failures(self):
        c = RoutingController()
        c.network.toggle_link('F', 'G')
        c.calculate('A', 'G', 'Bellman-Ford', reset_baseline=True)
        self.assertEqual(c.before.cost, 11)
        self.assertIsNone(c.current)
        self.assertIn(c.network.key('F', 'G'), c.network.failed_edges)

    def test_analysis_does_not_mutate_failures(self):
        n = demo_network()
        n.toggle_link('E', 'F')
        before = n.failed_edges.copy()
        analyzer = NetworkAnalyzer(n)
        self.assertEqual(analyzer.resilience_score(), 100)
        self.assertIn(n.key('F', 'G'), analyzer.critical_links())
        self.assertEqual(n.failed_edges, before)

    def test_cost_change_no_failure(self):
        c = RoutingController()
        c.calculate('A', 'G', 'Dijkstra', reset_baseline=True)

        percent, difference, label = c.route_cost_change()

        self.assertEqual(percent, 0.0)
        self.assertEqual(difference, 0.0)
        self.assertIn('+0.00%', label)

    def test_cost_change_after_link_failure(self):
        c = RoutingController()
        c.calculate('A', 'G', 'Dijkstra', reset_baseline=True)

        c.network.toggle_link('E', 'F')
        c.calculate('A', 'G', 'Dijkstra')

        percent, difference, label = c.route_cost_change()

        self.assertEqual(c.before.cost, 11)
        self.assertEqual(c.current.cost, 12)
        self.assertAlmostEqual(percent, 9.09, places=2)
        self.assertEqual(difference, 1.0)
        self.assertIn('+9.09%', label)

        # Restore the link and verify the original route returns.
        c.network.toggle_link('E', 'F')
        c.calculate('A', 'G', 'Dijkstra')

        percent, difference, label = c.route_cost_change()

        self.assertEqual(percent, 0.0)
        self.assertEqual(difference, 0.0)

    def test_cost_change_after_router_failure(self):
        c = RoutingController()
        c.calculate('A', 'G', 'Dijkstra', reset_baseline=True)

        c.network.toggle_router('C')
        c.calculate('A', 'G', 'Dijkstra')

        percent, difference, label = c.route_cost_change()

        self.assertEqual(c.before.cost, 11)
        self.assertEqual(c.current.cost, 14)
        self.assertEqual(c.current.path, ['A', 'B', 'D', 'F', 'G'])
        self.assertAlmostEqual(percent, 27.27, places=2)
        self.assertEqual(difference, 3.0)
        self.assertIn('+27.27%', label)

    def test_cost_change_unreachable(self):
        c = RoutingController()
        c.calculate('A', 'G', 'Dijkstra', reset_baseline=True)

        # G becomes unreachable when its only link is disabled.
        c.network.toggle_link('F', 'G')
        c.calculate('A', 'G', 'Dijkstra')

        percent, difference, label = c.route_cost_change()

        self.assertIsNone(c.current)
        self.assertIsNone(percent)
        self.assertIsNone(difference)
        self.assertIn('unreachable', label.lower())

    def test_cost_change_missing_or_zero_baseline(self):
        c = RoutingController()

        # No route has been calculated yet.
        percent, difference, label = c.route_cost_change()

        self.assertIsNone(percent)
        self.assertIsNone(difference)
        self.assertIn('no baseline', label.lower())

        # A route from a router to itself has zero cost.
        c.calculate('A', 'A', 'Dijkstra', reset_baseline=True)

        percent, difference, label = c.route_cost_change()

        self.assertIsNone(percent)
        self.assertEqual(difference, 0.0)
        self.assertIn('zero', label.lower())


if __name__ == '__main__':
    unittest.main()
