"""Connectivity and critical-link metrics, separate from routing strategies."""
from itertools import combinations


class NetworkAnalyzer:
    def __init__(self, network):
        self.network = network

    def component_count(self):
        unseen = set(self.network.nodes) - self.network.failed_nodes
        count = 0
        while unseen:
            count += 1
            queue = [unseen.pop()]
            while queue:
                for neighbor, _ in self.network.neighbors(queue.pop()):
                    if neighbor in unseen:
                        unseen.remove(neighbor)
                        queue.append(neighbor)
        return count

    def critical_links(self):
        initial = self.component_count()
        bridges = set()
        for edge in self.network.edges:
            if edge in self.network.failed_edges or edge & self.network.failed_nodes:
                continue
            self.network.failed_edges.add(edge)
            try:
                if self.component_count() > initial:
                    bridges.add(edge)
            finally:
                self.network.failed_edges.remove(edge)
        return bridges

    def resilience_score(self):
        names = list(self.network.nodes)
        total = len(names) * (len(names) - 1) // 2
        if not total:
            return 100.0
        connected = sum(self.network.route(a, b, 'BFS') is not None
                        for a, b in combinations(names, 2))
        return round(100 * connected / total, 1)
