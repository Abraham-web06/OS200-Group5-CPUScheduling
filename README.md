# OS200 CPU Scheduling Simulator

**Group project, Operating Systems, Valley View University, Fall 2026**
**Option 1: CPU scheduling simulator (Python)**

The simulator reads a list of processes from a CSV or JSON file. It runs FCFS, SJF, SRTF,
Round Robin, Priority (with aging) and MLFQ on the **same input**, and shows the following:

- a step-by-step event log (arrivals, dispatches, preemptions, aging, demotions, completions)
- a Gantt chart for every algorithm, as text in the terminal and as a matplotlib chart
- a per-process table (start, finish, turnaround, waiting and response time)
- **one comparison table** of average waiting, turnaround and response time, context switches,
  CPU utilization and throughput, with the best algorithm named
- a context-switch cost study (Module 3)

You can change every parameter while the program is running, from the GUI or from the
interactive CLI.

## Module owners

| Member         | Module   | Algorithms                                      | Shared work                                   |
|----------------|----------|-------------------------------------------------|-----------------------------------------------|
| Richard Odoom  | Module 1 | FCFS, SJF, SRTF                                 | Process class and input loading (`core/process.py`, `core/loader.py`), command-line program and live parameter changes (`main.py`), README, test data `basic.csv` |
| Seth Agyemang  | Module 2 | Round Robin (set quantum), Priority with aging  | Metrics and comparison table (`core/metrics.py`, `core/compare.py`), shared tests (`tests/test_core.py`, `tests/helpers.py`), test data `same_arrival.json`, `starvation.csv` |
| Abraham Teye   | Module 3 | MLFQ, context-switch cost                       | Timeline and context switches (`core/timeline.py`), Gantt charts and GUI (`core/visual.py`, `core/display.py`, `gui.py`), test data `edge_case.csv`, report assembly |

Each member writes the report section for their own module. Every source file names its
owner at the top.

## Install

You need Python 3.9 or newer. Tkinter comes with the standard Windows and macOS installers.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

## Run

```bash
python main.py data/basic.csv                      # all algorithms + comparison table
python main.py data/basic.csv --log                # with the step-by-step log
python main.py data/basic.csv --quantum 2 --cs 1   # change the RR quantum and context-switch cost
python main.py data/edge_case.csv --algo RR MLFQ --plot   # selected algorithms + chart window
python main.py data/basic.csv --cs-study           # Module 3: effect of context-switch cost
python main.py data/basic.csv --interactive        # change parameters live, e.g. "quantum=2 cs=1"
python main.py --gui                               # graphical interface (or: python gui.py)
```

| Option | Meaning | Default |
|---|---|---|
| `--quantum N` | Round Robin time quantum | 4 |
| `--cs N` | context-switch cost, applied to **every** algorithm | 0 |
| `--aging N` | priority aging interval (0 = off) | 5 |
| `--preemptive-priority` | preemptive instead of non-preemptive priority | off |
| `--mlfq 4,8,0` | MLFQ quantum per level (last level 0 = FCFS) | 4,8,0 |
| `--boost N` | MLFQ priority-boost period (0 = off) | 0 |
| `--algo ...` | run only some of: FCFS SJF SRTF RR Priority MLFQ | all |
| `--save-plot file.png` | save the chart instead of opening a window | |

In the **GUI**, changing any spinbox, checkbox or the MLFQ field reruns every selected
algorithm automatically. The tabs show the Gantt charts with a metrics bar chart, the
comparison table, the step-by-step log with per-process metrics for each algorithm, and
the input data.

## Test

```bash
python -m unittest discover -v
```

Each module has unit tests that check hand-worked answers from class:

- `tests/test_module1.py`: the FCFS 24/3/3 example (average WT 17), the SJF 6/8/7/3 example
  (average WT 7), the SRTF example (average WT 6.5), idle gap and tie-breaking.
- `tests/test_module2.py`: the RR q=4 example (average WT 5.67), the priority example
  (average WT 8.2), aging changing the order, aging preventing starvation, and preemption.
- `tests/test_module3.py`: MLFQ demotion through 3 levels, preemption by a new arrival,
  priority boost, the FCFS example with context-switch cost 1, and the cost study.
- `tests/test_core.py`: loader (CSV = JSON, bad input rejected), metric formulas, and every
  data file running through every algorithm.

## Input files

CSV needs a header row; `priority` is optional and `#` lines are comments:

```csv
pid,arrival,burst,priority
P1,0,8,3
P2,1,4,1
```

JSON can be a list or `{"processes": [...]}` with the same field names. All times must be
whole numbers, and bursts must be at least 1.

| File | Purpose |
|---|---|
| `data/basic.csv` | mixed arrival times, used for the main comparison |
| `data/same_arrival.json` | every process arrives at t=0 (the textbook priority example) |
| `data/edge_case.csv` | **edge case**: CPU idle before the first arrival, a second idle gap, identical arrivals, bursts of 1 (try `--quantum 10`, larger than every burst) |
| `data/starvation.csv` | priority starvation: compare `--aging 0` with `--aging 2` |

## Agreed conventions (tie-breaking and rules)

The unit tests depend on these rules, so they are fixed for the whole group.

1. **Equal arrival times:** the order in the input file wins (stable sort).
2. **SJF/SRTF:** shortest (remaining) burst first, then earlier arrival, then input order.
   SRTF preempts only for a *strictly* shorter remaining time.
3. **Priority:** a **lower number means higher priority**. Ties go to the earlier arrival,
   then input order. Non-preemptive by default.
4. **Aging:** every `aging` time units a process waits in the ready queue, its priority
   number drops by 1 (minimum 0). The wait counter resets when the process is dispatched,
   and the aged priority is kept.
5. **Round Robin:** when a quantum expires at time t, processes that arrived at or before t
   join the queue *before* the preempted process.
6. **MLFQ:** new processes enter level 0. Using a whole quantum moves a process down one
   level. A higher-level arrival preempts a lower-level process, which goes to the back of
   its queue with a fresh quantum. A boost moves every process back to level 0.
7. **Context switch:** this happens when the CPU goes directly from one process to a
   *different* process. The first dispatch, and a dispatch after idle time, are not
   switches. Each switch costs `cs` time units and shows as a red **CS** block.
8. **Metrics:** TAT = completion − arrival, WT = TAT − burst, RT = first run − arrival,
   CPU utilization = total burst ÷ makespan, throughput = processes ÷ makespan.

## Design

Every algorithm takes a `list[Process]` and returns a `ScheduleResult`. The result holds a
Gantt list of `Segment(pid, start, end)`, with `IDLE` and `CS` as special pids, plus the
step log. Metrics, the comparison table and the charts read only that output, so all three
modules plug into the same code. Preemptive algorithms are simulated one time unit at a
time. Shared helpers in `core/timeline.py` handle Gantt merging, idle time and
context-switch cost in the same way for every algorithm.

```
OS200-Group5-CPUScheduling/
├── main.py              CLI (also --interactive and --gui)
├── gui.py               Tkinter + matplotlib interface
├── core/
│   ├── process.py       Process, Segment, ScheduleResult
│   ├── loader.py        CSV / JSON input
│   ├── timeline.py      Gantt building, context switches, arrival feed
│   ├── metrics.py       per-process and average metrics, validation
│   ├── compare.py       run every algorithm, comparison table
│   ├── display.py       text Gantt chart and tables
│   └── visual.py        matplotlib Gantt and bar charts
├── modules/
│   ├── module1_fcfs_sjf.py
│   ├── module2_rr_priority.py
│   └── module3_mlfq.py
├── tests/
├── data/
└── report/
```

## Use of AI tools

*(Fill this in for the report, as the brief requires. Describe honestly what was generated
or assisted by AI, what you changed, and how you checked it. Every member must be able to
explain all of the code live.)*
