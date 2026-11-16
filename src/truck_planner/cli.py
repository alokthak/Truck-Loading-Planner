"""Plan a dispatch instance from seeded data or a JSON package list."""

import argparse
import json
from pathlib import Path

from .instances import generate
from .model import Package, Problem
from .search import ALGORITHMS, solve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help='JSON list of {"arrival": 0, "destination": 2} objects')
    parser.add_argument("--algorithm", choices=ALGORITHMS, default="astar-slots")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--packages", type=int, default=8)
    parser.add_argument("--arrival-window", type=int, default=8)
    parser.add_argument("--destinations", type=int, default=5)
    parser.add_argument("--capacity", type=int, default=3)
    parser.add_argument("--max-fleet", type=int)
    parser.add_argument("--fleet-weight", type=int, default=2)
    parser.add_argument("--delay-weight", type=int, default=1)
    parser.add_argument("--rehandle-time", type=int, default=0)
    args = parser.parse_args()
    try:
        if args.input:
            raw = json.loads(args.input.read_text(encoding="utf-8"))
            packages = tuple(Package(**row) for row in raw)
        else:
            packages = generate(args.seed, args.packages, args.arrival_window, args.destinations)
        problem = Problem(packages, args.capacity, args.fleet_weight, args.delay_weight, args.rehandle_time)
        plan = solve(problem, args.algorithm, args.max_fleet)
    except (OSError, TypeError, ValueError) as error:
        parser.error(str(error))

    print("Packages (ID, arrival, destination)")
    for index, package in enumerate(packages):
        print(f"  {index}: {package.arrival}, {package.destination}")
    average = plan.total_latency / len(packages)
    objective = problem.scaled_objective(plan.fleet, plan.total_latency) / len(packages)
    print(f"Fleet {plan.fleet} | average delivery time {average:.2f} | objective {objective:.2f}")
    print(f"Expanded {plan.expanded} | generated {plan.generated}")
    available = [0] * plan.fleet
    for trip in plan.trips:
        truck = next(i for i, ready in enumerate(available) if ready <= trip.depart)
        available[truck] = trip.return_at
        print(f"  truck {truck + 1} at {trip.depart}: load {trip.load}, "
              f"deliveries {trip.deliveries}, return {trip.return_at}, rehandles {trip.rehandles}")


if __name__ == "__main__":
    main()
