"""Independent, reproducible random-graph benchmark for the three route strategies.

No GUI dependency. Graph generation and result validation are outside measured time.
"""
from dataclasses import dataclass
from math import isclose
from random import Random
from statistics import mean
from time import perf_counter_ns
from network import Network

ALGORITHMS = ('BFS', 'Dijkstra', 'Bellman-Ford')


@dataclass(frozen=True)
class AlgorithmSummary:
    name: str
    mean_ms: float
    mean_cost: float | None  # reachable source-target pairs only
    reachable: int
    unreachable: int
    measurements: int


@dataclass(frozen=True)
class BenchmarkResults:
    graph_count: int
    node_count: int
    edge_probability: float
    repetitions: int
    seed: int
    weight_min: int
    weight_max: int
    summaries: dict[str, AlgorithmSummary]
    weighted_cost_disagreements: int
    reachability_disagreements: int
    bfs_extra_cost_cases: int
    bfs_fewer_hops_violations: int
    graphs_with_unreachable_pairs: int



    def display(self) -> str:
        bfs = self.summaries['BFS']
        dij = self.summaries['Dijkstra']
        bf = self.summaries['Bellman-Ford']

        reachable = dij.reachable

        lines = [
            'CORRECTNESS CHECKS',
            '-' * 55,
            f'Routes found: {reachable}/{self.graph_count}',
            f'Dijkstra vs Bellman-Ford cost differences: '
            f'{self.weighted_cost_disagreements}',
            f'Reachability disagreements: '
            f'{self.reachability_disagreements}',
            f'BFS hop-optimality violations: '
            f'{self.bfs_fewer_hops_violations}',
            f'Higher-cost BFS routes: '
            f'{self.bfs_extra_cost_cases}/{reachable}',
            '',
            'CONCLUSION',
            '-' * 55,
        ]

        if reachable == 0:
            lines.append(
                'No reachable routes were found in this benchmark.'
            )
        else:
            fastest = min(
                ALGORITHMS,
                key=lambda name: self.summaries[name].mean_ms
            )

            lines.append(
                f'{fastest} had the lowest average execution time.'
            )

            if self.weighted_cost_disagreements == 0:
                lines.append(
                    'Dijkstra and Bellman-Ford agreed on route costs.'
                )
            else:
                lines.append(
                    'Dijkstra and Bellman-Ford had cost differences.'
                )

            percentage = (
                self.bfs_extra_cost_cases / reachable * 100
            )

            lines.append(
                f'BFS returned higher-cost routes in '
                f'{percentage:.1f}% of reachable cases.'
            )

        lines += [
            '',
            'NOTES',
            '-' * 55,
            'BFS minimizes hops; Dijkstra and Bellman-Ford minimize cost.',
            'Avg cost: reachable routes only.',
            'Avg time: all searches; graph generation excluded.',
            'Timings depend on system load.',
            'Agreement does not prove correctness.',
        ]

        return '\n'.join(lines)


def generate_graph(rng: Random, node_count: int, edge_probability: float,
                   weight_min: int = 1, weight_max: int = 20) -> Network:
    """Random undirected graph. May be disconnected, which tests no-route behavior."""
    if node_count < 2:
        raise ValueError('node_count must be >= 2')
    if not 0 <= edge_probability <= 1:
        raise ValueError('edge_probability must be between 0 and 1')
    if weight_min <= 0 or weight_max < weight_min:
        raise ValueError('Weights must be positive and min <= max')
    n = Network()
    for i in range(node_count):
        n.add_router(f'R{i}', 0, 0)  # Coordinates are irrelevant for benchmarking.
    for i in range(node_count):
        for j in range(i + 1, node_count):
            if rng.random() < edge_probability:
                n.add_link(f'R{i}', f'R{j}', rng.randint(weight_min, weight_max))
    return n


def run_benchmark(graph_count: int = 100, node_count: int = 20,
                  edge_probability: float = 0.20, repetitions: int = 5,
                  seed: int = 4015, weight_min: int = 1,
                  weight_max: int = 20) -> BenchmarkResults:
    """Use identical graphs and source/destination pairs for every algorithm.

    Warm up each algorithm once outside the timing window. Rotate timed execution
    order across graphs and repetitions. Times exclude graph generation and checks.
    """
    if graph_count < 1 or repetitions < 1:
        raise ValueError('graph_count and repetitions must be >= 1')
    if node_count < 2 or not 0 <= edge_probability <= 1:
        raise ValueError('Invalid graph size or edge probability')
    if weight_min <= 0 or weight_max < weight_min:
        raise ValueError('Invalid weight range')

    rng = Random(seed)
    timings = {name: [] for name in ALGORITHMS}
    costs = {name: [] for name in ALGORITHMS}
    reachable = {name: 0 for name in ALGORITHMS}
    weighted_disagreements = 0
    reachability_disagreements = 0
    bfs_extra_cost_cases = 0
    bfs_hops_violations = 0
    graphs_with_unreachable_pairs = 0

    for graph_index in range(graph_count):
        graph = generate_graph(rng, node_count, edge_probability, weight_min, weight_max)
        source, target = rng.sample(list(graph.nodes), 2)
        results = {name: graph.route(source, target, name) for name in ALGORITHMS}
        if any(route is None for route in results.values()):
            graphs_with_unreachable_pairs += 1
        if len({route is None for route in results.values()}) != 1:
            reachability_disagreements += 1
        d, bf, bfs = results['Dijkstra'], results['Bellman-Ford'], results['BFS']
        if (d is None) != (bf is None) or (d is not None and bf is not None and
                not isclose(d.cost, bf.cost, rel_tol=1e-10, abs_tol=1e-10)):
            weighted_disagreements += 1
        if bfs is not None and d is not None:
            if bfs.cost > d.cost + 1e-10:
                bfs_extra_cost_cases += 1
            if len(bfs.path) > len(d.path):
                bfs_hops_violations += 1
        for name, route in results.items():
            if route is not None:
                reachable[name] += 1
                costs[name].append(route.cost)
        # Rotate measurement order so the same algorithm is not always last.
        for repetition in range(repetitions):
            offset = (graph_index + repetition) % len(ALGORITHMS)
            for name in ALGORITHMS[offset:] + ALGORITHMS[:offset]:
                started = perf_counter_ns()
                graph.route(source, target, name)
                timings[name].append((perf_counter_ns() - started) / 1_000_000)

    summaries = {
        name: AlgorithmSummary(
            name=name, mean_ms=mean(timings[name]),
            mean_cost=mean(costs[name]) if costs[name] else None,
            reachable=reachable[name], unreachable=graph_count - reachable[name],
            measurements=len(timings[name]),
        ) for name in ALGORITHMS
    }
    return BenchmarkResults(graph_count, node_count, edge_probability, repetitions,
                            seed, weight_min, weight_max, summaries,
                            weighted_disagreements, reachability_disagreements,
                            bfs_extra_cost_cases, bfs_hops_violations,
                            graphs_with_unreachable_pairs)


if __name__ == '__main__':
    print(run_benchmark().display())
