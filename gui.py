# Owner: Abraham Teye
import csv
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from core.compare import ALGORITHMS, DEFAULTS, best, comparison_rows, run_all
from core.loader import load
from core.metrics import process_metrics
from core.visual import draw_gantt, draw_metrics
from modules.module3_mlfq import parse_quanta

HERE = os.path.dirname(os.path.abspath(__file__))


class SimulatorApp(tk.Tk):
    def __init__(self, path=None):
        super().__init__()
        self.title("CPU Scheduling Simulator - OS200")
        self.geometry("1280x800")
        self.minsize(1000, 650)
        self.processes = []
        self.results = []
        self.pending = None
        self.make_controls()
        self.make_tabs()
        if path is None:
            path = os.path.join(HERE, "data", "basic.csv")
        if os.path.exists(path):
            self.load_file(path)

    def make_controls(self):
        side = ttk.Frame(self, padding=10)
        side.pack(side=tk.LEFT, fill=tk.Y)

        ttk.Label(side, text="Input file", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.file_label = ttk.Label(side, text="(none)", width=30)
        self.file_label.pack(anchor="w")
        ttk.Button(side, text="Open CSV / JSON...", command=self.browse).pack(fill=tk.X, pady=(2, 10))

        ttk.Label(side, text="Parameters", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        grid = ttk.Frame(side)
        grid.pack(fill=tk.X, pady=4)
        self.vars = {
            "quantum": tk.IntVar(value=DEFAULTS["quantum"]),
            "cs_cost": tk.IntVar(value=DEFAULTS["cs_cost"]),
            "aging_interval": tk.IntVar(value=DEFAULTS["aging_interval"]),
            "boost_period": tk.IntVar(value=DEFAULTS["boost_period"]),
        }
        spinners = [
            ("RR time quantum", "quantum", 1, 50),
            ("Context-switch cost", "cs_cost", 0, 10),
            ("Aging interval (0=off)", "aging_interval", 0, 100),
            ("MLFQ boost (0=off)", "boost_period", 0, 500),
        ]
        row = 0
        for label, key, low, high in spinners:
            ttk.Label(grid, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Spinbox(grid, from_=low, to=high, width=6, textvariable=self.vars[key],
                        command=self.schedule_run).grid(row=row, column=1, padx=4)
            row += 1
        ttk.Label(grid, text="MLFQ quanta").grid(row=row, column=0, sticky="w", pady=2)
        self.mlfq_var = tk.StringVar(value="4,8,0")
        ttk.Entry(grid, width=8, textvariable=self.mlfq_var).grid(row=row, column=1, padx=4)

        self.preemptive_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(side, text="Preemptive priority", variable=self.preemptive_var,
                        command=self.schedule_run).pack(anchor="w", pady=(4, 10))

        ttk.Label(side, text="Algorithms", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.algo_vars = {}
        for name in ALGORITHMS:
            var = tk.BooleanVar(value=True)
            ttk.Checkbutton(side, text=name, variable=var, command=self.schedule_run).pack(anchor="w")
            self.algo_vars[name] = var

        ttk.Button(side, text="Run simulation", command=self.run).pack(fill=tk.X, pady=(12, 4))
        ttk.Button(side, text="Save chart as PNG...", command=self.save_chart).pack(fill=tk.X, pady=2)
        self.bind("<Control-s>", lambda event: self.save_chart())
        self.status = ttk.Label(side, text="", wraplength=230, foreground="#1a5d1a")
        self.status.pack(anchor="w", pady=6)

        for var in self.vars.values():
            var.trace_add("write", self.on_change)
        self.mlfq_var.trace_add("write", self.on_change)

    def make_tabs(self):
        tabs = ttk.Notebook(self)
        tabs.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(0, 8), pady=8)

        chart_tab = ttk.Frame(tabs)
        tabs.add(chart_tab, text="Gantt charts")
        self.figure = Figure(figsize=(9, 6.5), dpi=100)
        self.ax_gantt = self.figure.add_subplot(2, 1, 1)
        self.ax_bars = self.figure.add_subplot(2, 1, 2)
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_tab)
        NavigationToolbar2Tk(self.canvas, chart_tab).update()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        compare_tab = ttk.Frame(tabs, padding=6)
        tabs.add(compare_tab, text="Comparison table")
        self.compare_tree = self.make_tree(compare_tab,
            ("algorithm", "avg_waiting", "avg_turnaround", "avg_response", "context_switches",
             "cs_time", "makespan", "utilization", "throughput"),
            ("Algorithm", "Avg WT", "Avg TAT", "Avg RT", "Switches", "CS time",
             "Makespan", "CPU util %", "Throughput"), 200, 10)
        self.best_label = ttk.Label(compare_tab, text="", font=("Segoe UI", 11, "bold"))
        self.best_label.pack(anchor="w", pady=8)
        ttk.Button(compare_tab, text="Export table to CSV...", command=self.export_table).pack(anchor="w")

        detail_tab = ttk.Frame(tabs, padding=6)
        tabs.add(detail_tab, text="Step-by-step")
        top = ttk.Frame(detail_tab)
        top.pack(fill=tk.X)
        ttk.Label(top, text="Algorithm:").pack(side=tk.LEFT)
        self.detail_choice = ttk.Combobox(top, state="readonly", width=40)
        self.detail_choice.pack(side=tk.LEFT, padx=6)
        self.detail_choice.bind("<<ComboboxSelected>>", self.show_detail)
        self.process_tree = self.make_tree(detail_tab,
            ("pid", "arrival", "burst", "priority", "start", "completion", "turnaround", "waiting", "response"),
            ("PID", "Arrival", "Burst", "Priority", "Start", "Finish", "TAT", "WT", "RT"), 90, 8)
        self.log_text = tk.Text(detail_tab, height=18, font=("Consolas", 10))
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        input_tab = ttk.Frame(tabs, padding=6)
        tabs.add(input_tab, text="Input")
        self.input_tree = self.make_tree(input_tab, ("pid", "arrival", "burst", "priority"),
                                         ("PID", "Arrival", "Burst", "Priority"), 90, 10)

    def make_tree(self, parent, columns, headings, first_width, height):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for i in range(len(columns)):
            tree.heading(columns[i], text=headings[i])
            if i == 0:
                tree.column(columns[i], width=first_width, anchor="w")
            else:
                tree.column(columns[i], width=90, anchor="e")
        tree.pack(fill=tk.X)
        return tree

    def browse(self):
        path = filedialog.askopenfilename(initialdir=os.path.join(HERE, "data"),
                                          filetypes=[("Process lists", "*.csv *.json"), ("All files", "*.*")])
        if path:
            self.load_file(path)

    def load_file(self, path):
        try:
            self.processes = load(path)
        except (ValueError, OSError) as e:
            messagebox.showerror("Could not load file", str(e))
            return
        self.file_label.config(text=os.path.basename(path))
        self.input_tree.delete(*self.input_tree.get_children())
        for p in self.processes:
            self.input_tree.insert("", tk.END, values=(p.pid, p.arrival, p.burst, p.priority))
        self.run()

    def save_chart(self):
        if len(self.results) == 0:
            messagebox.showinfo("Nothing to save", "Run a simulation first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".png", initialfile="schedule.png",
                                            filetypes=[("PNG image", "*.png")])
        if not path:
            return
        try:
            self.figure.savefig(path, dpi=150)
        except OSError as e:
            messagebox.showerror("Could not save chart", str(e))
            return
        self.status.config(text="Chart saved to " + os.path.basename(path), foreground="#1a5d1a")

    def export_table(self):
        if len(self.results) == 0:
            messagebox.showinfo("Nothing to export", "Run a simulation first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="comparison.csv",
                                            filetypes=[("CSV file", "*.csv")])
        if not path:
            return
        rows = comparison_rows(self.results)
        keys = ["algorithm", "avg_waiting", "avg_turnaround", "avg_response", "context_switches",
                "cs_time", "makespan", "utilization", "throughput"]
        try:
            with open(path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(keys)
                for r in rows:
                    line = []
                    for k in keys:
                        if k == "throughput":
                            line.append("%.3f" % r[k])
                        elif isinstance(r[k], float):
                            line.append("%.2f" % r[k])
                        else:
                            line.append(r[k])
                    writer.writerow(line)
        except OSError as e:
            messagebox.showerror("Could not export table", str(e))
            return
        self.status.config(text="Table exported to " + os.path.basename(path), foreground="#1a5d1a")

    def on_change(self, *args):
        self.schedule_run()

    def schedule_run(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
        self.pending = self.after(400, self.run)

    def read_settings(self):
        settings = {}
        for key in self.vars:
            try:
                settings[key] = int(self.vars[key].get())
            except (tk.TclError, ValueError):
                raise ValueError(key.replace("_", " ") + " must be a whole number")
        settings["mlfq_quanta"] = parse_quanta(self.mlfq_var.get())
        settings["priority_preemptive"] = self.preemptive_var.get()
        return settings

    def run(self):
        self.pending = None
        if len(self.processes) == 0:
            return
        selected = []
        for name in ALGORITHMS:
            if self.algo_vars[name].get():
                selected.append(name)
        if len(selected) == 0:
            self.status.config(text="Select at least one algorithm.", foreground="#a00")
            return
        try:
            self.results = run_all(self.processes, selected=selected, **self.read_settings())
        except ValueError as e:
            self.status.config(text="Error: " + str(e), foreground="#a00")
            return
        self.status.config(text="Ran " + str(len(self.results)) + " algorithm(s) on "
                           + str(len(self.processes)) + " processes.", foreground="#1a5d1a")
        self.refresh()

    def refresh(self):
        draw_gantt(self.results, self.ax_gantt)
        draw_metrics(self.results, self.ax_bars)
        self.figure.tight_layout()
        self.canvas.draw_idle()

        rows = comparison_rows(self.results)
        self.compare_tree.delete(*self.compare_tree.get_children())
        for r in rows:
            self.compare_tree.insert("", tk.END, values=(
                r["algorithm"], "%.2f" % r["avg_waiting"], "%.2f" % r["avg_turnaround"],
                "%.2f" % r["avg_response"], r["context_switches"], r["cs_time"], r["makespan"],
                "%.1f" % r["utilization"], "%.3f" % r["throughput"]))
        winner = best(rows)
        self.best_label.config(text="Best average waiting time: " + winner["algorithm"]
                               + " (%.2f)" % winner["avg_waiting"])

        labels = []
        for r in self.results:
            labels.append(r.label)
        old = self.detail_choice.current()
        self.detail_choice["values"] = labels
        if 0 <= old < len(labels):
            self.detail_choice.current(old)
        else:
            self.detail_choice.current(0)
        self.show_detail()

    def show_detail(self, event=None):
        index = self.detail_choice.current()
        if index < 0 or index >= len(self.results):
            return
        result = self.results[index]
        self.process_tree.delete(*self.process_tree.get_children())
        columns = self.process_tree["columns"]
        for r in process_metrics(result):
            values = []
            for c in columns:
                values.append(r[c])
            self.process_tree.insert("", tk.END, values=values)
        self.log_text.delete("1.0", tk.END)
        self.log_text.insert(tk.END, "\n".join(result.log))


def launch(path=None):
    app = SimulatorApp(path)
    app.mainloop()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        launch(sys.argv[1])
    else:
        launch()
