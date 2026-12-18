# Owner: Seth Nimako-Agyeman
from core.metrics import process_metrics, summary, validate
from core.process import Process


def procs(*rows):
    return [Process(*row) for row in rows]


def gantt(result):
    return [tuple(seg) for seg in result.gantt]


def waits(result):
    validate(result)
    return {r["pid"]: r["waiting"] for r in process_metrics(result)}


def avg_wait(result):
    validate(result)
    return summary(result)["avg_waiting"]
