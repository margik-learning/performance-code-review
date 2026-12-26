# Java

**One request uses:** one Tomcat thread (or one virtual thread) until the response is written, plus a pooled connection for each open transaction.

## Limits to check

| Limit | Default |
| --- | --- |
| HikariCP | 10 connections, 30 s borrow wait, leak detection off |
| Tomcat | 200 request threads, a long accept queue † |
| `RestClient`, `RestTemplate`, `HttpClient` | Read timeout often unset. Find where it is set, or report that it is not. |
| Spring Data `Pageable` from the request | Maximum page size 2,000 † |

## Where work hides

- Lazy relations loaded while an entity is turned into JSON. Look for entities returned from controllers and for getters called in a mapper.
- `@Transactional`, `@Async`, `@Cacheable` and `@Retryable` do nothing when a method calls another method of the same class.
- Open session in view keeps a connection through rendering. Check `spring.jpa.open-in-view`.
- `@Transactional` around a remote call holds a connection and row locks while waiting.
- `save()` in a loop without JDBC batching. Identity keys switch insert batching off in Hibernate †.
- `FetchType.EAGER`, or a fetch join on a list together with paging.
- `synchronized` around I/O blocks virtual threads before JDK 24 †.
- `CompletableFuture.supplyAsync` and parallel streams share the common pool with everyone else.
- `ThreadLocal` values that stay on pooled threads.
- Actuator exposure is not access: `heapdump` and `shutdown` are closed by default in current versions.

## Cheap evidence

SQL statement count per request, `jcmd <pid> Thread.print`, `jcmd <pid> GC.heap_info`, a Java Flight Recorder file, Hikari metrics (active, pending).
