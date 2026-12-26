# Review output and incremental state

Quick mode uses only the findings, one paragraph each. Standard adds coverage and shared resources. Full uses everything.

Use these fields selectively. Lead with the most consequential substantiated finding or a scoped statement of no material findings. Put consequence and action before background. Avoid repeating a system issue under every route. For a short review, use one paragraph per finding and a compact coverage table.

## Findings in priority order

Number findings as you find them and print them in priority order. The numbers may then be out of order, and that is fine. With more than about 15 findings, write the full form below for High ones only. For the rest use one paragraph: what happens, every place, the fix. Problems of another kind go in one short list without a priority. Missing features go at the end. A leak of private data or an open door goes at the very top, even though this is not a security review.

**F1 · [priority and code, such as High · A2] · [evidence class] · [operation and consequence]**

When a finding holds a confirmed mechanism and a conditional effect, leave the class out of the heading and label each claim in the text.

- **Evidence** — cite source location and symbol, design element, metric window or test. Separate what is observed from the conditional consequence.
- **Mechanism** — show the input driver, work or hold time, shared limit, affected paths and user-visible effect. Include bounds and effective safeguards.
- **Scale** — give units, assumptions, expression or measured data. Identify where the model stops applying.
- **Action** — recommend the smallest change that preserves semantics. Explain the trade-off and next constraint.
- **Check** — specify baseline, one change, supporting and refuting signals, and a correctness or collateral guardrail. Label proposed versus executed checks.

## Coverage

State scope, revision, available sources and runtime evidence. Give counts of reviewed, partial and unreviewed operations with exclusions and discovery gaps. Use stable operation keys. Record each scoped API even when it has no finding. Run `ledger.py check` on the finished report, paste its last line here, and run it once more. For many routes use a compact appendix or grouped aliases with explicit keys.

For a full review, `python3 -I scripts/ledger.py table <ledger file>` prints the table from your verdicts. Add shared resources in the section below, not in this table. By hand, use these columns:

| Operation | Coverage | Path, dominant work and limit | Shared resources | Finding IDs or remaining gap |
| --- | --- | --- | --- | --- |
| service + method + route/version or equivalent | Reviewed / Partial / Unreviewed | driver, cost or bound | resource IDs | links or scoped result |

Group operations that share a result into one row, and write their keys in full. Say how many operations were executed and how many were only read.

## Suspicions checked and dropped

List each plausible problem that evidence ruled out, with that evidence. It saves the next reviewer the same work.

## System impact and decisions

List shared resources, competing callers, saturation mechanism, credible scenarios and existing protections. Include an architecture-level conclusion, ranked actions and next measurement. Give one conclusion per root cause. Make missing proof visible. For incidents, include timeline and unresolved alternatives. For a PR separate introduced issues from pre-existing ones.

## Continuation record for large or repeated reviews

Preserve a compact record in the requested report or in conversation when no file was requested. Do not rely on hidden session memory. Keep it free of payloads and credentials.

- Snapshot, scope, discovery method, effective configuration sources, unknowns and workload assumptions.
- Operation key, handler and transitive dependencies, review status, evidence pointers, resource IDs and finding IDs.
- Resource ID, owner, scope, capacity source, producer and victim operations, protections and pending measurements.
- Stable finding ID, evidence class, priority, current status, last verified revision, validation and unresolved conditions.
- Remaining batches and next operation. Mark partial coverage explicitly.

On resume compare snapshots. Reopen changed operations plus callers of modified shared code, schemas, configuration or infrastructure. Recheck victims when a resource edge changes. Keep existing IDs, mark retired routes, and distinguish a changed implementation from a verified runtime fix. Without the prior record, state the comparison limit and rebuild from available evidence.
