"""Routing strategies: abstraction, inheritance, and polymorphism."""
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
import heapq
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from network import Network


@dataclass
class Route:
    path: list[str]
    cost: float
    visited: int


class RoutingAlgorithm(ABC):
    """All algorithms share a single public interface."""
    name: str

    @abstractmethod
    def find_route(self, network: 'Network', source: str, target: str) -> Route | None:
        """Return a route, or None when unreachable."""

    @staticmethod
    def rebuild(parents: dict[str, str | None], target: str) -> list[str]:
        path = []
        while target is not None:
            path.append(target)
            target = parents[target]
        return path[::-1]


class BFSAlgorithm(RoutingAlgorithm):
    name = 'BFS'

    def find_route(self, network, source, target):
        queue = deque([source]); parents = {source: None}; visited = 0
        while queue:
            current = queue.popleft(); visited += 1
            if current == target:
                break
            for neighbor, _ in network.neighbors(current):
                if neighbor not in parents:
                    parents[neighbor] = current
                    queue.append(neighbor)
        if target not in parents:
            return None
        path = self.rebuild(parents, target)
        return Route(path, network.path_cost(path), visited)


class DijkstraAlgorithm(RoutingAlgorithm):
    name = 'Dijkstra'

    def find_route(self, network, source, target):
        distances = {source: 0.0}; parents = {source: None}
        pending = [(0.0, source)]; settled = set()
        while pending:
            distance, current = heapq.heappop(pending)
            if current in settled:
                continue
            settled.add(current)
            if current == target:
                break
            for neighbor, weight in network.neighbors(current):
                candidate = distance + weight
                if candidate < distances.get(neighbor, float('inf')):
                    distances[neighbor] = candidate
                    parents[neighbor] = current
                    heapq.heappush(pending, (candidate, neighbor))
        if target not in settled:
            return None
        return Route(self.rebuild(parents, target), distances[target], len(settled))


class BellmanFordAlgorithm(RoutingAlgorithm):
    name = 'Bellman-Ford'

    def find_route(self, network, source, target):
        active = set(network.nodes) - network.failed_nodes
        distances = {node: float('inf') for node in active}
        distances[source] = 0.0
        parents = {source: None}
        arcs = []
        for edge, weight in network.edges.items():
            if edge in network.failed_edges or edge & network.failed_nodes:
                continue
            a, b = sorted(edge)
            arcs.extend(((a, b, weight), (b, a, weight)))
        arcs.sort()
        for _ in range(len(active) - 1):
            changed = False
            for a, b, weight in arcs:
                if distances[a] != float('inf') and distances[a] + weight < distances[b]:
                    distances[b] = distances[a] + weight
                    parents[b] = a
                    changed = True
            if not changed:
                break
        if distances[target] == float('inf'):
            return None
        return Route(self.rebuild(parents, target), distances[target],
                     sum(value != float('inf') for value in distances.values()))


class RouterService:
    """Registry and dispatcher; calls each strategy polymorphically."""
    def __init__(self):
        strategies = (BFSAlgorithm(), DijkstraAlgorithm(), BellmanFordAlgorithm())
        self.strategies = {strategy.name: strategy for strategy in strategies}

    def route(self, network: 'Network', source: str, target: str, algorithm='Dijkstra') -> Route | None:
        if algorithm not in self.strategies:
            raise ValueError('Unknown algorithm.')
        if source not in network.nodes or target not in network.nodes:
            raise ValueError('Source and destination must exist.')
        if source in network.failed_nodes or target in network.failed_nodes:
            return None
        return self.strategies[algorithm].find_route(network, source, target)
