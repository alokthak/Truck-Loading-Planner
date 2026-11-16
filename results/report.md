# Truck-loading experiments

## Recommendation

Use **A* with the capacity-aware slot bound** when arrivals are known and the instance is small enough for exact search. It matched uniform-cost search in all 42 scenario–seed cases and reduced median expansions on every scenario. Use weighted A* when a faster approximate plan is worth a possible objective gap. For an online dispatch centre, arrivals would need to be forecast or handled with a rolling horizon that commits only the next dispatch. The benchmark assumes the arrival schedule is known.

## State-space formulation

A state consists of the current time, the sorted times when trucks become available, and the IDs of packages still to be dispatched. The arrivals and destinations are fixed input. Trucks that are already idle share the current time as their availability, so exchanging identical truck labels gives the same state.

A successor either dispatches a feasible batch or waits to the next arrival or return. Dispatching fully determines each delivery and the return time, so the edge charges the sum of delivery-minus-arrival times for that batch. A wait edge costs zero because the waiting time is accounted for later, when those packages are assigned to a trip. A goal has no unassigned packages. Within an interval with no arrivals or returns, advancing a departure to the beginning of the interval keeps the same batch feasible, weakly improves delivery times, and frees the truck no later. This allows the search to skip intermediate clock ticks.

For a fixed fleet size, minimizing total latency also minimizes mean latency. The outer search compares fleet sizes in increasing order and adds the weighted fleet charge. The sum of direct travel times is a latency lower bound for any fleet. Once the fleet charge plus that bound cannot beat the current best objective, larger fleets can be skipped.

### Heuristics

- **Release bound.** For each remaining package, pretend it can independently use the first available truck as soon as it has arrived. Add its direct travel time. This ignores competition for seats, extra truck trips, and any rehandling.
- **Slot bound.** Give each truck one independent slot per unit of capacity, each initially ready when the truck is ready. A slot takes one package and becomes available again after twice the closest remaining destination distance. A real schedule can be translated into this relaxation by placing the packages of each trip on distinct slots of its truck. Those slots can all recycle by the truck's real return time. Dropping the requirement that the slots travel together can only improve the objective.
- **Why the slot calculation works.** All slot jobs have the same turnaround. Start the earliest released remaining package on the earliest free slot, at the later of release and slot readiness. A later-starting schedule can move its first job to that earlier slot and exchange the two slots' future schedules if needed. Swapping package identities so the earlier release goes first preserves both releases. Repeating the exchange gives the greedy slot schedule with minimum sum of start times. Add direct travel and subtract each arrival to get the latency bound. It is at least the release bound because slots can only get later after a package is assigned.

Both A* variants prioritize accrued cost plus the lower bound and reopen states reached with a lower accrued cost. Weighted A* doubles the slot estimate in the queue priority, which can return a suboptimal plan.

### Hand trace

With one truck of capacity two and packages `(arrival=0, destination=3)` and `(arrival=1, destination=1)`, immediate dispatch sends the first package at time 0 and the second at time 6. Delivery times are 3 and 7, giving latencies 3 and 6. Waiting one tick lets both share a trip, delivers them at times 4 and 2, and gives latencies 4 and 1. This is how waiting can improve the objective even though it delays one package.

## Method

Each row below aggregates six seeded instances. The four base workloads cover 6 to 9 packages, arrival windows of 2 to 20 ticks, and destination ranges of 3 to 6 stops. Three variants reuse the medium-staggered inputs to isolate rehandling and fleet price. Capacity is three and the delay weight is one throughout. The baseline fleet weight is two. All five planners received each case, for **210 planner runs**.

An expansion is a non-goal state processed for successors. Greedy counts the states where it applies its single chosen rule. Timing, generated nodes, selected fleet sizes, trip counts and total latency are available in the CSVs. The objective gap compares each plan with uniform-cost search on that same instance. Wall-clock measurements are from Python 3.9.6 on macOS arm64 and depend on machine load.

## Results

| Scenario | UCS median expanded | A* release | A* slots | Weighted A* slots | Greedy median gap | Weighted A* median / worst gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Small staggered | 1,368.5 | 21 | 15.5 | 11.5 | 6.83% | 2.36% / 14.81% |
| Medium staggered | 39,826 | 160.5 | 95.5 | 39.5 | 12.50% | 3.96% / 10.94% |
| Large burst | 124,951 | 587.5 | 161.5 | 41.5 | 12.56% | 0.00% / 4.60% |
| Large spread | 7,583.5 | 29 | 25.5 | 18 | 18.29% | 0.00% / 9.62% |
| FIFO rehandling | 51,275.5 | 242.5 | 162.5 | 56.5 | 12.13% | 3.50% / 13.04% |
| Low fleet weight | 39,826 | 160.5 | 100 | 47.5 | 10.17% | 4.26% / 9.43% |
| High fleet weight | 11,185.5 | 82 | 40.5 | 30 | 12.92% | 0.00% / 12.90% |

![Log-scale comparison of median expansions for uniform-cost search and the two exact A* variants](expansions.svg)

- **Bursts make capacity matter.** A burst creates many simultaneous batch choices. In that scenario, accounting for slot competition reduced median expansions from 587.5 to 161.5 relative to the release bound. With arrivals spread out, the same change reduced the median from 29 to 25.5. Those scenarios also differ in their destination range, so this comparison does not isolate arrival density.
- **Weighted search is faster in node count and sometimes misses a better schedule.** It matched the exact objective in 17 of 42 cases. Its worst tested gap was 14.81%, versus 40.58% for the immediate-dispatch greedy planner. Greedy evaluates very few states because it commits to a single action whenever a truck is idle.
- **Fleet price changes the preferred plan.** On the same medium-staggered inputs, increasing fleet weight from one to five reduced the median exact fleet from two trucks to one and increased median mean latency from 4.19 to 7.56 ticks.
- **Door constraints can change dispatch even when no blockers are moved in the optimal plan.** In the medium seed-7 case, the baseline put two destination-5 packages and one destination-2 package on the same trip, sorted for access. Under FIFO rehandling, the best plan split the long and short deliveries into separate trips and incurred zero moves of blockers. Mean latency still rose from 3.50 to 3.625 ticks. Across the six paired medium cases, the median exact mean latency rose from 4.19 to 4.75.

## Limits worth remembering

When many packages arrive together, a state with `w` waiting packages generates up to the sum of the binomial coefficients from batch size one through truck capacity. The offline planner cannot know future releases in live operation. Unit volumes, equal truck capacities and a straight outward route make the present state representation sufficient. Heterogeneous volumes would require a load-feasibility constraint, and branching routes or delivery windows would make trip timing depend on a route choice as well as batch membership.

- [Per-instance runs](runs.csv)
- [Aggregate results and timings](summary.csv)
- [Reproduction command](../README.md)
