"""Application controller: calculates before/after routes without GUI dependencies."""
from time import perf_counter
from network import demo_network


class RoutingController:
    def __init__(self, network=None):
        self.network = network if network is not None else demo_network()
        self.before = None
        self.current = None
        self.before_ms = 0.0
        self.current_ms = 0.0

    def _time_route(self, source, target, algorithm):
        start = perf_counter()
        result = self.network.route(source, target, algorithm)
        return result, (perf_counter() - start) * 1000

    def calculate(self, source, target, algorithm, reset_baseline=False):
        if reset_baseline:
            failed_nodes = self.network.failed_nodes.copy()
            failed_edges = self.network.failed_edges.copy()
            try:
                self.network.reset_failures()
                self.before, self.before_ms = self._time_route(source, target, algorithm)
            finally:
                self.network.failed_nodes = failed_nodes
                self.network.failed_edges = failed_edges
        self.current, self.current_ms = self._time_route(source, target, algorithm)
        return self.current

    def route_cost_change(self):
        """Calculate cost change compared with the original route."""

        if self.before is None:
            return None, None, "N/A - no baseline route exists"

        if self.current is None:
            return None, None, "N/A - destination is unreachable"

        difference = self.current.cost - self.before.cost

        if self.before.cost == 0:
            return None, difference, "N/A - baseline cost is zero"

        percent = (difference / self.before.cost) * 100

        if abs(percent) < 1e-10:
            percent = 0.0

        sign = "+" if difference > 0 else ""

        label = f"{percent:+.2f}% ({sign}{difference:g} cost units)"

        return percent, difference, label

    def reset_failures(self, source, target, algorithm):
        self.network.reset_failures()
        self.calculate(source, target, algorithm, reset_baseline=True)

    def reload(self, source='A', target='G', algorithm='Dijkstra'):
        self.network = demo_network()
        self.calculate(source, target, algorithm, reset_baseline=True)
