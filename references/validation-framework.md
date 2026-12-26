# Make each important claim falsifiable

1. State the proposed mechanism, an alternative explanation and one observation distinguishing them. Separate what the implementation guarantees from what production measurements must establish.
2. Pick the least intrusive check with adequate evidence. Prefer an existing trace, profile or test over a new capture. For a code-level invariant, a deterministic local test can suffice.
3. Define a baseline and variant with matching revision where applicable, data shape, request mix, cache state, warm-up, replica count, environment and limits. Vary one driver first. Compare normal, large and skewed inputs when relevant. Preserve correctness and authorization semantics.
4. Specify arrival model, concurrency, data volume, durations, repeats and stop conditions appropriate to authorized local resources. Record offered, completed, rejected and timed-out requests. Watch for a saturated generator, coordinated omission, retry or sampling bias and cold-start effects. Include drain time. Avoid extrapolating from laptop timing to production.
5. Select a mechanism signal, a business outcome and a collateral effect. For example, measure statements per result page, lookup p99 and exported rows/bytes with identical ordering. State which observations support or refute the claim. Use supplied SLOs or directional criteria with uncertainty. Avoid fabricated thresholds.
6. Compare before and after. Keep proposed experiments separate from executed tests. Report environment, actual results and limitations. Name evidence that could reverse the priority.

## Common discriminators

| Claim | Hold fixed | Vary and observe |
| --- | --- | --- |
| ORM amplification | Mapping, parent count and cache mode | Vary distinct keys and batch size. Count physical statements, rows and returned content. |
| Pool interference | Victim traffic and query plan | Change competing traffic. Compare acquire wait, checkout duration and SQL service time. |
| Retention | Completed work per cycle and post-drain state | Repeat cycles. Compare live objects and strong owners after equivalent collections. |
| CPU saturation | Work mix, data and I/O | Compare CPU seconds/op, run queue, throttling and successful throughput at controlled rates. |
| Retry amplification | Original arrivals and injected delay in an isolated fixture | Compare attempts per original, deadline expiry, duplicate effects and recovery. |
| Data-dependent degradation | Returned rows and offered traffic | Vary stored cardinality and skew. Compare scan work, plan shape, bytes and elapsed time. |

Keep a report of missing evidence specific. Identify the exact trace, counter, configuration or anonymized artifact needed and the decision it would change.
