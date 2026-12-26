# Review after each agent iteration

Use this when a coding agent changes code in rounds and each round needs a quick check. Review only what changed since the last review. Keep it short enough to run every time.

## The record

Rounds need a memory that survives a new session. Use the file that the user names. The suggested name is `performance-review.md` in the project root. If no file was named, put the record at the end of the reply and offer to save it. The record holds:

- **Round** number and the commit it was made at (`git rev-parse HEAD`).
- **Uncommitted files reviewed**, each with its `git hash-object <file>` value. Agents often leave work uncommitted, and the commit alone would make you review it again.
- **Findings**: ID, priority, class, place, status, and the round that opened and closed it.
- **Shared resources** already mapped: name, limit, and who uses it.

Rewrite the record each round. Do not let it grow into a history. Keep fixed findings as one line each, so that their IDs are never used again.

## Each round

**1. Find the change.** From the project root, with the commit from the record:

```bash
git diff --name-status <commit>                # committed, staged and unstaged
git ls-files --others --exclude-standard       # new files that git does not track yet
```

Leave out the record itself, and every file whose `git hash-object` value matches the record. Also look at each recorded file that the lists no longer show: its change was undone. What remains is the scope.

- *No record yet:* this is round 1. Review the uncommitted work, or the branch against its base. Number findings from F1.
- *The recorded commit no longer exists:* say so, and compare with the branch base.
- *No git:* ask for the changed files or use the list of edits in the conversation.
- *Only text, styling or tests changed:* say "No performance-relevant change", update the record and stop.

**2. Review it.** Make a ledger of the change first, so that no changed route or file is forgotten: `python3 -I scripts/ledger.py new . <ledger file> --changed <commit>`. Give each row a verdict, and end the round with `ledger.py check` and the same `--changed`. Rows for problems in lines that the change did not touch are "existing". No second pass here.

- Changed operations: run the [question pass](question-pass.md) on each.
- Callers of changed shared code: search the whole source tree for every caller, then check only what the change alters for them. Do not review them again from the start. Report them on one line together, not one by one.
- Shared resources that the change touches, such as a pool, lock, cache, table or queue: who else uses it, and do they now wait longer or get less?
- Changes to configuration, schema or dependencies have no route of their own. Follow them to the operations that rely on them.

If the change itself rewrites or adds more than about 10 operations, say so and use Standard mode for this round. Callers that are reached only through shared code do not count: a small change with many callers stays in this mode.

**3. Recheck old findings.** Look again at each open finding whose code, callers or resources changed. The others stay open without a new check. Say "not rechecked".

| Status | Means |
| --- | --- |
| **New** | First seen this round. Takes the next free ID. Say whether the change introduced it or it was there before. |
| **Fixed** | You read the new code and the cause is gone, on every path. The agent saying "fixed" is not evidence. |
| **Still open** | The cause is still there, or only part of it is gone. Say which part. |
| **Reopened** | Was fixed, and a later change brought it back. Keeps its old ID. |

A fix can move the problem. Ask what the new code now holds, repeats or leaves out.

**4. Report**, in about 15 lines:

```text
Round N · <files> files, <operations> operations · since <commit>
New:        F4 · High · place · what happens · smallest fix
Fixed:      F1
Still open: F2 · what is left
Verdict:    CONTINUE, STOP or ASK A PERSON · one sentence why
```

Do not repeat the text of old findings. No coverage table.

## When to stop

Give exactly one verdict each round.

- **STOP** when no High or Medium confirmed issue that this work introduced is open, and every fix has been rechecked. List what is left, but do not start another round for Low items.
- **CONTINUE** when such an issue is open and the next fix is clear. Name only the findings to fix next.
- **ASK A PERSON** when any of these is true:
  - the same finding is still open after two attempts to fix it, or was reopened;
  - three rounds have passed without STOP;
  - the fix changes behaviour, data or cost in a way that the user has not chosen;
  - what remains can only be settled by a measurement. Name the test.

Problems that were there before go in the list, marked "existing". They do not keep the loop running unless the user wants them fixed. STOP means that this review found nothing more to fix. It does not prove that the service is fast.

## Example of two rounds

Invented, to show the format.

**Round 1.** The agent added `GET /invoices`.

```text
Round 1 · 3 files, 1 operation · since 4be19c2
New:        F1 · High · InvoiceApi.java:34 · no page limit, so one customer's
            whole history is loaded · add a limit of 100
            F2 · Medium · InvoiceApi.java:41 · one customer query per invoice
            · load the customers in one query
Verdict:    CONTINUE · fix F1 and F2.
```

**Round 2.** The agent says that both are fixed. Two files changed.

```text
Round 2 · 2 files, 1 operation and 1 caller · since 4be19c2 (uncommitted work)
New:        F3 · Low · InvoiceApi.java:47 · all columns are read, 4 are used
Fixed:      F1 (limit is applied in the query, line 36)
            F2 (one query for all customers, line 43)
Verdict:    STOP · no High or Medium issue is open. F3 can wait.
```

The nightly export also calls the changed method. It was checked because of the new limit: it asks for pages until none are left, so it still gets every invoice.
