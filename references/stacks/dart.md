# Dart

**One request uses:** turns on one *isolate*, which has one thread and its own memory. Like Node, one long calculation delays everybody.

## Limits to check

| Limit | Default |
| --- | --- |
| Isolates | **1**. More need `shared: true` when binding, and each has its own memory, cache and pool. |
| `postgres` package, `Pool` | **1** connection, 15 s to connect or wait, 5 minutes per query |
| `package:http`, `HttpClient` | **No** timeout for the answer. The connection timeout is the operating system's. |
| Idle keep-alive connections | Closed after 120 s |

## Where work hides

- `await` in a `for` loop runs calls one by one. `Future.wait` over an unlimited list runs them all at once.
- Large `jsonDecode` or `jsonEncode`, hashing and image work on the main isolate. Use `Isolate.run`.
- `readAsString()` on a body with no size check.
- Reading files with `*Sync` functions.
- A `Future` that nobody awaits: its error can end the isolate. Look for `unawaited`.
- `StreamSubscription`, `Timer.periodic` and `StreamController` never closed.
- A new `HttpClient` for each request without `close()`.
- A top-level `Map` used as a cache: no removal, and different in each isolate.
- A route that catches everything (`/<ignored|.*>`) placed before later routes.
- Generated route files (`*.g.dart`) copy the annotations. Review the source, not both.

## Cheap evidence

Dart DevTools (CPU, memory), `dart run --observe`, `Timeline` events, SQL count per request.
