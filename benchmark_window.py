"""Standalone Tkinter benchmark window; not coupled to routing/controller/UI classes."""
import queue
import threading
import tkinter as tk
from tkinter import ttk
from benchmark import run_benchmark

BG = '#101826'
PANEL = '#182438'
TEXT = '#edf3fa'
MUTED = '#a8b8cc'
BLUE = '#52b6ff'
GREEN = '#40d3a0'
BAR_BG = '#304158'


class BenchmarkWindow(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title('Random-Graph Algorithm Comparison')
        self.geometry('1100x820')
        self.minsize(900, 650)
        self.configure(bg=BG)
        self.result_queue = queue.Queue()
        self.running = False
        self.entries = {}
        self._create_widgets()

    def _create_widgets(self):
        tk.Label(self, text='RANDOM GRAPH BENCHMARK', bg=BG, fg=TEXT,
                 font=('Helvetica', 18, 'bold')).pack(anchor='w', padx=20, pady=(18, 4))
        tk.Label(self, text='Runs BFS, Dijkstra and Bellman-Ford on the SAME generated graphs. '
                 'Does not modify your active network.', bg=BG, fg=MUTED,
                 font=('Helvetica', 11)).pack(anchor='w', padx=20, pady=(0, 12))
        settings = tk.Frame(self, bg=PANEL)
        settings.pack(fill='x', padx=20, pady=(0, 10))
        fields = [('Graphs', '100'), ('Routers', '20'), ('Edge probability', '0.20'),
                  ('Repeats', '5'), ('Seed', '4015')]
        for index, (label, default) in enumerate(fields):
            item = tk.Frame(settings, bg=PANEL)
            item.grid(row=0, column=index, padx=10, pady=12, sticky='ew')
            tk.Label(item, text=label, bg=PANEL, fg=MUTED,
                     font=('Helvetica', 10)).pack(anchor='w')
            entry = ttk.Entry(item, width=13)
            entry.insert(0, default)
            entry.pack(pady=(4, 0))
            self.entries[label] = entry
            settings.grid_columnconfigure(index, weight=1)
        actions = tk.Frame(self, bg=BG)
        actions.pack(fill='x', padx=20, pady=(0, 8))
        self.run_button = tk.Button(actions, text='Run comparison', command=self.start,
                                    bg=BLUE, fg=BG, relief='flat',
                                    font=('Helvetica', 11, 'bold'), padx=18, pady=7)
        self.run_button.pack(side='left')
        self.status = tk.Label(actions, text='Ready', bg=BG, fg=MUTED, font=('Helvetica', 11))
        self.status.pack(side='left', padx=15)

        # Benchmark comparison charts
        self.chart_frame = tk.Frame(self, bg=BG)

        self.chart_frame.grid_columnconfigure(0, weight=1)
        self.chart_frame.grid_columnconfigure(1, weight=1)

        self.time_canvas = tk.Canvas(
            self.chart_frame,
            bg=PANEL,
            height=205,
            highlightthickness=0
        )
        self.time_canvas.grid(
            row=0, column=0, sticky='ew', padx=(0, 6)
        )

        self.cost_canvas = tk.Canvas(
            self.chart_frame,
            bg=PANEL,
            height=205,
            highlightthickness=0
        )
        self.cost_canvas.grid(
            row=0, column=1, sticky='ew', padx=(6, 0)
        )

        self.last_result = None

        self.time_canvas.bind(
            '<Configure>',
            lambda event: self._render_charts()
        )
        self.cost_canvas.bind(
            '<Configure>',
            lambda event: self._render_charts()
        )

        self.output = tk.Text(self, bg=PANEL, fg=TEXT, relief='flat',
                              font=('Menlo', 12), padx=17, pady=14,
                              wrap='none', state='disabled')
        self.output.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        self._show('Configure the random graph benchmark and click Run comparison.\n\n'
                   'Average cost is calculated only for reachable routes.\n'
                   'BFS is expected to minimize hops, not necessarily weighted cost.\n\n'
                   'Graph generation is excluded from measured algorithm times.')

    def _show(self, message):
        self.output.configure(state='normal')
        self.output.delete('1.0', 'end')
        self.output.insert('1.0', message)
        self.output.configure(state='disabled')

    def _draw_chart(self, canvas, title, values, color, decimals):
        canvas.delete('all')

        width = max(canvas.winfo_width(), 320)
        names = ('BFS', 'Dijkstra', 'Bellman-Ford')

        canvas.create_text(
            16, 22,
            text=title,
            anchor='w',
            fill=TEXT,
            font=('Helvetica', 12, 'bold')
        )

        valid_values = [v for v in values if v is not None]
        maximum = max(valid_values, default=0)

        left = 135
        right = max(left + 30, width - 100)
        available_width = right - left

        for i, (name, value) in enumerate(zip(names, values)):
            y = 62 + i * 46

            canvas.create_text(
                16, y + 9,
                text=name,
                anchor='w',
                fill=MUTED,
                font=('Helvetica', 10)
            )

            canvas.create_rectangle(
                left, y,
                right, y + 19,
                fill=BAR_BG,
                outline=''
            )

            if value is None:
                label = 'N/A'
            else:
                bar_width = (
                    available_width * value / maximum
                    if maximum > 0 else 0
                )

                if bar_width > 0:
                    canvas.create_rectangle(
                        left, y,
                        left + bar_width, y + 19,
                        fill=color,
                        outline=''
                    )

                label = f'{value:.{decimals}f}'

            canvas.create_text(
                right + 8, y + 9,
                text=label,
                anchor='w',
                fill=TEXT,
                font=('Menlo', 10)
            )

    def _render_charts(self):
        if self.last_result is None:
            return

        summaries = self.last_result.summaries
        names = ('BFS', 'Dijkstra', 'Bellman-Ford')

        times = [
            summaries[name].mean_ms
            for name in names
        ]

        costs = [
            summaries[name].mean_cost
            for name in names
        ]

        self._draw_chart(
            self.time_canvas,
            'AVERAGE EXECUTION TIME (ms)',
            times,
            BLUE,
            5
        )

        self._draw_chart(
            self.cost_canvas,
            'AVERAGE ROUTE COST',
            costs,
            GREEN,
            2
        )

    def start(self):
        if self.running:
            return
        try:
            args = dict(graph_count=int(self.entries['Graphs'].get()),
                        node_count=int(self.entries['Routers'].get()),
                        edge_probability=float(self.entries['Edge probability'].get()),
                        repetitions=int(self.entries['Repeats'].get()),
                        seed=int(self.entries['Seed'].get()))
            if not 1 <= args['graph_count'] <= 3000:
                raise ValueError('Graphs must be from 1 to 3000')
            if not 2 <= args['node_count'] <= 150:
                raise ValueError('Routers must be from 2 to 150')
            if not 0 <= args['edge_probability'] <= 1:
                raise ValueError('Edge probability must be between 0 and 1')
            if not 1 <= args['repetitions'] <= 100:
                raise ValueError('Repeats must be from 1 to 100')
        except ValueError as err:
            self.status.config(text=f'Invalid settings: {err}')
            return
        self.running = True
        self.run_button.configure(state='disabled')
        self.status.configure(text='Running comparison...')
        self._show('Running benchmark with the same graph and source/target for each algorithm...')
        threading.Thread(target=self._worker, args=(args,), daemon=True).start()
        self.after(100, self._poll)


    def _worker(self, args):
        try:
            result = run_benchmark(**args)
            self.result_queue.put(('ok', result))
        except Exception as exc:
            self.result_queue.put(('error', str(exc)))


    def _poll(self):
        try:
            kind, message = self.result_queue.get_nowait()
        except queue.Empty:
            if self.winfo_exists():
                self.after(100, self._poll)
            return

        self.running = False
        self.run_button.configure(state='normal')

        if kind == 'ok':
            self.status.configure(text='Complete')

            self.last_result = message

            self.chart_frame.pack(
                fill='x',
                padx=20,
                pady=(0, 10),
                before=self.output
            )

            self._show(message.display())
            self.after_idle(self._render_charts)

        else:
            self.status.configure(text='Failed')
            self._show(message)

