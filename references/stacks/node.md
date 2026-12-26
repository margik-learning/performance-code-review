# JavaScript and TypeScript (Node, Bun, Deno)

**One request uses:** turns on **one** shared thread. Any calculation that runs for 200 ms delays every other request by 200 ms.

## Limits to check

| Limit | Default |
| --- | --- |
| `pg` pool | 10 connections. **No** limit on the wait to borrow one. |
| `mysql2` pool | 10 connections. The waiting queue has no limit. |
| Prisma 7 | Uses the driver's pool: 10. With `pg`, **no** acquire timeout. In version 6: cores × 2 + 1, and 10 s. |
| `fetch` (undici) | 10 s to connect, 300 s for headers, 300 s between body parts. No limit on the total. |
| `axios`, `http.request` | No timeout |
| `http` server | 300 s to receive a request. No limit on the time to answer. |
| libuv thread pool | 4 threads, shared by files, DNS lookup, `crypto` and compression |

## Where work hides

- Synchronous work: `*Sync` functions, large `JSON.parse` or `JSON.stringify`, slow patterns, image work, hashing.
- `await` inside a `for` loop runs calls one by one. `Promise.all` over an unlimited list runs them all at once.
- `pool.connect()` without `release()` in a `finally`.
- `include` in Prisma that loads **all** related rows only to count them or to test one: `favoritedBy: true` beside a `_count`.
- TypeORM: `eager: true` relations, `save()` of a whole object graph, `find()` with no `take`. `counter++` followed by `save()` loses updates. Two `save()` calls are two transactions unless wrapped.
- `limit` from the query string used only if it is present: without it, the whole table is returned.
- Sequelize `findAndCountAll` with includes counts through every join.
- Errors: an `async` Express 4 handler that rejects never answers the request †. An unhandled rejection ends the process.
- Streams without `pipeline()`; `setInterval` and listeners that are never removed; a module-level `Map` used as a cache.
- `AsyncLocalStorage` or NestJS request-scoped providers rebuilt for each request †.
- Cluster mode or several copies: pool size × processes = real connections.

## Cheap evidence

`perf_hooks.monitorEventLoopDelay()`, `node --cpu-prof`, `pool.waitingCount`, heap snapshot, Prisma `log: ['query']`.

**Bun and Deno** have their own HTTP servers and drivers. Look up their limits. The one-thread rule is the same.
