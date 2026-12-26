# Perl

**One request uses:** one worker process (Starman, mod_perl, FastCGI), or turns on one event loop (Mojolicious). In an event loop, plain DBI and LWP calls block every other client of that worker.

## Limits to check

| Limit | Default |
| --- | --- |
| Mojolicious prefork (Hypnotoad) | 4 workers. A new worker takes up to 10,000 connections before it is replaced. A worker with no heartbeat for 50 s is stopped. |
| Mojolicious server | 30 s without activity, 5 s keep-alive |
| `Mojo::UserAgent` | 10 s to connect, 40 s without activity. **No** limit on the total. |
| `LWP::UserAgent` | 180 s |
| `Mojo::Pg` | Keeps 1 idle connection. This is not a limit on open ones. |
| DBI | No pool, no query timeout. One connection per process. |

## Where work hides

- Blocking `DBI`, `LWP` or `sleep` in a Mojolicious handler. Long polling and WebSocket routes make this worse, because one worker holds many clients. Look for `Mojo::Pg` with promises, `Mojo::IOLoop->subprocess` or a job queue (Minion).
- WebSocket handlers: does `finish` remove every listener and timer? An event emitter kept in `state` reaches only the clients of the **same** process.
- `$dbh` opened before the fork and then shared by children.
- `fetchall_arrayref` or `selectall_*` on large tables. `DBIx::Class`: relations in a loop without `prefetch`.
- `AutoCommit` off with no commit on some path; `RaiseError` off, so failures pass silently.
- Reference cycles are never freed without `weaken`. Package variables and closures keep data between requests.
- Slow patterns on user input: nested `*` and `+`.
- Reading a whole file with `local $/`.

## Cheap evidence

`Devel::NYTProf`, `DBI_TRACE=1` or `DBI::Profile`, worker memory over time, `strace -p`.
