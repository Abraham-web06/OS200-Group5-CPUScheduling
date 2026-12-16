# Owner: Richard Odoom
import argparse
import sys

from core.compare import ALGORITHMS, DEFAULTS, comparison_table, format_table, run_all
from core.display import full_report
from core.loader import load
from modules.module3_mlfq import context_switch_study, parse_quanta

HELP_TEXT = """Change parameters by typing name=value (you can type several):
  quantum=4         Round Robin time quantum
  cs=1              context-switch cost (all algorithms)
  aging=5           priority aging interval (0 = off)
  preemptive=yes    preemptive priority (yes/no)
  mlfq=4,8,0        MLFQ quanta per level (last 0 = FCFS)
  boost=20          MLFQ priority boost period (0 = off)
  algo=RR,MLFQ      algorithms to run (all = every algorithm)
  file=data/x.csv   load another input file
Commands: log, plot, help, q"""


def make_parser():
    parser = argparse.ArgumentParser(description="CPU scheduling simulator")
    parser.add_argument("file", nargs="?", help="process list (.csv or .json)")
    parser.add_argument("--quantum", "-q", type=int, default=DEFAULTS["quantum"])
    parser.add_argument("--cs", type=int, default=DEFAULTS["cs_cost"])
    parser.add_argument("--aging", type=int, default=DEFAULTS["aging_interval"])
    parser.add_argument("--preemptive-priority", action="store_true")
    parser.add_argument("--mlfq", default="4,8,0")
    parser.add_argument("--boost", type=int, default=DEFAULTS["boost_period"])
    parser.add_argument("--algo", nargs="+", choices=ALGORITHMS)
    parser.add_argument("--log", action="store_true")
    parser.add_argument("--plot", action="store_true")
    parser.add_argument("--save-plot", metavar="PNG")
    parser.add_argument("--cs-study", action="store_true")
    parser.add_argument("--interactive", "-i", action="store_true")
    parser.add_argument("--gui", action="store_true")
    return parser


def simulate(processes, settings, selected, show_log):
    results = run_all(processes, selected=selected, **settings)
    for r in results:
        print(full_report(r, show_log))
        print()
    print("=== Comparison (same input for every algorithm) ===")
    print(comparison_table(results))
    return results


def print_settings(path, settings, selected):
    quanta = ",".join(str(q) for q in settings["mlfq_quanta"])
    algos = "all"
    if selected:
        algos = ",".join(selected)
    print()
    print("Input: " + path + " | quantum=" + str(settings["quantum"]) + " cs=" + str(settings["cs_cost"])
          + " aging=" + str(settings["aging_interval"]) + " preemptive=" + str(settings["priority_preemptive"])
          + " mlfq=" + quanta + " boost=" + str(settings["boost_period"]) + " algo=" + algos)
    print()


def apply_change(token, state):
    name, _, value = token.partition("=")
    name = name.strip().lower()
    value = value.strip()
    settings = state["settings"]
    if name == "quantum" or name == "q":
        settings["quantum"] = int(value)
    elif name == "cs":
        settings["cs_cost"] = int(value)
    elif name == "aging":
        settings["aging_interval"] = int(value)
    elif name == "preemptive":
        settings["priority_preemptive"] = value.lower() in ["yes", "y", "true", "1", "on"]
    elif name == "mlfq":
        settings["mlfq_quanta"] = parse_quanta(value)
    elif name == "boost":
        settings["boost_period"] = int(value)
    elif name == "algo":
        names = [x.strip() for x in value.split(",") if x.strip() != ""]
        if len(names) == 0 or names == ["all"]:
            state["selected"] = None
        else:
            state["selected"] = names
    elif name == "file":
        state["processes"] = load(value)
        state["path"] = value
    else:
        raise ValueError("unknown parameter " + name + " (type help)")


def interactive(state):
    print(HELP_TEXT)
    while True:
        print_settings(state["path"], state["settings"], state["selected"])
        results = None
        try:
            results = simulate(state["processes"], state["settings"], state["selected"], state["log"])
        except ValueError as e:
            print("Error: " + str(e))
        while True:
            try:
                line = input("\nchange> ").strip()
            except EOFError:
                return
            if line in ["q", "quit", "exit"]:
                return
            if line == "help":
                print(HELP_TEXT)
                continue
            if line == "log":
                state["log"] = not state["log"]
                break
            if line == "plot":
                if results:
                    from core.visual import show_window
                    show_window(results)
                continue
            if line == "":
                break
            try:
                for token in line.split():
                    apply_change(token, state)
                break
            except ValueError as e:
                print("Error: " + str(e))


def main():
    args = make_parser().parse_args()
    if args.gui:
        from gui import launch
        launch(args.file)
        return 0
    if not args.file:
        make_parser().print_help()
        return 1
    try:
        settings = {
            "quantum": args.quantum,
            "cs_cost": args.cs,
            "aging_interval": args.aging,
            "priority_preemptive": args.preemptive_priority,
            "mlfq_quanta": parse_quanta(args.mlfq),
            "boost_period": args.boost,
        }
        processes = load(args.file)
        if args.interactive:
            state = {"processes": processes, "path": args.file, "settings": settings,
                     "selected": args.algo, "log": args.log}
            interactive(state)
            return 0
        print_settings(args.file, settings, args.algo)
        results = simulate(processes, settings, args.algo, args.log)
        if args.cs_study:
            print()
            print("=== Context-switch cost study (Module 3) ===")
            study_settings = dict(settings)
            del study_settings["cs_cost"]
            rows = context_switch_study(processes, **study_settings)
            columns = [("CS cost", "cs_cost", "{}"), ("Algorithm", "algorithm", "{}"),
                       ("Switches", "switches", "{}"), ("Avg TAT", "avg_turnaround", "{:.2f}"),
                       ("Avg WT", "avg_waiting", "{:.2f}"), ("CPU util %", "utilization", "{:.1f}")]
            print(format_table(rows, columns))
        if args.plot or args.save_plot:
            from core.visual import show_window
            show_window(results, args.save_plot)
    except (ValueError, OSError) as e:
        print("Error: " + str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
