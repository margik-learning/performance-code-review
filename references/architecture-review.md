# Review architecture against a workload

Start from the highest-value user journey, latency or freshness objective and correctness guarantees. Use verified deployment and configuration where available. Mark intended architecture separately from observed paths. Trace both synchronous completion and deferred obligations.

- **Entry and routing.** Check request and response size, gateway and application deadlines, ingress buffering, workers, rate limits, load balance, affinity, regional hops and cancellation propagation. Trace a slow client to the resources it holds.
- **Service boundaries.** Count serialized remote calls, fan-out, connection setup, serialization, repeated data movement, per-hop queues and wait-for-all joins. Compare critical-path reduction with increased parallel demand. Locate shared failure domains across apparently independent services.
- **Compute and deployment.** Check replica counts, autoscaling signals and lag, startup work, readiness, connection creation, cold caches, rolling overlap, drain deadlines and retry on termination. Compare CPU quotas and throttling with actual execution. Account for host contention and shared network/storage.
- **Data and consistency.** Identify data ownership, transaction boundary, hot partitions, stale reads, idempotency, duplicate processing, ordering and the visibility of partial writes. Preserve invariants across changes in service boundaries.
- **Caches.** Check key dimensions including tenant and permission scope, size bounds, eviction, cache miss work, invalidation, expiry alignment, cold-start demand, stampede protection and cache outage fallback. Inspect which path serves stale data and for how long.
- **Async work.** Trace enqueue and commit order, worker concurrency, retries, delivery acknowledgements, backlogs, retention, poison messages, replay, storage growth and completion visibility. Measure user acknowledgement and eventual completion separately.

For proposed designs, attach each concern to a named component, edge or missing contract. Explain which assumption would change the recommendation. Compare the smallest viable change with the existing design at the same load, consistency, availability and operating cost. Include the new bottleneck and the metric that would justify revisiting the decision. Avoid prescribing technology changes solely by pattern name.
