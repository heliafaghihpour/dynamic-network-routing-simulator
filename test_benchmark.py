"""Tests for deterministic graphs and benchmark measurement invariants."""
import unittest
from random import Random
from benchmark import ALGORITHMS, generate_graph, run_benchmark


class BenchmarkTests(unittest.TestCase):
    def test_graph_generation_is_reproducible(self):
        first = generate_graph(Random(42), 8, 0.4)
        second = generate_graph(Random(42), 8, 0.4)
        self.assertEqual(first.edges, second.edges)

    def test_complete_graph_all_reachable(self):
        output = run_benchmark(graph_count=8, node_count=6, edge_probability=1.0,
                               repetitions=2, seed=2)
        self.assertEqual(output.weighted_cost_disagreements, 0)
        self.assertEqual(output.reachability_disagreements, 0)
        self.assertEqual(output.bfs_fewer_hops_violations, 0)
        for name in ALGORITHMS:
            self.assertEqual(output.summaries[name].reachable, 8)
            self.assertEqual(output.summaries[name].measurements, 16)
            self.assertIsNotNone(output.summaries[name].mean_cost)

    def test_empty_graph_unreachable(self):
        output = run_benchmark(graph_count=7, node_count=5, edge_probability=0,
                               repetitions=1)
        self.assertEqual(output.weighted_cost_disagreements, 0)
        self.assertEqual(output.reachability_disagreements, 0)
        for name in ALGORITHMS:
            self.assertIsNone(output.summaries[name].mean_cost)
            self.assertEqual(output.summaries[name].unreachable, 7)

    def test_random_graphs_consistent(self):
        output = run_benchmark(graph_count=35, node_count=12, edge_probability=.25,
                               repetitions=2, seed=123)
        self.assertEqual(output.weighted_cost_disagreements, 0)
        self.assertEqual(output.reachability_disagreements, 0)
        self.assertEqual(output.bfs_fewer_hops_violations, 0)

    def test_invalid_parameters(self):
        for kwargs in ({'graph_count': 0}, {'node_count': 1},
                       {'edge_probability': -0.2}, {'repetitions': 0},
                       {'weight_min': 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                run_benchmark(**kwargs)


if __name__ == '__main__':
    unittest.main()
