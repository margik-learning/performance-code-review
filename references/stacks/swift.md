# Swift on the server

**One request uses:** an async task on a few shared threads (event loops, or Swift's own pool), about one per core. Blocking one blocks all requests on it.

## Limits to check

| Limit | Default |
| --- | --- |
| Fluent with PostgreSQL | **1** connection per event loop, 10 s wait. With 4 cores, that is 4. A request can wait although another loop has a free connection. |
| Vapor body | 16 KB collected in memory by default. Larger bodies are refused until raised. |
| AsyncHTTPClient (`req.client`) | 10 s to connect. **No** read timeout. |
| Vapor route on several copies | Loops × connections per loop × copies = real connections |

## Where work hides

- `Model.query(on: db).all()` as a list route: no limit. Look for `.paginate(for:)` or `.range(...)`, and check the maximum page size.
- Relations: `$children.get(on:)` in a loop. Use `.with(\.$children)`.
- `req.db.transaction { db in ... }` where the code inside uses `req.db` and not `db`. With one connection per loop, it waits for itself.
- Blocking calls in a handler: `FileManager`, `Data(contentsOf:)`, `Thread.sleep`, `.wait()` on a future, password hashing. Use `req.password.async` or a thread pool.
- `withTaskGroup` over an unlimited list. `Task { }` started and forgotten.
- Actors handle one call at a time between `await`s, and state may change across each `await`.
- Retain cycles: closures kept by long-lived objects without `[weak self]`.
- Foundation `JSONEncoder` or `DateFormatter` created for each row.

## Cheap evidence

`app.logger.logLevel = .debug` for SQL, Swift metrics, `perf` or Instruments, `heaptrack` on Linux.
