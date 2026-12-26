# Rust

**One request uses:** an async task. It runs on a small number of worker threads, one per core. The task must reach an `.await` often, or that worker serves nobody else.

## Limits to check

| Limit | Default |
| --- | --- |
| Tokio worker threads | One per core |
| Tokio `spawn_blocking` | 512 threads, then an unlimited queue |
| sqlx pool | 10 connections, 30 s wait |
| r2d2 (Diesel) | 10 connections, 30 s wait, and the wait **blocks the thread** |
| deadpool | Cores × 2. No wait limit unless set. |
| `reqwest` | **No** timeout |
| axum body | 2 MB |

## Where work hides

- Blocking inside async code: Diesel, `std::fs`, `std::thread::sleep`, password hashing. Look for `spawn_blocking`.
- Actor-style database workers (`SyncArbiter`): the number of worker threads and the pool size are two separate limits. The smaller one is the real one.
- A connection taken **before** hashing a password or calling another service, and kept until the function ends. Values are dropped at the end of the scope, not after the last use. Look for an early `drop(conn)`.
- `std::sync::Mutex` held across `.await`, or a long lock on an `RwLock` that everybody reads.
- One helper that loads an item and all its details, called for each row of a list.
- `join_all` over an unlimited list. Use `buffer_unordered(n)`.
- `tokio::spawn` with the handle thrown away: errors vanish.
- Unbounded channels.
- A future that is dropped (client went away, `select!`, timeout) stops at its last `.await`. Work after that point never happens.
- `sqlx::query!` checks types, not meaning: an `EXISTS` that forgets to name the row still compiles.
- Memory safe does not mean bounded: `Arc` cycles, growing `HashMap`s, large `clone()`s in hot code.
- A panic while a lock is held poisons it, and every later `.unwrap()` on it fails.

## Cheap evidence

`tokio-console`, `tracing` spans around pool acquire, `pool.size()` and `pool.num_idle()`, `cargo flamegraph`, `heaptrack`.
