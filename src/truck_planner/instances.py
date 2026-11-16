"""Seeded workloads with a controllable arrival window and destination range."""

from random import Random

from .model import Package


def generate(seed, count, window, destinations):
    if count < 1 or window < 0 or destinations < 1:
        raise ValueError("Require count >= 1, window >= 0, and destinations >= 1")
    rng = Random(seed)
    arrivals = sorted(rng.randint(0, window) for _ in range(count))
    return tuple(Package(arrival, rng.randint(1, destinations)) for arrival in arrivals)
