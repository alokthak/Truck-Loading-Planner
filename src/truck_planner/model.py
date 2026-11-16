"""Discrete-event dispatch model with identical trucks on one highway."""

from dataclasses import dataclass
from itertools import combinations
from typing import Tuple


@dataclass(frozen=True)
class Package:
    arrival: int
    destination: int

    def __post_init__(self):
        if type(self.arrival) is not int or type(self.destination) is not int or self.arrival < 0 or self.destination < 1:
            raise ValueError("Package arrivals must be nonnegative integers and destinations positive integers")


@dataclass(frozen=True)
class Problem:
    packages: Tuple[Package, ...]
    capacity: int
    fleet_weight: int
    delay_weight: int = 1
    rehandle_time: int = 0

    def __post_init__(self):
        if not self.packages or self.capacity < 1:
            raise ValueError("Provide at least one package and a positive capacity")
        if self.fleet_weight < 0 or self.delay_weight < 1 or self.rehandle_time < 0:
            raise ValueError("Invalid objective weights or rehandle time")

    def scaled_objective(self, fleet, latency):
        return self.fleet_weight * fleet * len(self.packages) + self.delay_weight * latency


@dataclass(frozen=True)
class State:
    time: int
    ready: Tuple[int, ...]
    remaining: Tuple[int, ...]


@dataclass(frozen=True)
class Trip:
    depart: int
    load: Tuple[int, ...]  # IDs from the unloading door inward
    deliveries: Tuple[Tuple[int, int], ...]  # (package ID, absolute delivery time)
    return_at: int
    rehandles: int


def initial_state(problem, fleet):
    start = min(package.arrival for package in problem.packages)
    return State(start, (start,) * fleet, tuple(range(len(problem.packages))))


def make_trip(problem, depart, batch):
    packages = problem.packages
    if problem.rehandle_time:
        load = tuple(sorted(batch, key=lambda p: (packages[p].arrival, p)))
    else:
        load = tuple(sorted(batch, key=lambda p: (packages[p].destination, p)))
    remaining = list(load)
    deliveries = []
    delay = rehandles = 0
    for stop in sorted({packages[p].destination for p in load}):
        last = max(i for i, p in enumerate(remaining) if packages[p].destination == stop)
        blockers = sum(packages[p].destination != stop for p in remaining[:last])
        rehandles += blockers
        delay += blockers * problem.rehandle_time
        deliveries.extend((p, depart + stop + delay) for p in remaining
                          if packages[p].destination == stop)
        remaining = [p for p in remaining if packages[p].destination != stop]
    return Trip(depart, load, tuple(deliveries), depart + 2 * stop + delay, rehandles)


def latency(problem, trip):
    return sum(time - problem.packages[p].arrival for p, time in trip.deliveries)


def dispatch(problem, state, batch):
    trip = make_trip(problem, state.time, batch)
    remaining = tuple(p for p in state.remaining if p not in batch)
    ready = tuple(sorted(state.ready[1:] + (trip.return_at,)))
    return State(state.time, ready, remaining), trip


def successors(problem, state):
    waiting = tuple(p for p in state.remaining if problem.packages[p].arrival <= state.time)
    if state.ready[0] == state.time:
        for size in range(1, min(len(waiting), problem.capacity) + 1):
            for batch in combinations(waiting, size):
                yield dispatch(problem, state, batch)

    events = [ready for ready in state.ready if ready > state.time]
    events.extend(problem.packages[p].arrival for p in state.remaining
                  if problem.packages[p].arrival > state.time)
    if events:
        time = min(events)
        yield State(time, tuple(max(time, ready) for ready in state.ready), state.remaining), None
