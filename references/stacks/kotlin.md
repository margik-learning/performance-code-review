# Kotlin

Kotlin runs on the Java virtual machine. **For Spring in Kotlin, read [java.md](java.md) as well.** This page covers Ktor, coroutines and Exposed.

**One request uses:** a coroutine. It costs little while it is suspended. It costs a whole thread when it calls something that blocks.

## Limits to check

| Limit | Default |
| --- | --- |
| Ktor server call threads (`callGroupSize`) | Number of processors |
| `Dispatchers.IO` | 64 threads, or the number of cores if that is larger |
| Ktor client, CIO engine | 15 s request timeout, 1,000 connections, 100 per host. Other engines differ. The `HttpTimeout` plugin sets nothing until you give it values. |
| Exposed | Uses the pool you give it. `Database.connect(url, driver)` has **no pool**. A failed transaction is tried up to 3 times. |

## Where work hides

- Blocking JDBC, file or `Thread.sleep` calls in a handler without `withContext(Dispatchers.IO)`. With few call threads, a handful stop the server.
- One `java.sql.Connection` created at start and shared by every request. Calls queue on it or mix their transactions, and one dropped connection breaks the service.
- `Statement` and `ResultSet` never closed. Look for `prepareStatement` without `.use { }`.
- Exposed retries a transaction. Mail or payments inside the block can then happen twice.
- Lazy references in Exposed DAO entities: one query each. Look for `.with(...)` or `.load(...)`.
- `runBlocking` inside a handler. `GlobalScope.launch`: nobody waits for it, cancels it or sees its error.
- `catch (e: Exception)` around a suspending call also catches cancellation.
- `async` in a loop over an unlimited list. Look for a `Semaphore`.
- A Ktor client created inside a handler. Each one has its own threads and connections.
- Spring: classes and methods must be `open` for proxies. Check that the `kotlin-spring` plugin is on. Data classes as JPA entities load relations in `hashCode` and `toString` †.

## Cheap evidence

Thread dump (blocked threads named `DefaultDispatcher-worker` or `eventLoopGroupProxy`), the coroutine debug agent, SQL count per request.
