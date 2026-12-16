# Owner: Abraham Teye
from core.process import CS, IDLE, ScheduleResult, Segment


class Timeline:
    def __init__(self, cs_cost=0):
        if not isinstance(cs_cost, int) or cs_cost < 0:
            raise ValueError("context-switch cost must be a whole number >= 0")
        self.cs_cost = cs_cost
        self.gantt = []
        self.events = []
        self.switches = 0
        self.last = None

    def note(self, t, message):
        self.events.append((t, len(self.events), message))

    def run(self, pid, start, end):
        if end <= start:
            return
        if len(self.gantt) > 0 and self.gantt[-1].pid == pid and self.gantt[-1].end == start:
            start = self.gantt.pop().start
        self.gantt.append(Segment(pid, start, end))
        self.last = pid

    def idle(self, start, end):
        if end <= start:
            return
        self.gantt.append(Segment(IDLE, start, end))
        self.note(start, "CPU idle until t=" + str(end) + " (" + str(end - start) + " units, no process ready)")
        self.last = None

    def dispatch(self, pid, t):
        if self.last == pid:
            return t
        if self.last is not None:
            self.switches += 1
            if self.cs_cost > 0:
                self.gantt.append(Segment(CS, t, t + self.cs_cost))
                self.note(t, "context switch " + self.last + " -> " + pid + " (+" + str(self.cs_cost) + ")")
                t = t + self.cs_cost
            self.last = None
        self.note(t, "dispatch " + pid)
        return t

    def complete(self, pid, t):
        self.note(t, pid + " completes")

    def result(self, algorithm, processes, **params):
        log = []
        for t, order, message in sorted(self.events):
            log.append("t=" + str(t).rjust(4) + ": " + message)
        params["cs_cost"] = self.cs_cost
        return ScheduleResult(algorithm, list(processes), list(self.gantt), log, self.switches, params)


class ArrivalFeed:
    def __init__(self, processes, timeline):
        if len(processes) == 0:
            raise ValueError("no processes to schedule")
        self.waiting = sorted(processes, key=lambda p: p.arrival)
        self.timeline = timeline

    def admit(self, t):
        arrived = []
        while len(self.waiting) > 0 and self.waiting[0].arrival <= t:
            p = self.waiting.pop(0)
            self.timeline.note(p.arrival, p.pid + " arrives (burst=" + str(p.burst) + ", priority=" + str(p.priority) + ")")
            arrived.append(p)
        return arrived

    def next_time(self):
        if len(self.waiting) == 0:
            return None
        return self.waiting[0].arrival


def input_order(processes):
    order = {}
    for i in range(len(processes)):
        order[processes[i].pid] = i
    return order
