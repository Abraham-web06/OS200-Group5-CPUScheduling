# Owner: Abraham Teye
from core.timeline import ArrivalFeed, Timeline


def parse_quanta(text):
    text = str(text).replace(" ", ",")
    values = []
    for part in text.split(","):
        part = part.strip()
        if part == "":
            continue
        if not part.isdigit():
            raise ValueError("MLFQ quanta must be whole numbers separated by commas, got '" + part + "'")
        values.append(int(part))
    return tuple(values)


def check_quanta(quanta):
    quanta = tuple(quanta)
    if len(quanta) == 0:
        raise ValueError("MLFQ needs at least one level")
    for i in range(len(quanta)):
        if not isinstance(quanta[i], int) or quanta[i] < 0:
            raise ValueError("MLFQ quanta must be whole numbers >= 0")
        if quanta[i] == 0 and i != len(quanta) - 1:
            raise ValueError("only the last MLFQ level can have quantum 0 (FCFS)")
    return quanta


def mlfq(processes, quanta=(4, 8, 0), boost_period=0, cs_cost=0):
    quanta = check_quanta(quanta)
    if not isinstance(boost_period, int) or boost_period < 0:
        raise ValueError("boost period must be a whole number >= 0 (0 = off)")
    levels = len(quanta)
    tl = Timeline(cs_cost)
    feed = ArrivalFeed(processes, tl)
    queues = []
    for i in range(levels):
        queues.append([])
    level = {}
    remaining = {}
    for p in processes:
        remaining[p.pid] = p.burst
    current = None
    used = 0
    next_boost = boost_period

    def admit(now):
        for p in feed.admit(now):
            level[p.pid] = 0
            queues[0].append(p)

    t = 0
    done = 0
    while done < len(processes):
        admit(t)

        if boost_period > 0 and t >= next_boost:
            while next_boost <= t:
                next_boost += boost_period
            moved = False
            for lv in range(1, levels):
                while len(queues[lv]) > 0:
                    p = queues[lv].pop(0)
                    level[p.pid] = 0
                    queues[0].append(p)
                    moved = True
            if current is not None and level[current.pid] > 0:
                level[current.pid] = 0
                used = 0
                moved = True
            if moved:
                tl.note(t, "priority boost: every process moved to level 0")

        if current is not None:
            higher_waiting = False
            for lv in range(level[current.pid]):
                if len(queues[lv]) > 0:
                    higher_waiting = True
            if higher_waiting:
                tl.note(t, current.pid + " (level " + str(level[current.pid]) + ") preempted by a higher level")
                queues[level[current.pid]].append(current)
                current = None
                used = 0

        if current is None:
            top = None
            for lv in range(levels):
                if len(queues[lv]) > 0:
                    top = lv
                    break
            if top is None:
                next_t = feed.next_time()
                tl.idle(t, next_t)
                t = next_t
                continue
            current = queues[top].pop(0)
            used = 0
            t = tl.dispatch(current.pid, t)
            if quanta[top] > 0:
                tl.note(t, current.pid + " runs at level " + str(top) + " (quantum " + str(quanta[top]) + ")")
            else:
                tl.note(t, current.pid + " runs at level " + str(top) + " (FCFS, no quantum)")
            admit(t)

        tl.run(current.pid, t, t + 1)
        t += 1
        used += 1
        remaining[current.pid] -= 1
        quantum = quanta[level[current.pid]]
        if remaining[current.pid] == 0:
            tl.complete(current.pid, t)
            current = None
            done += 1
        elif quantum > 0 and used >= quantum:
            new_level = min(level[current.pid] + 1, levels - 1)
            tl.note(t, current.pid + " used its full quantum (" + str(quantum) + ") at level "
                    + str(level[current.pid]) + " -> level " + str(new_level))
            level[current.pid] = new_level
            admit(t)
            queues[new_level].append(current)
            current = None

    quanta_text = []
    for q in quanta:
        quanta_text.append(str(q))
    if boost_period > 0:
        return tl.result("MLFQ", processes, quanta="/".join(quanta_text), boost=boost_period)
    return tl.result("MLFQ", processes, quanta="/".join(quanta_text))


def context_switch_study(processes, costs=(0, 1, 2, 3), **params):
    from core.compare import run_all
    from core.metrics import summary

    rows = []
    for cost in costs:
        settings = dict(params)
        settings["cs_cost"] = cost
        for result in run_all(processes, **settings):
            s = summary(result)
            rows.append({
                "cs_cost": cost,
                "algorithm": result.algorithm,
                "switches": s["context_switches"],
                "avg_turnaround": s["avg_turnaround"],
                "avg_waiting": s["avg_waiting"],
                "utilization": s["utilization"],
            })
    return rows
