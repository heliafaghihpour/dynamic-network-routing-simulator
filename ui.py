"""Tkinter presentation layer for the routing simulator."""
import math
import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk

from controller import RoutingController
from analysis import NetworkAnalyzer
from benchmark_window import BenchmarkWindow

BG = '#101826'
PANEL = '#182438'
TEXT = '#edf3fa'
MUTED = '#a8b8cc'
BLUE = '#52b6ff'
GREEN = '#42d39c'
RED = '#fa6b78'
ORANGE = '#ffbe66'
REPORT_LINES = 10  # Lines in the route report; sets the panel height.


class RoutingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Dynamic Network Routing and Failure Recovery Simulator')
        self.geometry('1170x740')
        self.minsize(1000, 650)
        self.configure(bg=BG)
        self.controller = RoutingController()
        self.network = self.controller.network
        self.algorithm = tk.StringVar(value='Dijkstra')
        self.source = tk.StringVar(value='A')
        self.target = tk.StringVar(value='G')
        self.mode = tk.StringVar(value='Inspect')
        self.show_bridges = tk.BooleanVar(value=True)
        self._build_ui()
        self.calculate(reset_baseline=True)

    def _build_ui(self):
        title = tk.Frame(self, bg=BG)
        title.pack(fill='x', padx=20, pady=(15, 10))
        tk.Label(title, text='NETWORK ROUTING LAB', font=('Helvetica', 21, 'bold'), bg=BG, fg=TEXT).pack(anchor='w')
        tk.Label(title, text='Shortest paths  /  live failures  /  automatic recovery  /  resilience', font=('Helvetica', 11), bg=BG, fg=MUTED).pack(anchor='w')
        tk.Button(title, text='Compare algorithms on random graphs', command=self.open_benchmark,
                  bg=BLUE, fg=BG, font=('Helvetica', 11, 'bold'), relief='flat',
                  padx=12, pady=7).pack(side='right')

        body = tk.Frame(self, bg=BG)
        body.pack(fill='both', expand=True, padx=20, pady=(0, 18))
        left = tk.Frame(body, bg=PANEL, width=305)
        left.pack(side='left', fill='y', padx=(0, 12))
        left.pack_propagate(False)
        right = tk.Frame(body, bg=BG)
        right.pack(side='left', fill='both', expand=True)

        self._heading(left, 'Route configuration')
        self._field(left, 'Algorithm', self.algorithm, ['Dijkstra', 'BFS', 'Bellman-Ford'])
        self._field(left, 'Source router', self.source, list(self.network.nodes))
        self._field(left, 'Destination router', self.target, list(self.network.nodes))
        self._button(left, 'Calculate route', lambda: self.calculate(reset_baseline=True), BLUE)
        self._heading(left, 'Click interaction')
        for mode in ['Inspect', 'Fail / restore router', 'Fail / restore link']:
            tk.Radiobutton(left, text=mode, variable=self.mode, value=mode,
                           bg=PANEL, fg=TEXT, selectcolor=BG, activebackground=PANEL,
                           activeforeground=TEXT, anchor='w').pack(fill='x', padx=18, pady=2)
        tk.Checkbutton(left, text='Highlight critical links', variable=self.show_bridges,
                       command=self.refresh, bg=PANEL, fg=TEXT, selectcolor=BG,
                       activebackground=PANEL, activeforeground=TEXT).pack(anchor='w', padx=18, pady=(10, 4))
        self._button(left, 'Reset all failures', self.reset_failures, GREEN)
        self._button(left, 'Load original sample', self.reload, MUTED)
        self._heading(left, 'Network health')
        self.health = tk.Label(left, text='', justify='left', anchor='nw', bg=PANEL, fg=TEXT,
                               font=('Helvetica', 13), wraplength=280)
        self.health.pack(fill='x', padx=18, pady=7)
        self._heading(left, 'Legend')
        tk.Label(left, text='Green   active route\nRed     failed item\nOrange  critical link\nGray    other link',
                 justify='left', bg=PANEL, fg=MUTED, font=('Helvetica', 12)).pack(anchor='w', padx=18, pady=5)

        # Pack the report first so a short window shrinks the canvas, not the report.
        report_font = tkfont.Font(family='Menlo', size=13, weight='bold')
        report_height = REPORT_LINES * (report_font.metrics('linespace') + 8) + 34
        report_frame = tk.Frame(right, bg=PANEL, height=report_height)
        report_frame.pack(side='bottom', fill='x', pady=(12, 0))
        report_frame.pack_propagate(False)
        self.canvas = tk.Canvas(right, bg='#111d2d', highlightthickness=0, height=420)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.bind('<Button-1>', self.on_click)
        self.canvas.bind('<Configure>', lambda _event: self.draw())
        self.report = tk.Text(report_frame, bg=PANEL, fg=TEXT, insertbackground=TEXT,
                              relief='flat', font=report_font, padx=20, pady=14,
                              wrap='word', state='disabled', spacing1=3, spacing2=3, spacing3=5)
        self.report.pack(fill='both', expand=True)

    def _heading(self, parent, label):
        tk.Label(parent, text=label.upper(), font=('Helvetica', 12, 'bold'), bg=PANEL, fg=BLUE).pack(
            anchor='w', padx=18, pady=(18, 8))

    def _field(self, parent, label, variable, choices):
        tk.Label(parent, text=label, bg=PANEL, fg=MUTED).pack(anchor='w', padx=18, pady=(2, 3))
        widget = ttk.Combobox(parent, state='readonly', textvariable=variable, values=choices)
        widget.pack(fill='x', padx=18, pady=(0, 10))
        widget.bind('<<ComboboxSelected>>', lambda _event: self.calculate(reset_baseline=True))

    def _button(self, parent, text, command, color):
        tk.Button(parent, text=text, command=command, bg=color, fg='#101826',
                  activebackground=color, font=('Helvetica', 10, 'bold'), relief='flat',
                  cursor='hand2', pady=7).pack(fill='x', padx=18, pady=5)

    def open_benchmark(self):
        BenchmarkWindow(self)

    def calculate(self, reset_baseline=False):
        self.controller.calculate(self.source.get(), self.target.get(),
                                  self.algorithm.get(), reset_baseline)
        self.refresh()

    def reset_failures(self):
        self.controller.reset_failures(self.source.get(), self.target.get(), self.algorithm.get())
        self.refresh()

    def reload(self):
        self.source.set('A')
        self.target.set('G')
        self.algorithm.set('Dijkstra')
        self.controller.reload()
        self.network = self.controller.network
        self.refresh()

    def refresh(self):
        current = self.controller.current
        before = self.controller.before
        analyzer = NetworkAnalyzer(self.network)
        score = analyzer.resilience_score()
        critical = analyzer.critical_links()
        self.health.config(text=f'Active routers: {len(self.network.nodes) - len(self.network.failed_nodes)}/{len(self.network.nodes)}\n'
                                f'Failed links: {len(self.network.failed_edges)}\n'
                                f'Critical links remaining: {len(critical)}\n'
                                f'Connectivity score: {score:.1f}%')
        def describe(route):
            return ' -> '.join(route.path) if route else 'UNREACHABLE'
        status = ('Backup route found / route changed' if current and before and current.path != before.path
                  else 'Route unchanged' if current else 'Destination unreachable')

        change_percent, change_difference, change_label = self.controller.route_cost_change()

        def metrics(route, elapsed_ms):
            if not route:
                return 'No route'
            return (f'Cost:    {route.cost:g}   |   Hops: {len(route.path)-1}   |   '
                    f'Visited: {route.visited}   |   Time: {elapsed_ms:.4f} ms')

        details = [
            f'ALGORITHM: {self.algorithm.get()}',
            'BEFORE FAILURE', f'Route:   {describe(before)}',
            metrics(before, self.controller.before_ms),
            'CURRENT ROUTE', f'Route:   {describe(current)}',
            metrics(current, self.controller.current_ms),
            f'STATUS: {status}',
            f'ROUTE COST CHANGE: {change_label}',
            'NOTE: BFS minimizes hops; Dijkstra and Bellman-Ford minimize total weight.',
        ]
        self.report.config(state='normal')
        self.report.delete('1.0', 'end')
        self.report.insert('end', '\n'.join(details))
        self.report.config(state='disabled')
        self.draw()

    def scaled_positions(self):
        width = max(600, self.canvas.winfo_width())
        height = max(180, self.canvas.winfo_height())
        return {name: (45 + (x / 800) * (width - 90), 35 + (y / 340) * (height - 70))
                for name, (x, y) in self.network.nodes.items()}

    def draw(self):
        self.canvas.delete('all')
        pos = self.scaled_positions()
        selected = set()
        if self.controller.current:
            selected = {self.network.key(a, b) for a, b in zip(self.controller.current.path, self.controller.current.path[1:])}
        critical = self.network.critical_links() if self.show_bridges.get() else set()
        for edge, weight in self.network.edges.items():
            a, b = sorted(edge)
            x1, y1 = pos[a]
            x2, y2 = pos[b]
            failed = edge in self.network.failed_edges or bool(edge & self.network.failed_nodes)
            color = RED if failed else GREEN if edge in selected else ORANGE if edge in critical else '#52657d'
            line_width = 5 if edge in selected and not failed else 3
            self.canvas.create_line(x1, y1, x2, y2, fill=color, width=line_width,
                                    dash=(7, 5) if failed else ())
            mx, my = (x1 + x2)/2, (y1 + y2)/2
            self.canvas.create_rectangle(mx-13, my-12, mx+13, my+11, fill='#202e42', outline='')
            self.canvas.create_text(mx, my, text=f'{weight:g}', fill=TEXT, font=('Helvetica', 10, 'bold'))
        for name, (x, y) in pos.items():
            failed = name in self.network.failed_nodes
            active = self.controller.current is not None and name in self.controller.current.path
            color = RED if failed else GREEN if active else BLUE
            self.canvas.create_oval(x-22, y-22, x+22, y+22, fill=color, outline='#e9f3ff', width=2)
            self.canvas.create_text(x, y, text=name, fill=BG, font=('Helvetica', 13, 'bold'))
        self.canvas.create_text(18, 18, text='Click a router or link to inspect / toggle failure', anchor='nw', fill=MUTED,
                                font=('Helvetica', 10))

    def on_click(self, event):
        pos = self.scaled_positions()
        mode = self.mode.get()
        for name, (x, y) in pos.items():
            if math.hypot(event.x - x, event.y - y) <= 23:
                if mode == 'Fail / restore router':
                    self.network.toggle_router(name)
                    self.calculate()
                else:
                    messagebox.showinfo('Router', f'Router {name}\nStatus: {"FAILED" if name in self.network.failed_nodes else "Active"}')
                return
        closest = None
        best_distance = 14.0
        for edge in self.network.edges:
            a, b = sorted(edge)
            ax, ay = pos[a]
            bx, by = pos[b]
            dx, dy = bx - ax, by - ay
            t = max(0, min(1, ((event.x-ax)*dx+(event.y-ay)*dy)/(dx*dx+dy*dy)))
            distance = math.hypot(event.x-(ax+t*dx), event.y-(ay+t*dy))
            if distance < best_distance:
                best_distance, closest = distance, edge
        if closest:
            a, b = sorted(closest)
            if mode == 'Fail / restore link':
                self.network.toggle_link(a, b)
                self.calculate()
            else:
                messagebox.showinfo('Link', f'{a} - {b}\nWeight: {self.network.edges[closest]:g}\n'
                                              f'Status: {"FAILED" if closest in self.network.failed_edges else "Active"}\n'
                                              f'Critical: {"Yes" if closest in self.network.critical_links() else "No"}')


