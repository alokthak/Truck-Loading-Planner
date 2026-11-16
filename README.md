# Truck Loading Planner

Plan which packages to put on each truck and when to dispatch it. This CSE643 Assignment 1 project compares state-space search methods for a dispatch centre on a single highway. It minimizes a weighted sum of fleet size and mean time from package arrival to delivery.

## Run a plan

The project uses Python 3.9+ and the standard library. Run from the repository root on macOS or Linux:

```sh
PYTHONPATH=src python3 -m truck_planner.cli --seed 7 --packages 8 --algorithm astar-slots
PYTHONPATH=src python3 -m truck_planner.cli --input example.json --rehandle-time 2
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 experiments/run_experiments.py --output /tmp/truck-planner-results
```

Use `python3 -m pip install -e .` if you want the installed `truck-planner` command. The [sample input](example.json) is a JSON array of packages with integer arrival times and positive integer destinations. The printed plan shows truck assignments, departures, load order from the unloading door inward, deliveries, and return times. Use `--help` to see the objective weights, capacity, and fleet limit.

## Model

- The input is a finite set of unit-sized packages with a known arrival schedule. Every truck has the same capacity and is initially idle. Truck IDs are interchangeable until a trip is printed.
- The depot is at distance zero. A truck visits the destinations in its load in increasing distance order and then returns empty. Travel takes one tick per distance unit. Base loading and unloading time is zero.
- At a dispatch event the planner chooses any nonempty batch of waiting packages up to capacity. Several idle trucks may depart at the same time. Packages can stay at the depot until a later event. The base model lets the depot sort a batch by destination before dispatch.
- With `--rehandle-time T` for positive `T`, the oldest loaded package is closest to the unloading door, with input order breaking arrival ties. A package blocking access to a delivery at a stop is moved aside and restored once at that stop, costing `T` ticks. The penalty delays deliveries at that stop and downstream stops and extends the return time.
- The objective is `fleet_weight × trucks + delay_weight × mean delivery time`. Fleet count is the number assigned, including trucks that happen to be idle. Use `--max-fleet` for a fixed availability limit. The default compares fleet sizes and prefers the smaller fleet on exact ties.

## Algorithms

| Algorithm | Decision rule |
| --- | --- |
| Greedy | Immediately dispatch the oldest available batch when an idle truck is available. |
| Uniform-cost search | Expand states in order of accrued total delivery latency. |
| A* with release bound | Add the earliest independent delivery time for each remaining package, relaxing capacity and competition for trucks. |
| A* with slot bound | Account for relaxed capacity by giving each truck independent package slots that recycle after the shortest possible trip. |
| Weighted A* | Give the slot bound twice its ordinary weight. This trades exactness for potentially less search. |

The fixed-fleet state tracks the clock, sorted truck availability times, and package IDs still to be dispatched. Once a trip is chosen, its timeline is determined and its package delays can be charged immediately. Edges either dispatch a batch or wait until the next arrival or truck return. The solver keeps the best known accrued cost per state.

See the [experiment report](results/report.md) for the comparison, the argument for the lower bounds, and the assumptions to recall for the in-class assessment.
