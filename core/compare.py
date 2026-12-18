# Owner: Seth Nimako-Agyeman
from core.metrics import summary
from modules.module1_fcfs_sjf import fcfs, sjf, srtf
from modules.module2_rr_priority import priority, round_robin
from modules.module3_mlfq import mlfq

DEFAULTS = {
    "quantum": 4,
    "cs_cost": 0,
    "aging_interval": 5,
    "priority_preemptive": False,
    "mlfq_quanta": (4, 8, 0),
    "boost_period": 0,
}

ALGORITHMS = ["FCFS", "SJF", "SRTF", "RR", "Priority", "MLFQ"]


def run_one(name, processes, s):
    if name == "FCFS":
        return fcfs(processes, cs_cost=s["cs_cost"])
    if name == "SJF":
        return sjf(processes, cs_cost=s["cs_cost"])
    if name == "SRTF":
        return srtf(processes, cs_cost=s["cs_cost"])
    if name == "RR":
        return round_robin(processes, quantum=s["quantum"], cs_cost=s["cs_cost"])
    if name == "Priority":
        return priority(processes, aging_interval=s["aging_interval"],
                        preemptive=s["priority_preemptive"], cs_cost=s["cs_cost"])
    if name == "MLFQ":
        return mlfq(processes, quanta=s["mlfq_quanta"], boost_period=s["boost_period"],
                    cs_cost=s["cs_cost"])
    raise ValueError("unknown algorithm " + name + ", choose from " + ", ".join(ALGORITHMS))


def run_all(processes, selected=None, **params):
    settings = dict(DEFAULTS)
    for key in params:
        if key not in DEFAULTS:
            raise ValueError("unknown parameter: " + key + " (valid: " + ", ".join(sorted(DEFAULTS)) + ")")
        settings[key] = params[key]
    if not selected:
        selected = ALGORITHMS
    results = []
    for name in selected:
        results.append(run_one(name, processes, settings))
    return results


def comparison_rows(results):
    rows = []
    for r in results:
        rows.append(summary(r))
    return rows


def best(rows):
    winner = rows[0]
    for r in rows[1:]:
        if r["avg_waiting"] < winner["avg_waiting"] - 1e-9:
            winner = r
        elif abs(r["avg_waiting"] - winner["avg_waiting"]) < 1e-9 and r["avg_turnaround"] < winner["avg_turnaround"] - 1e-9:
            winner = r
    return winner


TABLE_COLUMNS = [
    ("Algorithm", "algorithm", "{}"),
    ("Avg WT", "avg_waiting", "{:.2f}"),
    ("Avg TAT", "avg_turnaround", "{:.2f}"),
    ("Avg RT", "avg_response", "{:.2f}"),
    ("Max WT", "max_waiting", "{}"),
    ("Switches", "context_switches", "{}"),
    ("CS time", "cs_time", "{}"),
    ("Makespan", "makespan", "{}"),
    ("CPU util %", "utilization", "{:.1f}"),
    ("Throughput", "throughput", "{:.3f}"),
]


def is_number(text):
    try:
        float(text)
        return True
    except ValueError:
        return False


def format_table(rows, columns):
    headers = []
    for c in columns:
        headers.append(c[0])
    cells = []
    for row in rows:
        line = []
        for header, key, fmt in columns:
            line.append(fmt.format(row[key]))
        cells.append(line)

    widths = []
    numeric = []
    for i in range(len(headers)):
        w = len(headers[i])
        all_numbers = len(cells) > 0
        for line in cells:
            w = max(w, len(line[i]))
            if not is_number(line[i]):
                all_numbers = False
        widths.append(w)
        numeric.append(all_numbers)

    def make_line(values):
        parts = []
        for i in range(len(values)):
            if numeric[i]:
                parts.append(values[i].rjust(widths[i]))
            else:
                parts.append(values[i].ljust(widths[i]))
        return "| " + " | ".join(parts) + " |"

    dashes = []
    for w in widths:
        dashes.append("-" * w)
    sep = "+-" + "-+-".join(dashes) + "-+"
    out = [sep, make_line(headers), sep]
    for line in cells:
        out.append(make_line(line))
    out.append(sep)
    return "\n".join(out)


def comparison_table(results):
    rows = comparison_rows(results)
    winner = best(rows)
    text = format_table(rows, TABLE_COLUMNS)
    text += "\nBest average waiting time: " + winner["algorithm"] + " (" + "{:.2f}".format(winner["avg_waiting"]) + ")"
    return text
