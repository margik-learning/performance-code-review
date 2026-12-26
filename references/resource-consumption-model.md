# Quantify demand without inventing measurements

Set a boundary and time window. Use a rate r_i of operations of class i per second reaching that boundary. Separate arrivals, accepted work, completions, rejections and retries. Use workload-weighted means over comparable populations. Give units and the source of each input. Keep unknowns symbolic. A capacity calculation assumes demand remains comparable as load changes.

| Quantity | Calculation across classes i | Interpretation |
| --- | --- | --- |
| CPU cores busy | sum(r_i × CPU seconds per operation) | Aggregate CPU across threads at the specified tier. Exclude wall-clock waiting. |
| Visits per second | sum(r_i × mean visits per operation) | Statements, RPCs, attempts or messages. Define which. |
| Mean occupied slots | sum(r_i × total slot-seconds per operation) | Add each actual checkout-to-return interval, including parallel holds. Exclude pre-acquisition waiting. |
| Mean in-flight work | throughput × mean residence seconds | Little's Law for a stable population at the same boundary. Include waiting for total in-system work. |
| Allocations per second | sum(r_i × allocated bytes per operation) | Runtime churn. Estimate the live set separately. |
| Link traffic | sum(r_i × wire bytes per operation) × 8 | Bits/s by direction and link. Include compression, framing and repeated transfers where measured. |
| Storage growth | persisted bytes + amplification − reclaimed bytes per interval | Include replicas, indexes, logs and retention on the chosen boundary. |

For capacity C in slots or cores, compare implied demand to C. A ratio above one describes unsustainable offered demand under those assumptions. Occupancy cannot exceed a hard limit. A ratio below one alone gives no tail-latency guarantee. Use separate models for burst peaks, uneven balancing, workload classes and replica loss. Do not add percentiles, multiply a p99 by throughput for mean occupancy, or derive response time from CPU demand alone.

## Worked comparison with illustrative inputs

Two routes both take 100 ms without load. Route A spends 8 ms on CPU and holds a database slot for 5 ms. Route B spends 2 ms on CPU and holds a slot for 80 ms. At 100 requests/s **each**, demand is 1 CPU core and 8.5 database slots. If only B doubles, demand becomes 1.2 cores and 16.5 slots. A 12-slot shared pool cannot sustain that mix at unchanged hold times. This predicts a capacity conflict, not specific latency. Verify whether B holds a connection during remote waits and whether A actually shares that pool.

For cost estimates use actual billing dimensions, period, region and prices supplied or verified. Separate marginal cost from allocated fixed spend. Compare cost per successful business outcome at equal correctness and service levels, including downstream usage, retries, logging and data transfer.
