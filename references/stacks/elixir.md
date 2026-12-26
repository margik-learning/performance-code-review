# Elixir, Erlang and Gleam

**One request uses:** one small process on the Erlang virtual machine. Processes are cheap and are switched fairly, so one slow request seldom stops the others. The bottleneck is usually the database pool, or **one** process that everyone sends messages to.

## Limits to check

| Limit | Default |
| --- | --- |
| Ecto pool | `pool_size` in the config, 10 in new Phoenix projects †. Without it, the driver's own default is 1. |
| Ecto wait for a connection | No fixed limit. When waits stay above 50 ms, and later 100 ms, for 2 s, new requests are refused ("connection not available"). |
| Ecto query | 15 s |
| `GenServer.call` | 5 s, then the **caller** fails. The server still does the work. |
| Finch | 50 connections per host |
| `Req` | 15 s waiting for data, 30 s to connect. No limit on the total. |

## Where work hides

- One `GenServer`, `Agent` or named process used by every request. It handles one message at a time. Move reads to ETS, or split it by key.
- Mailboxes have no limit. `cast` and `send` never push back.
- `Repo` calls inside `Enum.map`. Look for functions such as `load_favorite` that are called for each item. Use `preload` or one query with `in`.
- `Repo.preload(:favorites)` loads every row only to count them.
- A list function with a limit beside a twin without one (index has `limit`, feed does not).
- `limit` taken from the parameters with no maximum.
- `Repo.transaction` around a remote call. `Task.async` inside a transaction uses a **different** connection.
- `Task.async_stream` limits itself to the number of schedulers. `Enum.map(&Task.async/1)` does not limit at all.
- `String.to_atom` on user input: atoms are never freed.
- Small pieces cut from large binaries keep the large one in memory.
- LiveView: every open page keeps its data in memory, and a reconnect after a deploy loads it all again.
- Supervisors that restart too often stop their parent: one bad message can take down a tree.
- Oban: check `max_attempts`, unique jobs and rescue of jobs left by a dead node.
- `with` and pattern matching hide missing owner checks: compare update and delete with read.

## Cheap evidence

`:observer`, Phoenix LiveDashboard, `Process.info(pid, :message_queue_len)`, Ecto telemetry (`queue_time` against `query_time`), `:recon`.
