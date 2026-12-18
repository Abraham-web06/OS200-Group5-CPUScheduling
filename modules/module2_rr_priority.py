# Owner: Seth Nimako-Agyeman
from core.timeline import ArrivalFeed, Timeline, input_order


def round_robin(processes, quantum=4, cs_cost=0):
    if not isinstance(quantum, int) or quantum < 1:
        raise ValueError("time quantum must be a whole number >= 1")
    tl = Timeline(cs_cost)
    feed = ArrivalFeed(processes, tl)
    remaining = {}
    for p in processes:
        remaining[p.pid] = p.burst
    queue = feed.admit(0)
    t = 0
    done = 0
    while done < len(processes):
        if len(queue) == 0:
            next_t = feed.next_time()
            tl.idle(t, next_t)
            t = next_t
            queue.extend(feed.admit(t))
            continue
        p = queue.pop(0)
        t = tl.dispatch(p.pid, t)
        queue.extend(feed.admit(t))
        run_time = min(quantum, remaining[p.pid])
        tl.run(p.pid, t, t + run_time)
        t = t + run_time
        remaining[p.pid] -= run_time
        queue.extend(feed.admit(t))
        if remaining[p.pid] == 0:
            if run_time < quantum:
                tl.note(t, p.pid + " used " + str(run_time) + " of its " + str(quantum) + "-unit quantum, CPU released early")
            tl.complete(p.pid, t)
            done += 1
        else:
            tl.note(t, "quantum expired for " + p.pid + " (remaining " + str(remaining[p.pid]) + "), back of queue")
            queue.append(p)
    return tl.result("RR", processes, q=quantum)


def priority(processes, aging_interval=0, preemptive=False, cs_cost=0):
    if not isinstance(aging_interval, int) or aging_interval < 0:
        raise ValueError("aging interval must be a whole number >= 0 (0 = off)")
    tl = Timeline(cs_cost)
    feed = ArrivalFeed(processes, tl)
    order = input_order(processes)
    remaining = {}
    effective = {}
    waited = {}
    for p in processes:
        remaining[p.pid] = p.burst
        effective[p.pid] = p.priority
        waited[p.pid] = 0
    ready = []
    current = None

    def highest():
        top = ready[0]
        for p in ready:
            if (effective[p.pid], p.arrival, order[p.pid]) < (effective[top.pid], top.arrival, order[top.pid]):
                top = p
        return top

    def age(units, now):
        if aging_interval == 0:
            return
        for p in ready:
            if p is current:
                continue
            waited[p.pid] += units
            while waited[p.pid] >= aging_interval:
                waited[p.pid] -= aging_interval
                if effective[p.pid] > 0:
                    effective[p.pid] -= 1
                    tl.note(now, p.pid + " aged: priority " + str(effective[p.pid] + 1) + " -> " + str(effective[p.pid]))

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
        chosen = current
        if chosen is None:
            chosen = highest()
        elif preemptive:
            top = highest()
            if effective[top.pid] < effective[current.pid]:
                tl.note(t, top.pid + " (priority " + str(effective[top.pid]) + ") preempts "
                        + current.pid + " (priority " + str(effective[current.pid]) + ")")
                chosen = top
        if chosen is not current:
            current = chosen
            waited[current.pid] = 0
            start = tl.dispatch(current.pid, t)
            age(start - t, start)
            t = start
            ready.extend(feed.admit(t))
        tl.run(current.pid, t, t + 1)
        t += 1
        remaining[current.pid] -= 1
        age(1, t)
        if remaining[current.pid] == 0:
            ready.remove(current)
            tl.complete(current.pid, t)
            current = None
            done += 1
    if preemptive:
        name = "Priority-P"
    else:
        name = "Priority"
    return tl.result(name, processes, aging=aging_interval)
