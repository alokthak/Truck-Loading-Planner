"""Compare dispatch policies on the same seeded workloads."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median
from time import perf_counter

from plot import write_plot

from truck_planner.instances import generate
from truck_planner.model import Problem
from truck_planner.search import ALGORITHMS, solve


# (package count, arrival window, destination range, fleet weight, rehandle time)
SCENARIOS = {
    "small staggered": (6, 6, 4, 2, 0),
    "medium staggered": (8, 8, 6, 2, 0),
    "large burst": (9, 2, 6, 2, 0),
    "large spread": (9, 20, 3, 2, 0),
    "FIFO rehandling": (8, 8, 6, 2, 2),
    "low fleet weight": (8, 8, 6, 1, 0),
    "high fleet weight": (8, 8, 6, 5, 0),
}


def experiment(seeds):
    rows = []
    for label, (count, window, destinations, fleet_weight, handling) in SCENARIOS.items():
        print(f"Running {label}", flush=True)
        for seed in seeds:
            packages = generate(seed, count, window, destinations)
            problem = Problem(packages, capacity=3, fleet_weight=fleet_weight, rehandle_time=handling)
            optimum = None
            for algorithm in ALGORITHMS:
                start = perf_counter()
                plan = solve(problem, algorithm)
                ms = (perf_counter() - start) * 1000
                scaled = problem.scaled_objective(plan.fleet, plan.total_latency)
                if algorithm == "ucs":
                    optimum = scaled
                if algorithm.startswith("astar") and scaled != optimum:
                    raise RuntimeError(f"Exact planners disagree on {label}, seed {seed}")
                rows.append(dict(
                    scenario=label, seed=seed, packages=count, arrival_window=window, destinations=destinations,
                    capacity=problem.capacity, fleet_weight=fleet_weight, rehandle_time=handling,
                    instance=" ".join(f"{p.arrival}:{p.destination}" for p in packages),
                    algorithm=algorithm, fleet=plan.fleet, trips=len(plan.trips),
                    rehandles=sum(trip.rehandles for trip in plan.trips), total_latency=plan.total_latency,
                    mean_latency=f"{plan.total_latency / count:.4f}",
                    scaled_cost=scaled, objective=f"{scaled / count:.4f}",
                    expanded=plan.expanded, generated=plan.generated, milliseconds=f"{ms:.4f}",
                ))
    return rows


def summarize(rows):
    groups = defaultdict(list)
    exact = {}
    for row in rows:
        groups[row["scenario"], row["algorithm"]].append(row)
        if row["algorithm"] == "ucs":
            exact[row["scenario"], row["seed"]] = row["scaled_cost"]
    summary = []
    for (scenario, algorithm), group in groups.items():
        gaps = [r["scaled_cost"] / exact[scenario, r["seed"]] - 1 for r in group]
        summary.append(dict(
            scenario=scenario, algorithm=algorithm, cases=len(group),
            exact_matches=sum(gap == 0 for gap in gaps),
            median_gap_pct=f"{100 * median(gaps):.2f}",
            max_gap_pct=f"{100 * max(gaps):.2f}",
            median_fleet=median(r["fleet"] for r in group),
            median_mean_latency=f"{median(float(r['mean_latency']) for r in group):.2f}",
            median_objective=f"{median(float(r['objective']) for r in group):.2f}",
            median_expanded=median(r["expanded"] for r in group),
            median_ms=f"{median(float(r['milliseconds']) for r in group):.2f}",
        ))
    return summary


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results"))
    parser.add_argument("--seeds", nargs="+", type=int, default=(4, 7, 12, 19, 25, 31))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = experiment(args.seeds)
    write_csv(args.output / "runs.csv", rows)
    summary = summarize(rows)
    write_csv(args.output / "summary.csv", summary)
    write_plot(args.output / "expansions.svg", summary)


if __name__ == "__main__":
    main()
