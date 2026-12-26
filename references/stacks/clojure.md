# Clojure

Clojure runs on the Java virtual machine. Read [java.md](java.md) too for JDBC, heap and garbage collection.

**One request uses:** one server thread for the whole handler, unless the handler is asynchronous.

## Limits to check

| Limit | Default |
| --- | --- |
| Ring Jetty | 50 threads. The waiting queue has **no limit**. |
| http-kit | 16 threads per core at most, a queue of 20,480, 8 MB body |
| `next.jdbc` or `clojure.java.jdbc` with a map | **No pool.** A new connection for each call. |
| hikari-cp | 10 connections, 30 s wait |

## Where work hides

- `(jdbc/query (db) ...)` where `db` returns a plain map: every query opens and closes a connection. One request with 80 queries opens 80.
- `map` is lazy. A query inside `(map #(load %) rows)` runs later, perhaps while the response is written and after the connection has closed. It also hides one query per row. Look for `mapv` with a database call in it as well.
- Lazy sequences that keep their first element: the whole list stays in memory.
- Reflection in hot code. Turn on `*warn-on-reflection*`.
- `future` and `pmap` use shared pools. Agents sent with `send-off` can start any number of threads.
- `memoize` never removes anything. An atom used as a cache grows for ever.
- `swap!` may run its function several times. No side effects inside it.
- Blocking calls inside a `go` block take one of a few shared threads. Use `thread`.
- Several inserts without `with-transaction` (or `with-db-transaction`).

## Cheap evidence

SQL count per request, connections opened per second at the database, thread dump, `clj-async-profiler`.
