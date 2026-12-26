# Build a shared-resource map

Give each resource a key with environment, physical target, pool or partition and scope. Two instances may own independent pools feeding one database. Identical configuration names across services do not establish shared ownership. Distinguish confirmed edges from inferred routing.

| Resource and scope | Producers and competing users | Demand per operation | Limits and protection | Waiting or failure evidence |
| --- | --- | --- | --- | --- |
| Record the actual pool, executor, table/key range, host, queue, cache, quota or network bottleneck | Include jobs, retries, exports and other tenants | Count visits, bytes, service or hold seconds | Record effective bounds, reservations, admission and timeout | Cite source or mark unknown |

1. Invert the per-operation traces into this map. Record who holds one resource while waiting for another. Check cycles, starvation and priority inversion. Trace both demand generation and the user-visible effects on a different path.
2. For each high-impact path, write the initiating condition, resource occupied, competing operation, observed or expected signal and guardrail. If the resource is isolated, narrow the claim to a verified common downstream target. Avoid attributing slow requests to a shared class alone.
3. Compare mixed traffic with endpoints tested alone at the same per-endpoint arrival rates. Keep one victim workload constant and vary the suspected driver. Collect waiting time separately from execution. Identify a result that would disprove interference.
4. Aggregate demand once for each physical resource. Avoid counting a consumer both as independent incoming traffic and as children of the same requests. Distinguish per-replica queues from global downstream limits.
5. Check temporal overlap with scheduled work, cold start, cache expiry, deployment overlap, noisy tenants and backlog replay. Compare steady operation, saturation and recovery. Report the next likely bottleneck after each proposed change.

A worked hypothetical: export and profile lookup borrow from the same pool. A slow export sink increases export checkout time only if the connection remains held during output. Trace release relative to the first and last output bytes. With fixed lookup traffic, vary sink delay. Rising checkout duration, pending borrowers and lookup acquire time with flat lookup SQL time support interference. Release before writing or stable acquire time weakens that mechanism.
