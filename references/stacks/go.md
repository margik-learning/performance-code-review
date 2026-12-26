# Go

**One request uses:** one goroutine. Goroutines are cheap, so nothing slows new requests down. The database, the memory and the next service feel it first.

## Limits to check

| Limit | Default |
| --- | --- |
| `database/sql` | **Unlimited** open connections, 2 kept idle. A burst can use up the database. |
| `http.Client{}` | **No** timeout |
| HTTP connections kept idle per host | 2, so busy callers keep reconnecting |
| `http.Server{}` | No read, write or idle timeout. Recent gin sets 10 s for headers only. |
| CPU count in a container | Follows the container limit in recent Go versions. Older versions used the whole machine. |
| Memory | No limit unless `GOMEMLIMIT` is set |

## Where work hides

- `rows` or `resp.Body` not closed on an early return. Look for `defer rows.Close()` right after the error check, and for `rows.Err()`.
- **A second connection taken while a transaction is open.** Code starts `tx := db.Begin()` and then calls a helper that uses the global `db`. With a limit on open connections, requests can wait for each other for ever.
- `db.Begin()` without `defer tx.Rollback()`: an early return or a panic keeps the connection.
- Errors ignored. GORM keeps them in `.Error`, and a query that fails looks like an empty result.
- GORM: `Preload` is needed for relations; each single write gets its own transaction; `FirstOrCreate` without a unique index makes duplicates; soft-deleted rows stay in the table and in unique indexes.
- Goroutines that wait for ever on a channel or on a call without a context. `context.Background()` inside a handler ignores cancelled requests.
- `for { ... }` retry loops with no limit.
- One mutex around a map and an I/O call. A map written by two goroutines stops the process.
- `io.ReadAll` on a body with no `http.MaxBytesReader`.
- `defer` inside a loop runs only when the function ends.

## Cheap evidence

`pprof` (goroutine, heap, mutex, block), `db.Stats()` (`WaitCount`, `OpenConnections`), `go test -race`, `GODEBUG=gctrace=1`.
