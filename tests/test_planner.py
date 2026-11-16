import unittest
from functools import lru_cache

from truck_planner.instances import generate
from truck_planner.model import Package, Problem, State, initial_state, latency, make_trip, successors
from truck_planner.search import graph_search, release_bound, slot_bound, solve


class PlannerTests(unittest.TestCase):
    def test_order_and_rehandling(self):
        packages = (Package(0, 4), Package(0, 1), Package(0, 1))
        sorted_trip = make_trip(Problem(packages, 3, 1), 2, (0, 1, 2))
        self.assertEqual(sorted_trip.load, (1, 2, 0))
        self.assertEqual(sorted_trip.deliveries, ((1, 3), (2, 3), (0, 6)))
        fifo = make_trip(Problem(packages, 3, 1, rehandle_time=2), 2, (0, 1, 2))
        self.assertEqual(fifo.load, (0, 1, 2))
        self.assertEqual(fifo.deliveries, ((1, 5), (2, 5), (0, 8)))
        self.assertEqual((fifo.return_at, fifo.rehandles), (12, 1))

    def test_fleet_cost_changes_choice(self):
        packages = (Package(0, 2), Package(0, 2))
        self.assertEqual(solve(Problem(packages, 1, 1)).fleet, 2)
        self.assertEqual(solve(Problem(packages, 1, 3)).fleet, 1)

    def test_wait_for_future_package_beats_immediate_dispatch(self):
        problem = Problem((Package(0, 3), Package(1, 1)), 2, 0)
        optimal = solve(problem, max_fleet=1)
        self.assertEqual(optimal.total_latency, 5)
        self.assertEqual(optimal.trips[0].depart, 1)
        self.assertGreater(solve(problem, "greedy", 1).total_latency, 5)

    def test_slot_bound_accounts_for_capacity(self):
        problem = Problem((Package(0, 4),) * 3, 1, 0)
        state = initial_state(problem, 1)
        self.assertEqual(release_bound(problem, state), 12)
        self.assertEqual(slot_bound(problem, state), 36)

    def test_exact_searches_agree_and_outputs_are_feasible(self):
        for seed in range(12):
            problem = Problem(generate(seed, 5, 5, 4), 2, 2, rehandle_time=seed % 2)
            for fleet in (1, 2):
                exact = graph_search(problem, fleet, "ucs")
                for algorithm in ("astar-release", "astar-slots", "weighted-slots"):
                    plan = graph_search(problem, fleet, algorithm)
                    if algorithm != "weighted-slots":
                        self.assertEqual(plan.total_latency, exact.total_latency)
                    else:
                        self.assertGreaterEqual(plan.total_latency, exact.total_latency)
                    available = [0] * fleet
                    delivered = []
                    for trip in plan.trips:
                        self.assertLessEqual(len(trip.load), problem.capacity)
                        self.assertTrue(all(problem.packages[p].arrival <= trip.depart for p in trip.load))
                        truck = next(i for i, ready in enumerate(available) if ready <= trip.depart)
                        available[truck] = trip.return_at
                        delivered.extend(trip.deliveries)
                    self.assertEqual(sorted(p for p, _ in delivered), list(range(5)))
                    self.assertEqual(sum(t - problem.packages[p].arrival for p, t in delivered), plan.total_latency)

    def test_event_search_matches_unit_time_oracle(self):
        packages = (Package(0, 3), Package(2, 2), Package(3, 1), Package(5, 3))
        for rehandle_time in (0, 2):
            problem = Problem(packages, 2, 0, rehandle_time=rehandle_time)

            @lru_cache(None)
            def oracle(state):
                if not state.remaining:
                    return 0
                if state.time == 20:
                    return float("inf")
                time = state.time + 1
                waiting = State(time, tuple(max(time, ready) for ready in state.ready), state.remaining)
                return min(
                    [oracle(waiting)] + [
                        latency(problem, trip) + oracle(child)
                        for child, trip in successors(problem, state) if trip is not None
                    ]
                )

            self.assertEqual(graph_search(problem, 1, "ucs").total_latency,
                             oracle(initial_state(problem, 1)))

    def test_wait_jumps_to_next_event(self):
        problem = Problem((Package(2, 3), Package(4, 1)), 2, 0)
        states = list(successors(problem, initial_state(problem, 1)))
        self.assertEqual([s.time for s, _ in states], [2, 4])
        self.assertEqual(states[1][0].ready, (4,))


if __name__ == "__main__":
    unittest.main()
