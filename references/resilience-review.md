# Trace slowdown, failure and recovery

Choose one plausible failure at a time. Follow detection, waiting, release, propagation, service to competing requests, user outcome and recovery. Distinguish a fast refusal from accepting work and responding slowly.

1. Build a deadline timeline for gateway, worker queue, pool acquisition, SQL, downstream connection and response, retries, serialization and return. Include backoff. Identify work continuing after the caller abandons it. Verify whether cancellation reaches the actual worker or database.
2. Count attempts at each layer including the first. Three total attempts at each of two nested layers can cause up to nine downstream attempts per original operation if all branches exhaust their budgets. Check retriable conditions, jitter, rate limits, remaining deadlines and idempotency. Use observed attempt counts for expected demand.
3. Identify what remains scarce during a wait, where queues grow, and whether one traffic class can consume all slots. Trace fallback capacity, overload rejection, admission control, bulkheads, circuit breakers and recovery probes. Verify whether an isolation mechanism protects the true shared limit.
4. For writes, identify the state after a timeout before or after commit. Check lost acknowledgements, duplicate side effects, deduplication lifetime, ordering, partial completion and user-visible reconciliation. Avoid adding retries without checking these outcomes.
5. During recovery, account for new requests, queued work, replay, reconnects and cache refill. Inspect rate of successful completion, backlog age, duplicate suppression and recovery of unaffected paths. Explain when a change shifts cost to another tier.

Prioritize concrete interactions. For example, a cache outage can increase datastore reads only on paths that actually fall back. Use observed hit ratio and per-miss work or retain symbolic terms. Confirm coalescing, stale serving and rejection before estimating the impact.
