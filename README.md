# Dynamic Network Routing and Failure Recovery Simulator

A desktop app for exploring how routers find paths through a network, and what happens when part of that network fails. Click a router or link to break it, and the app finds a backup route and shows how much more it costs.

Written in Python with Tkinter. It uses only the standard library, so there is nothing to install besides Python.

![Backup route after a link failure](screenshots/link_failure.png)

## Features

- **Three routing algorithms:** BFS (fewest hops), Dijkstra and Bellman-Ford (lowest total cost)
- **Interactive failures:** click any router or link to fail it or bring it back
- **Before and after comparison:** path, cost, hops, time and percentage cost change
- **Network health:** highlights critical links, whose loss would split the network, and scores overall connectivity
- **Benchmark:** compares the algorithms on the same reproducible random graphs, on a background thread so the window stays responsive

## Run it

Requires Python 3.10 or newer with Tkinter, which most Python installers include. On Ubuntu or Debian, install it with `sudo apt install python3-tk`.

```bash
python main.py                  # open the app
python benchmark.py             # run the benchmark in the terminal
python -m unittest discover -v  # run the tests
```

## Example: recovering from failures

Sending from router A to router G with Dijkstra on the sample network:

| Scenario | Route | Cost | Change |
|---|---|---:|---:|
| No failure | A → C → E → F → G | 11 | – |
| Link E–F fails | A → C → E → D → F → G | 12 | +9.09% |
| Router C fails | A → B → D → F → G | 14 | +27.27% |
| Link F–G fails | Unreachable | – | – |

F–G is a critical link: it is the only connection to G, so no backup route exists.

![Rerouting after a router failure](screenshots/router_failure.png)

## Benchmark

With the default settings (100 random graphs, 20 routers each, seed 4015), 97 of the 100 source and destination pairs were reachable.

| Algorithm | Average route cost |
|---|---:|
| BFS | 22.89 |
| Dijkstra | 18.95 |
| Bellman-Ford | 18.95 |

Dijkstra and Bellman-Ford agreed on the cost of every route. BFS ignores link weights, and its route cost more in 41 of the 97 reachable cases. The app also reports execution times, which vary by computer.

![Benchmark window](screenshots/benchmark.png)

## How the code is organised

| File | Role |
|---|---|
| `main.py` | Starts the app |
| `ui.py` | Main window, drawing and mouse interaction |
| `controller.py` | Before and after route calculations, with no GUI code |
| `network.py` | Routers, links, failures and the sample network |
| `algorithms.py` | `RoutingAlgorithm` base class and the three algorithms |
| `analysis.py` | Critical links and connectivity score |
| `benchmark.py` | Random graph generation and measurements |
| `benchmark_window.py` | Benchmark window and charts |
| `test_*.py` | 23 unit tests |

Each algorithm is a subclass of `RoutingAlgorithm`. To add another, write a new subclass and register it in `RouterService`, then add its name to the drop-down list in `ui.py`.

## Limitations

- The app opens with a fixed seven-router sample network; routers and links can't be added from the interface.
- `Network.neighbors()` scans every link, so large graphs would benefit from an adjacency list.

## Authors

Helia Faghihpour and Yasmin Suleyman. Built as a course project for Advanced Python Programming at Bahçeşehir University, Fall 2026–2027.
