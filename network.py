"""Network data model and reversible router/link failures."""
from math import isfinite
from algorithms import Route, RouterService


class Network:
    """Undirected graph with strictly positive, finite edge weights."""
    def __init__(self):
        self.nodes: dict[str, tuple[int, int]] = {}
        self.edges: dict[frozenset[str], float] = {}
        self.failed_nodes: set[str] = set()
        self.failed_edges: set[frozenset[str]] = set()
        self._router_service = RouterService()

    @staticmethod
    def key(a, b):
        return frozenset((a, b))

    def add_router(self, name, x, y):
        if not name or name in self.nodes:
            raise ValueError('Router name must be unique and nonempty.')
        self.nodes[name] = (x, y)

    def add_link(self, a, b, weight):
        if a not in self.nodes or b not in self.nodes or a == b:
            raise ValueError('Choose two different existing routers.')
        if not isfinite(weight) or weight <= 0:
            raise ValueError('Link weight must be positive and finite.')
        self.edges[self.key(a, b)] = float(weight)

    def neighbors(self, node):
        if node not in self.nodes or node in self.failed_nodes:
            return []
        result = []
        for edge, weight in self.edges.items():
            if node not in edge or edge in self.failed_edges or edge & self.failed_nodes:
                continue
            result.append((next(iter(edge - {node})), weight))
        return sorted(result)

    def route(self, source, target, algorithm='Dijkstra') -> Route | None:
        """Compatibility API: delegate to an algorithm instance."""
        return self._router_service.route(self, source, target, algorithm)

    def path_cost(self, path):
        return sum(self.edges[self.key(a, b)] for a, b in zip(path, path[1:]))

    def toggle_router(self, name):
        if name not in self.nodes:
            raise ValueError('Unknown router.')
        if name in self.failed_nodes:
            self.failed_nodes.remove(name)
        else:
            self.failed_nodes.add(name)

    def toggle_link(self, a, b):
        edge = self.key(a, b)
        if edge not in self.edges:
            raise ValueError('Unknown link.')
        if edge in self.failed_edges:
            self.failed_edges.remove(edge)
        else:
            self.failed_edges.add(edge)

    def reset_failures(self):
        self.failed_nodes.clear()
        self.failed_edges.clear()

    def critical_links(self):
        from analysis import NetworkAnalyzer
        return NetworkAnalyzer(self).critical_links()

    def resilience_score(self):
        from analysis import NetworkAnalyzer
        return NetworkAnalyzer(self).resilience_score()


def demo_network():
    n = Network()
    for name, coordinates in {
        'A': (90, 140), 'B': (250, 75), 'C': (250, 240),
        'D': (420, 75), 'E': (420, 240), 'F': (585, 145),
        'G': (720, 260),
    }.items():
        n.add_router(name, *coordinates)
    for a, b, w in [
        ('A', 'B', 4), ('A', 'C', 2), ('B', 'C', 1),
        ('B', 'D', 5), ('C', 'E', 3), ('D', 'E', 2),
        ('D', 'F', 3), ('E', 'F', 4), ('F', 'G', 2),
    ]:
        n.add_link(a, b, w)
    return n
