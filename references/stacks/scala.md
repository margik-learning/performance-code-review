# Scala

Scala runs on the Java virtual machine. Read [java.md](java.md) too for JDBC, heap and garbage collection.

**One request uses:** short tasks on a thread pool (an *execution context*). A blocking call takes one of those threads out of service.

## Limits to check

| Limit | Default |
| --- | --- |
| Play and Pekko default dispatcher | About one thread per core, so blocking work there stops everything quickly |
| Slick | About 20 connections and a queue of 1,000. A full queue rejects work. |
| Play JDBC pool (HikariCP) | 10 connections, 30 s wait |
| Play WS client | 2 minutes each for connect, idle and whole request |
| Play body kept in memory | 100 KB, and 10 MB on disk |

## Where work hides

- JDBC, Anorm or file calls inside `Action.async` on the default execution context. `Future { blocking }` only moves the block to the pool you pass in. Check **which** `ExecutionContext` is imported or injected.
- A blocking pool larger or smaller than the connection pool: one of them waits for the other.
- `for` over futures runs them **one by one** if each is created inside the `for`. Created before it, they overlap.
- `Future.sequence` and `Future.traverse` over an unlimited list.
- `Await.result(..., Duration.Inf)`.
- Slick: `db.run` in a loop; several `db.run` calls that should be one `.transactionally` action; filtering in Scala after `.result`.
- `join` that drops rows: a left join whose empty side is then removed in code makes the page shorter than the count.
- Cats Effect and ZIO: blocking code outside `IO.blocking` or `ZIO.attemptBlocking`; `parTraverse` with no limit; a `Resource` allocated for each request.
- Actors: an unbounded mailbox, `ask` with no useful timeout, blocking inside `receive`.

## Cheap evidence

Thread dump grouped by dispatcher name, Slick pool and queue metrics, SQL log.
