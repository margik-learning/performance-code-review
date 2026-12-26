# .NET (C#, F#, Visual Basic)

**One request uses:** thread-pool threads for its short pieces of work. An `await` gives the thread back. `.Result` and `.Wait()` keep it.

## Limits to check

| Limit | Default |
| --- | --- |
| `HttpClient` | 100 s timeout |
| SqlClient and Npgsql | 100 connections per connection string, 15 s wait |
| Command timeout | 30 s † |
| Kestrel | No limit on connections. 30 s for headers, 130 s keep-alive, about 30 MB body |
| Thread pool | Starts at the number of cores and grows slowly, so a blocking burst queues for seconds |

## Where work hides

- `.Result`, `.Wait()`, `GetAwaiter().GetResult()`, or synchronous EF calls in an async path.
- EF Core: relations read in a loop; `Include` of a whole collection to test or count one item; several collection `Include`s in one query, which multiplies rows (see split queries); tracking on read-only queries (`AsNoTracking`); `ToList()` before `Where`.
- `SaveChangesAsync` inside a loop. A transaction opened by a pipeline or filter for **every** command keeps the connection for the whole handler, including remote calls and hashing.
- A check with `AnyAsync` before an insert, without a unique index.
- `Take(limit)` with a limit that comes straight from the request.
- A `DbContext` used by two tasks at once, or kept in a singleton.
- `new HttpClient()` for each call. Use `IHttpClientFactory`.
- `CancellationToken` accepted and not passed on.
- `async void`, and `Task.Run` in a handler as a background job: lost at restart.
- `IMemoryCache` without a size limit. Large arrays go to the large object heap.
- `BackgroundService` that throws can stop the host †.

## Cheap evidence

`dotnet-counters` (thread-pool queue length, thread count), `dotnet-trace`, `dotnet-gcdump`, EF Core query log or `ToQueryString()`.
