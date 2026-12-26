# Trace an operation

The ledger starts from `scripts/list_routes.py`, which you can also run alone. It finds common literal route declarations by text search. It does not see routes built at run time, router prefixes set in another file, RPC, GraphQL, queues or schedules, so search for those separately. One line can stand for many routes (a loop, a `resources` call, a GraphQL endpoint). Compare the script's total with one separate search for the framework's route word. If they differ much, trust neither until you know why. Then trace, and run the [question pass](question-pass.md).

## Establish the contract

- Resolve service, version, method, effective route, handler, caller and deployment. Include gateway rewrites, generated routes, interceptors and conditional feature flags. Reconcile declarations with router registration, specifications and tests. Mark unresolved or dynamic routes explicitly.
- Use equivalent keys for RPC methods, GraphQL operations/resolvers, websocket messages, scheduled jobs, message consumers and batch triggers. Keep aliases visible while tracing shared implementations once.
- Identify client-visible semantics, pagination defaults and enforced caps, expected bytes/rows, tenant distribution, deadline and target. Trace a representative success, a large valid request, and an applicable failure, cancellation or retry. Check request limits where the work happens.

## Trace actual work

1. Follow ingress queue, authentication, request decoding, validation, authorization, service logic, generated code, reads/writes, outbound calls, serialization and the client response. Capture file and symbol or line for each material step. Follow work after the response through commit hooks, messages and scheduled work.
2. For each step record multiplicity, input driver, cost per invocation if known, resource identity, queue, acquisition and release points, whether work is serial or parallel and which timeout ends it. Trace exceptional exits. Distinguish waiting to borrow a connection from holding it.
3. Express growth in independent variables. A request can visit P parents, C children, D distinct keys, T total stored rows and B bytes. An enforced page cap on P may leave C, T or B unbounded. Check default and maximum page size, duplicates, hot keys and internal reprocessing.
4. Reconstruct elapsed time with non-overlapping intervals along the critical path. Keep inclusive parent and child spans separate. Sum resource demand across parallel calls, account for actual overlap and join conditions, and surface uninstrumented gaps.
5. Compare equivalent outcomes at the same input, cache state, traffic mix and data volume. For equal initial latency, identify which resource each holds, what increases its work and one experiment that would separate the curves.

## Decide what matters

Look for hidden multiplication in converters, per-row checks, logging, callbacks, ORM lazy loads and nested resolvers. Verify batch boundaries and deduplication before assigning counts. Identify cancellations that abandon work. Record effective bounds and safeguards that defeat a suspected issue. Never infer a deployed path solely from a function name.
