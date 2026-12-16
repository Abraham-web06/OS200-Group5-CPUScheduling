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
