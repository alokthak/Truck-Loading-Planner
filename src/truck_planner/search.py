"""Fleet selection, graph search, and admissible remaining-latency bounds."""

from dataclasses import dataclass
from heapq import heapify, heappop, heappush, heapreplace
from itertools import count

from .model import Trip, dispatch, initial_state, latency, successors


ALGORITHMS = ("greedy", "ucs", "astar-release", "astar-slots", "weighted-slots")


def release_bound(problem, state):
    """Give every remaining package independent access to the first truck."""
    first = state.ready[0]
    return sum(max(0, first - problem.packages[p].arrival) + problem.packages[p].destination
               for p in state.remaining)


def slot_bound(problem, state):
    """Relax trucks into independent package slots with minimum turnaround."""
    if not state.remaining:
        return 0
    packages = [problem.packages[p] for p in state.remaining]
    period = 2 * min(package.destination for package in packages)
    width = min(problem.capacity, len(packages))
    slots = [ready for ready in state.ready for _ in range(width)]
    heapify(slots)
    total = 0
    for package in sorted(packages, key=lambda p: p.arrival):
        depart = max(package.arrival, slots[0])
        total += depart - package.arrival + package.destination
        heapreplace(slots, depart + period)
    return total


@dataclass(frozen=True)
class Plan:
    fleet: int
    total_latency: int
    trips: tuple[Trip, ...]
    expanded: int
    generated: int


def greedy(problem, fleet):
    """Send the oldest available packages as soon as a truck is free."""
    state = initial_state(problem, fleet)
    trips = []
    cost = expanded = 0
    while state.remaining:
        expanded += 1
        waiting = [p for p in state.remaining if problem.packages[p].arrival <= state.time]
        if waiting and state.ready[0] == state.time:
            batch = tuple(sorted(waiting, key=lambda p: (problem.packages[p].arrival, p))[:problem.capacity])
            state, trip = dispatch(problem, state, batch)
            cost += latency(problem, trip)
            trips.append(trip)
        else:
            state, _ = next(successors(problem, state))
    return Plan(fleet, cost, tuple(trips), expanded, expanded + 1)


def graph_search(problem, fleet, algorithm):
    heuristics = {
        "ucs": (None, 0), "astar-release": (release_bound, 1),
        "astar-slots": (slot_bound, 1), "weighted-slots": (slot_bound, 2),
    }
    heuristic, weight = heuristics[algorithm]
    start = initial_state(problem, fleet)
    serial = count()
    frontier = [(weight * heuristic(problem, start) if heuristic else 0, 0, next(serial), start, ())]
    best = {start: 0}
    expanded, generated = 0, 1
    while frontier:
        _, negative_cost, _, state, trips = heappop(frontier)
        cost = -negative_cost
        if cost != best[state]:
            continue
        if not state.remaining:
            return Plan(fleet, cost, trips, expanded, generated)
        expanded += 1
        for child, trip in successors(problem, state):
            child_cost = cost + latency(problem, trip) if trip else cost
            if child in best and child_cost >= best[child]:
                continue
            best[child] = child_cost
            remaining = heuristic(problem, child) if heuristic else 0
            path = trips + (trip,) if trip else trips
            heappush(frontier, (child_cost + weight * remaining, -child_cost, next(serial), child, path))
            generated += 1
    raise RuntimeError("No feasible plan")


def solve(problem, algorithm="astar-slots", max_fleet=None):
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    if max_fleet is not None and max_fleet < 1:
        raise ValueError("Fleet limit must be positive")
    limit = len(problem.packages) if max_fleet is None else min(max_fleet, len(problem.packages))
    winner = None
    expanded = generated = 0
    direct = sum(p.destination for p in problem.packages)
    for fleet in range(1, limit + 1):
        lower = problem.scaled_objective(fleet, direct)
        if winner and lower >= problem.scaled_objective(winner.fleet, winner.total_latency):
            break
        plan = greedy(problem, fleet) if algorithm == "greedy" else graph_search(problem, fleet, algorithm)
        if winner is None or problem.scaled_objective(plan.fleet, plan.total_latency) < problem.scaled_objective(
                winner.fleet, winner.total_latency):
            winner = plan
        expanded += plan.expanded
        generated += plan.generated
    return Plan(winner.fleet, winner.total_latency, winner.trips, expanded, generated)
