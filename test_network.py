"""Run with: python -m unittest -v test_network.py"""
import math
import random
import unittest
from network import Network, demo_network

ALGORITHMS = ('BFS', 'Dijkstra', 'Bellman-Ford')


class NetworkTests(unittest.TestCase):
    def test_demo_routes(self):
        n = demo_network()
        self.assertEqual(n.route('A', 'G', 'BFS').path, ['A', 'B', 'D', 'F', 'G'])
        for algo in ('Dijkstra', 'Bellman-Ford'):
            r = n.route('A', 'G', algo)
            self.assertEqual(r.path, ['A', 'C', 'E', 'F', 'G'])
            self.assertEqual(r.cost, 11)
            self.assertEqual(n.path_cost(r.path), r.cost)
        self.assertEqual(n.resilience_score(), 100)
        self.assertEqual(n.critical_links(), {n.key('F','G')})

    def test_fail_and_restore_critical_link(self):
        n = demo_network()
        n.toggle_link('F', 'G')
        for algo in ALGORITHMS:
            self.assertIsNone(n.route('A', 'G', algo))
        self.assertEqual(n.resilience_score(), 71.4)
        self.assertNotIn(n.key('F', 'G'), n.critical_links())
        n.toggle_link('F', 'G')
        self.assertEqual(n.resilience_score(), 100)
        self.assertEqual(n.route('A', 'G', 'Bellman-Ford').cost, 11)

    def test_fail_and_restore_internal_link_backup(self):
        n = demo_network()
        n.toggle_link('E', 'F')
        for algo in ('Dijkstra', 'Bellman-Ford'):
            r = n.route('A', 'G', algo)
            self.assertEqual(r.cost, 12)
            self.assertEqual(r.path, ['A', 'C', 'E', 'D', 'F', 'G'])
        n.reset_failures()
        self.assertEqual(n.route('A', 'G', 'Bellman-Ford').cost, 11)

    def test_failed_router(self):
        n = demo_network()
        n.toggle_router('F')
        for algo in ALGORITHMS:
            self.assertIsNone(n.route('A', 'G', algo))
        self.assertEqual(n.resilience_score(), 47.6)
        self.assertEqual(n.critical_links(), set())
        n.toggle_router('F')
        self.assertEqual(n.resilience_score(), 100)

    def test_same_source_target(self):
        n = demo_network()
        for algo in ALGORITHMS:
            r = n.route('C', 'C', algo)
            self.assertEqual((r.path, r.cost), (['C'], 0))

    def test_disconnected_and_isolated(self):
        n = Network()
        for name in 'ABC':
            n.add_router(name, 0, 0)
        n.add_link('A','B', 5)
        for algo in ALGORITHMS:
            self.assertIsNone(n.route('A', 'C', algo))
        self.assertEqual(n.resilience_score(), 33.3)
        self.assertEqual(n.critical_links(), {n.key('A','B')})

    def test_weight_vs_hops(self):
        n = Network()
        for name in 'ABCD':
            n.add_router(name, 0, 0)
        for a,b,w in [('A','D',100),('A','B',1),('B','C',1),('C','D',1)]:
            n.add_link(a,b,w)
        self.assertEqual(n.route('A','D','BFS').cost, 100)
        for algo in ('Dijkstra', 'Bellman-Ford'):
            self.assertEqual(n.route('A','D',algo).cost, 3)

    def test_validation(self):
        n = Network()
        n.add_router('A', 1, 2)
        n.add_router('B', 3, 4)
        for weight in (-1, 0, math.inf, math.nan):
            with self.assertRaises(ValueError):
                n.add_link('A','B',weight)
        with self.assertRaises(ValueError):
            n.add_link('A','A',1)
        with self.assertRaises(ValueError):
            n.add_router('A',3,4)
        with self.assertRaises(ValueError):
            n.route('A','missing')
        with self.assertRaises(ValueError):
            n.route('A','B','unknown')
        with self.assertRaises(ValueError):
            n.toggle_link('A','B')
        with self.assertRaises(ValueError):
            n.toggle_router('missing')

    def test_randomized_comparisons(self):
        rng = random.Random(2026)
        for _ in range(120):
            n = Network()
            names = [str(i) for i in range(rng.randint(2, 10))]
            for name in names:
                n.add_router(name, 0, 0)
            for i, a in enumerate(names):
                for b in names[i+1:]:
                    if rng.random() < 0.4:
                        n.add_link(a,b,rng.randint(1, 20))
            for name in names:
                if rng.random() < 0.12:
                    n.toggle_router(name)
            for edge in n.edges:
                if rng.random() < 0.15:
                    n.failed_edges.add(edge)
            for a in names:
                for b in names:
                    d = n.route(a,b,'Dijkstra')
                    f = n.route(a,b,'Bellman-Ford')
                    self.assertEqual(d is None, f is None)
                    if d is not None:
                        self.assertAlmostEqual(d.cost, f.cost)
                        self.assertAlmostEqual(n.path_cost(f.path), f.cost)
                        self.assertEqual(f.path[0], a)
                        self.assertEqual(f.path[-1], b)
                        self.assertFalse(any(node in n.failed_nodes for node in f.path))
                        self.assertFalse(any(n.key(x,y) in n.failed_edges for x,y in zip(f.path,f.path[1:])))


if __name__ == '__main__':
    unittest.main()
