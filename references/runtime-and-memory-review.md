# Runtime and memory

Follow input bytes through parsing, mapping, collections, logging, encoding, buffers and output. Determine which objects coexist at peak and which outlive the request. Check data structure choice, nested scans, key distribution, redundant sorting, temporary copies, boxing, regex work, exceptions on hot paths, work moved into log formatting and concurrency overhead. Prefer profiles over syntax-based micro-optimizations.

| Signal | Compare or measure | Competing explanation |
| --- | --- | --- |
| High CPU and flat throughput | Per-thread/process CPU, on-CPU samples, GC time, runnable tasks and quota throttling | Busy retries, scheduler pressure or a workload mix change |
| High allocation | Allocated bytes/op, allocation stacks, collection frequency and pause distribution | Cheap short-lived objects with stable live memory |
| Rising live heap | Comparable post-collection baselines and dominators over time | Warm-up, intended caching, growing queue or larger live inputs |
| Stable heap, growing RSS or container usage | Direct buffers, native allocations, memory maps, threads, page cache and container events | Accounting boundaries, committed but unused memory |
| Low CPU with many requests in flight | Off-CPU time, pool waits, lock owners, I/O, deadlines | Waiting on another service or throttled worker group |

Inspect executor queue bounds, synchronization scope, starvation, nested submissions to the same pool and rejected-task handling. Trace resource closure on exceptions, cancellation and streaming disconnects. More lightweight tasks or asynchronous execution can free workers while retaining database connections, buffered payloads or outstanding remote work.

For JVMs, distinguish heap maximum from process and container budgets. Include metaspace, code cache, direct buffers, thread stacks and native libraries. Verify container limits, JDK, collector and warm-up conditions. Avoid adding overlapping memory metrics. For other runtimes map to the actual allocator, event loop, worker pools and collection model. Never equate total allocated bytes with required RAM.
