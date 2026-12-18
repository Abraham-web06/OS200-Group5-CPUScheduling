# Owner: Seth Nimako-Agyeman
from core.process import CS, IDLE


def process_metrics(result):
    first_start = {}
    completion = {}
    for seg in result.gantt:
        if seg.pid == IDLE or seg.pid == CS:
            continue
        if seg.pid not in first_start:
            first_start[seg.pid] = seg.start
        completion[seg.pid] = seg.end
    rows = []
    for p in result.processes:
        turnaround = completion[p.pid] - p.arrival
        rows.append({
            "pid": p.pid,
            "arrival": p.arrival,
            "burst": p.burst,
            "priority": p.priority,
            "start": first_start[p.pid],
            "completion": completion[p.pid],
            "turnaround": turnaround,
            "waiting": turnaround - p.burst,
            "response": first_start[p.pid] - p.arrival,
        })
    return rows


def summary(result):
    rows = process_metrics(result)
    n = len(rows)
    total_wait = 0
    total_tat = 0
    total_resp = 0
    max_wait = 0
    for r in rows:
        total_wait += r["waiting"]
        max_wait = max(max_wait, r["waiting"])
        total_tat += r["turnaround"]
        total_resp += r["response"]
    makespan = 0
    cs_time = 0
    for seg in result.gantt:
        makespan = max(makespan, seg.end)
        if seg.pid == CS:
            cs_time += seg.length
    busy = 0
    for p in result.processes:
        busy += p.burst
    return {
        "algorithm": result.label,
        "avg_waiting": total_wait / n,
        "avg_turnaround": total_tat / n,
        "avg_response": total_resp / n,
        "max_waiting": max_wait,
        "context_switches": result.context_switches,
        "cs_time": cs_time,
        "makespan": makespan,
        "utilization": 100.0 * busy / makespan,
        "throughput": n / makespan,
    }


def validate(result):
    t = 0
    ran = {}
    arrival = {}
    for p in result.processes:
        ran[p.pid] = 0
        arrival[p.pid] = p.arrival
    for seg in result.gantt:
        if seg.start != t:
            raise AssertionError("gap or overlap at t=" + str(t))
        if seg.end <= seg.start:
            raise AssertionError("empty segment " + str(seg))
        if seg.pid != IDLE and seg.pid != CS:
            if seg.start < arrival[seg.pid]:
                raise AssertionError(seg.pid + " runs before it arrives")
            ran[seg.pid] += seg.length
        t = seg.end
    for p in result.processes:
        if ran[p.pid] != p.burst:
            raise AssertionError(p.pid + " ran " + str(ran[p.pid]) + " units but burst is " + str(p.burst))
