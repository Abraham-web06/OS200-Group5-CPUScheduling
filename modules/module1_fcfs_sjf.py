# Owner: Richard Odoom
from core.timeline import ArrivalFeed, Timeline, input_order


def fcfs(processes, cs_cost=0):
    tl = Timeline(cs_cost)
    feed = ArrivalFeed(processes, tl)
    ready = []
    t = 0
    done = 0
    while done < len(processes):
        ready.extend(feed.admit(t))
        if len(ready) == 0:
            next_t = feed.next_time()
            tl.idle(t, next_t)
            t = next_t
            continue
        p = ready.pop(0)
        t = tl.dispatch(p.pid, t)
        tl.run(p.pid, t, t + p.burst)
        t = t + p.burst
        tl.complete(p.pid, t)
        done += 1
    return tl.result("FCFS", processes)


def sjf(processes, cs_cost=0):
    tl = Timeline(cs_cost)
    feed = ArrivalFeed(processes, tl)
    order = input_order(processes)
    ready = []
    t = 0
    done = 0
    while done < len(processes):
        ready.extend(feed.admit(t))
        if len(ready) == 0:
            next_t = feed.next_time()
            tl.idle(t, next_t)
            t = next_t
            continue
        shortest = ready[0]
        for p in ready:
            if (p.burst, p.arrival, order[p.pid]) < (shortest.burst, shortest.arrival, order[shortest.pid]):
                shortest = p
        ready.remove(shortest)
        tl.note(t, "pick " + shortest.pid + ": shortest burst (" + str(shortest.burst) + ") of " + str(len(ready) + 1) + " ready")
        t = tl.dispatch(shortest.pid, t)
        tl.run(shortest.pid, t, t + shortest.burst)
        t = t + shortest.burst
        tl.complete(shortest.pid, t)
        done += 1
    return tl.result("SJF", processes)


def srtf(processes, cs_cost=0):
    tl = Timeline(cs_cost)
    feed = ArrivalFeed(processes, tl)
    order = input_order(processes)
    remaining = {}
    for p in processes:
        remaining[p.pid] = p.burst
    ready = []
    current = None
    t = 0
    done = 0
    while done < len(processes):
        ready.extend(feed.admit(t))
        if len(ready) == 0:
            next_t = feed.next_time()
            tl.idle(t, next_t)
            t = next_t
            current = None
            continue
        best = ready[0]
        for p in ready:
            if (remaining[p.pid], p.arrival, order[p.pid]) < (remaining[best.pid], best.arrival, order[best.pid]):
                best = p
        if current is not None and remaining[current.pid] <= remaining[best.pid]:
            best = current
        if best is not current:
            if current is not None:
                tl.note(t, best.pid + " (remaining " + str(remaining[best.pid]) + ") preempts "
                        + current.pid + " (remaining " + str(remaining[current.pid]) + ")")
            current = best
            t = tl.dispatch(current.pid, t)
            ready.extend(feed.admit(t))
        tl.run(current.pid, t, t + 1)
        t += 1
        remaining[current.pid] -= 1
        if remaining[current.pid] == 0:
            ready.remove(current)
            tl.complete(current.pid, t)
            current = None
            done += 1
    return tl.result("SRTF", processes)
