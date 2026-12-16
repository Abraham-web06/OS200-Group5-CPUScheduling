# Owner: Richard Odoom
import csv
import json
import os

from core.process import Process

COLUMN_NAMES = {
    "pid": "pid", "id": "pid", "name": "pid", "process": "pid",
    "arrival": "arrival", "arrival_time": "arrival", "at": "arrival",
    "burst": "burst", "burst_time": "burst", "bt": "burst",
    "priority": "priority", "prio": "priority",
}


def to_int(value):
    if isinstance(value, bool):
        raise ValueError("expected a whole number")
    if isinstance(value, int):
        return value
    number = float(str(value).strip())
    if not number.is_integer():
        raise ValueError(str(value) + " is not a whole number")
    return int(number)


def make_process(row, where):
    data = {}
    for key, value in row.items():
        if key is None:
            continue
        name = COLUMN_NAMES.get(str(key).strip().lower())
        if name is not None:
            data[name] = value
    for needed in ["pid", "arrival", "burst"]:
        if needed not in data or str(data[needed]).strip() == "":
            raise ValueError(where + ": missing " + needed)
    priority = data.get("priority", 0)
    if priority is None or str(priority).strip() == "":
        priority = 0
    try:
        return Process(str(data["pid"]).strip(), to_int(data["arrival"]),
                       to_int(data["burst"]), to_int(priority))
    except ValueError as e:
        raise ValueError(where + ": " + str(e))


def load_csv(path):
    lines = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for line in f:
            if line.strip() != "" and not line.strip().startswith("#"):
                lines.append(line)
    processes = []
    row_number = 2
    for row in csv.DictReader(lines):
        processes.append(make_process(row, os.path.basename(path) + " row " + str(row_number)))
        row_number += 1
    return processes


def load_json(path):
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("processes")
    if not isinstance(data, list):
        raise ValueError(os.path.basename(path) + ": expected a list of processes")
    processes = []
    for i in range(len(data)):
        processes.append(make_process(data[i], os.path.basename(path) + " item " + str(i + 1)))
    return processes


def load(path):
    name = os.path.basename(path)
    if path.lower().endswith(".csv"):
        processes = load_csv(path)
    elif path.lower().endswith(".json"):
        processes = load_json(path)
    else:
        raise ValueError("unsupported file type, use .csv or .json")
    if len(processes) == 0:
        raise ValueError(name + ": no processes found")
    ids = []
    for p in processes:
        if p.pid in ids:
            raise ValueError(name + ": duplicate process id " + p.pid)
        ids.append(p.pid)
    return processes
