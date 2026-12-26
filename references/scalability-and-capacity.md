# Change one driver, then combine realistic peaks

Start with the actual workload and objectives. Where missing, use symbolic relationships or clearly labelled sensitivity cases. Choose only scenarios relevant to the operation. Do not imply the test was run.

| Change | Keep separate | What to inspect |
| --- | --- | --- |
| 10× offered traffic | Mix, payload, cache state, replica count | Demand by tier, queues, rejection, completed throughput and p99 |
| 100× stored data | Fixed response size versus larger result | Selectivity, plans, scan work, index and cache working set |
| 10× overlapping work | Arrival rate versus longer service time, hot versus disjoint keys | Lock queues, pool checkout, retained bytes and admission |
| 30 days of operation | Stable load versus growing state | Retained objects, disk growth, leak rate, cleanup and backlog |
| Dependency slowdown or outage | Delay versus errors, warm versus empty cache | Occupied slots, timeout budget, retries, fallback demand |
| Replica change or rolling release | Local pools versus shared ceilings | Aggregate configured maximum, actual checkout, connections during overlap |
| Recovery | Fresh demand versus accumulated work | Replay rate, backlog age, drain time, duplicate effects |

Check units and limiting constraints. Convert active users to arrivals only with a supported session model. For a closed population with one outstanding request per user and mean think time Z, throughput is approximately users / (mean response time + Z). For independent arrivals use measured arrival rates, including bursts. Keep background work explicit.

At fixed mix and stable per-operation demand, a first bound on throughput for resource j is (available capacity − background demand) / weighted demand per operation, in compatible units. Take the lowest applicable bound and identify missing constraints. Allow for skew, failure reserves and workload variability. Never call this sustainable SLO capacity until validated under representative traffic.

For replicas, sum the configured maxima across pools, workers and overlapping versions for a potential ceiling. Distinguish proxy client connections from server connections. Verify actual limits, reserved capacity and peak use. Consider moving load, reducing demand and limiting concurrency before resizing.

For a backlog B and constant service rate μ above incoming rate λ, approximate drain time as B/(μ−λ). If μ ≤ λ, the backlog cannot drain under the assumed mix. Check retries and fresh work separately.
