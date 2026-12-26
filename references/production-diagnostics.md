# Select the smallest diagnostic that separates hypotheses

Anchor evidence to the same build, time window, replica, request class and load. Compare a slow request with a representative fast one. Align clocks, distinguish quantile populations, check trace sampling, and retain gaps as unknown. Start with existing artifacts. Do not copy secrets, credentials, customer records, private payloads or raw dumps into the report.

| Symptom | First evidence | Discriminating follow-up |
| --- | --- | --- |
| Low CPU, high latency | Spans for ingress, pool acquire, SQL, RPC and output | Repeated thread/async task snapshots, lock owner, off-CPU profile, actual quota |
| High CPU, flat throughput | Per-process CPU, throttling, GC and completion rates | On-CPU flame graph split by operation, hot stack and retries |
| Slow query path | Request-correlated query counts, acquire/hold time, plans and waits | Distinguish many fast statements from one blocked or expensive statement |
| Growing memory | Heap after comparable collections, RSS, container usage and queue depth | Allocation samples, retained paths, native accounting and container events |
| Slow remote call | DNS, connect, TLS, pool wait, first byte, transfer and remote spans | Compare bytes, retransmits, socket pressure, upstream time and backoff |
| Periodic spikes | Latency histogram aligned with jobs, GC, disk waits, throttling or deploys | Controlled comparison with the suspected work separated |
| Consumer lag | Produced, attempted, completed and redelivered rates by partition | Hot keys, processing time, downstream quota and oldest outstanding age |

## JVM investigation

For a diagnosis request, first identify runtime version, process namespace, available tools and permissions. Offer commands as a plan when appropriate. Use existing observability first. Collect live artifacts only with explicit operational scope. Prefer a controlled reproduction. For heap collection consider service pauses, potential full GC, storage, I/O, sensitive content, restricted access and retention. Verify adequate capacity on the target filesystem. Use a unique private path and avoid overwriting files.

- Review available JFR or allocation profiles for allocation sites, GC logs for pause and survivor trends, and process/native metrics for non-heap growth. Allocation samples rarely establish retention.
- For an authorized Java target, inspect supported syntax using `jcmd <pid> help Thread.print` and `jcmd <pid> help GC.heap_dump`. Adapt to the installed runtime. Space several `jcmd <pid> Thread.print -l` snapshots around the symptom. Locate recurring stacks, owners, pool waits and blocked I/O. RUNNABLE alone does not establish CPU consumption.
- For a justified, authorized capture use the runtime-supported form such as `jcmd <pid> GC.heap_dump <unique-private-path.hprof>` with the actual PID and target-local path. Record collection mode, load and timestamp. Distinguish reachable objects from unreachable ones included by some options. Treat histograms as potentially disruptive too.
- In Eclipse MAT compare counts and shallow bytes, then dominators by retained size. Avoid summing overlapping dominator subtrees. Inspect strong paths to GC roots, lifecycle owner and eviction or cleanup. Relate retention to code, using allocation profiles for creation sites. Compare equivalent snapshots after warm-up and workload drain. Test legitimate growth, queue accumulation and unbounded ownership as competing explanations.
- Reproduce under matched sustained load after the fix. Verify useful work, live-set trend, GC pauses, throughput, p99 and correctness. If the dump cannot be opened here, request a redacted dominator table and root paths rather than pretending to analyze it.
