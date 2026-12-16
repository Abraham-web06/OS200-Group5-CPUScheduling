# Owner: Abraham Teye
from core.compare import format_table
from core.metrics import process_metrics
from core.process import CS, IDLE

PROCESS_COLUMNS = [
    ("PID", "pid", "{}"),
    ("Arrival", "arrival", "{}"),
    ("Burst", "burst", "{}"),
    ("Priority", "priority", "{}"),
    ("Start", "start", "{}"),
    ("Finish", "completion", "{}"),
    ("TAT", "turnaround", "{}"),
    ("WT", "waiting", "{}"),
    ("RT", "response", "{}"),
]


def text_gantt(result, max_width=100):
    rows = []
    top = "|"
    bottom = "0"
    for seg in result.gantt:
        if seg.pid == IDLE:
            name = "idle"
        elif seg.pid == CS:
            name = "cs"
        else:
            name = seg.pid
        label = str(seg.end)
        width = max(len(name) + 2, min(seg.length, 12), len(label) + 1)
        if len(top) + width + 1 > max_width and len(top) > 1:
            rows.append(top + "\n" + bottom)
            top = "|"
            bottom = str(seg.start)
        top += name.center(width) + "|"
        bar = len(top) - 1
        bottom += " " * (bar - len(bottom) - len(label) + 1) + label
    rows.append(top + "\n" + bottom)
    notes = []
    pids = [seg.pid for seg in result.gantt]
    if IDLE in pids:
        notes.append("idle = no process ready")
    if CS in pids:
        notes.append("cs = context switch")
    text = "\n\n".join(rows)
    if len(notes) > 0:
        text += "\n(" + ", ".join(notes) + ")"
    return text


def process_table(result):
    return format_table(process_metrics(result), PROCESS_COLUMNS)


def full_report(result, show_log=True):
    text = "=== " + result.label + " ===\n"
    if show_log:
        text += "Step-by-step:\n"
        for line in result.log:
            text += "  " + line + "\n"
    text += text_gantt(result) + "\n"
    text += process_table(result)
    return text
