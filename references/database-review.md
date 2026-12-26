# Follow work into the data store

## Count the right operation

Track repository calls, logical statements, physical round trips, rows scanned or returned, bytes and transaction time separately. Include count queries, prefetches, flushes, triggers, cascades and writes. Inspect ORM mappings, active fetch plans, persistence context lifetime, cache and batch settings. Lazy access can occur during response mapping. Eager access can still use secondary selects.

For a parent page and D distinct missing association keys, one parent select plus one select per such key gives 1 + D. With batches of up to b keys, full batches except the last and no extra queries, the model is 1 + ceil(D/b). Check preloaded objects and duplicate keys. A repository invocation inside a loop alone establishes repeated invocations. Verify SQL with request-correlated statement counts and fingerprints at two or more page sizes. Avoid logging values. Compare rows and bytes for join alternatives, especially two independent to-many joins.

## Connect query work to concurrency

- Locate actual schema, tenant filters, indexes, constraints, sort and range predicates. Check skew, deep offsets, count scans, join cardinality, estimate errors, spills, buffer activity and write costs. Verify plans for representative inputs and data volumes. Avoid declaring an index absent from incomplete migrations.
- Trace real transaction boundaries, nesting, propagation, lock order and isolation. Check that the framework really opens the transaction at this call, when it borrows the connection and when it returns it (see [stack adapters](stack-adapters.md)). A transaction annotation does not prove a physical connection is held throughout.
- Check remote calls, serialization or future waits while holding locks or a connection. For pool issues compare acquire time, pending requests, checkout duration and active limits with database waits, blocker chains, CPU, I/O and transaction age.
- Account for replicas, consistency needs, read/write routing, replication lag, cleanup, vacuum, bloat, partition pruning, hot rows and maintenance conflicts where relevant.
- Prefer projections, bounded bulk reads or appropriate batching when semantics permit. Test tenant filters, ordering, page boundaries, null associations, missing rows, statement counts, memory and update concurrency. Moving work outside a transaction can weaken atomicity. Provide a correctness-preserving boundary.
- Use existing plans or authorized controlled data. Execution plans with actual timings may execute writes or expensive functions. Avoid running them against live workloads as part of a static review.
