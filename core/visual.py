# Owner: Abraham Teye
from core.metrics import summary
from core.process import CS, IDLE

IDLE_COLOR = "#d9d9d9"
CS_COLOR = "#b22222"


def pid_colors(results):
    from matplotlib import colormaps
    cmap = colormaps["tab20"]
    colors = {}
    if len(results) > 0:
        i = 0
        for p in results[0].processes:
            colors[p.pid] = cmap(i % 20)
            i += 1
    return colors


def draw_gantt(results, ax):
    ax.clear()
    colors = pid_colors(results)
    n = len(results)
    makespan = 1
    for row in range(n):
        result = results[row]
        y = n - 1 - row
        for seg in result.gantt:
            makespan = max(makespan, seg.end)
            if seg.pid == IDLE:
                ax.broken_barh([(seg.start, seg.length)], (y - 0.35, 0.7),
                               facecolors=IDLE_COLOR, edgecolor="grey", hatch="//")
            elif seg.pid == CS:
                ax.broken_barh([(seg.start, seg.length)], (y - 0.35, 0.7),
                               facecolors=CS_COLOR, edgecolor="black", linewidth=0.6)
            else:
                ax.broken_barh([(seg.start, seg.length)], (y - 0.35, 0.7),
                               facecolors=colors[seg.pid], edgecolor="black", linewidth=0.6)
                ax.text(seg.start + seg.length / 2, y, seg.pid, ha="center",
                        va="center", fontsize=8, clip_on=True)
    labels = []
    for r in reversed(results):
        labels.append(r.label)
    ax.set_yticks(range(n))
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlim(0, makespan)
    if makespan <= 30:
        ax.set_xticks(range(0, makespan + 1))
    else:
        from matplotlib.ticker import MaxNLocator
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.tick_params(axis="x", labelsize=8)
    ax.set_xlabel("time")
    ax.grid(axis="x", linestyle=":", alpha=0.6)
    ax.set_title("Gantt charts", fontsize=10)
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=IDLE_COLOR, edgecolor="grey", hatch="//", label="CPU idle"),
               Patch(facecolor=CS_COLOR, edgecolor="black", label="context switch")]
    ax.legend(handles=handles, fontsize=7, loc="upper right", bbox_to_anchor=(1, 1.13), ncol=2, frameon=False)


def draw_metrics(results, ax):
    ax.clear()
    rows = []
    for r in results:
        rows.append(summary(r))
    keys = [("avg_waiting", "Avg waiting"), ("avg_turnaround", "Avg turnaround"),
            ("avg_response", "Avg response")]
    width = 0.8 / len(keys)
    top = 1
    for i in range(len(keys)):
        key, label = keys[i]
        xs = []
        values = []
        for j in range(len(rows)):
            xs.append(j + (i - 1) * width)
            values.append(rows[j][key])
            top = max(top, rows[j][key])
        ax.bar(xs, values, width, label=label)
    names = []
    for r in rows:
        names.append(r["algorithm"])
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels(names, fontsize=8, rotation=15)
    ax.set_ylabel("time units")
    ax.set_ylim(0, top * 1.3)
    ax.legend(fontsize=8, ncol=3, loc="upper center")
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.set_title("Comparison of average times (lower is better)", fontsize=10)


def show_window(results, save_to=None):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 1, figsize=(11, 7.5), gridspec_kw={"height_ratios": [3, 2]})
    draw_gantt(results, axes[0])
    draw_metrics(results, axes[1])
    fig.tight_layout()
    if save_to:
        fig.savefig(save_to, dpi=120)
        print("Chart saved to " + save_to)
    else:
        plt.show()
