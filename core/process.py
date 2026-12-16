# Owner: Richard Odoom
from dataclasses import dataclass, field
from typing import NamedTuple

IDLE = "IDLE"
CS = "CS"


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int
    priority: int = 0

    def __post_init__(self):
        if self.pid == "" or self.pid == IDLE or self.pid == CS:
            raise ValueError("invalid process id: " + str(self.pid))
        if self.arrival < 0:
            raise ValueError(self.pid + ": arrival time cannot be negative")
        if self.burst <= 0:
            raise ValueError(self.pid + ": burst time must be at least 1")
        if self.priority < 0:
            raise ValueError(self.pid + ": priority cannot be negative")


class Segment(NamedTuple):
    pid: str
    start: int
    end: int

    @property
    def length(self):
        return self.end - self.start


@dataclass
class ScheduleResult:
    algorithm: str
    processes: list
    gantt: list
    log: list = field(default_factory=list)
    context_switches: int = 0
    params: dict = field(default_factory=dict)

    @property
    def label(self):
        parts = []
        for key, value in self.params.items():
            if key != "cs_cost":
                parts.append(key + "=" + str(value))
        if len(parts) == 0:
            return self.algorithm
        return self.algorithm + " (" + ", ".join(parts) + ")"
