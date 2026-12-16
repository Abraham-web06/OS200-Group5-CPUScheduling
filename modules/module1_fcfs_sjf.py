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
