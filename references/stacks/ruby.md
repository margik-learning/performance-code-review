# Ruby

**One request uses:** one Puma thread. In standard Ruby (MRI) only one thread per process runs Ruby code at a time. Threads help while waiting. Processes add CPU.

## Limits to check

| Limit | Default |
| --- | --- |
| Puma | New Rails apps: 3 threads, 1 process. Puma alone: 5 threads, 0 extra processes. |
| Active Record pool | 5 connections per process, 5 s wait. Must be at least the threads that use it, **including** Sidekiq threads. |
| Sidekiq | 5 threads. A failing job is tried 25 times, over about three weeks †. |
| `Net::HTTP` | 60 s to connect, 60 s for each read, and one automatic retry for calls it considers safe to repeat |
| Rack request | No overall time limit |

## Where work hides

- One query per row in views, Jbuilder and serialisers. `includes(:user)` fixes only the relation it names: check tags, counts and "liked by me" too. `strict_loading` finds them.
- `.count` always queries. `.size` uses loaded rows. `where(...).first` on a loaded relation queries again.
- `limit(params[:limit])` with no maximum. `Model.all.each` where `find_each` is needed.
- `validates :x, uniqueness: true` is a check, not a guarantee. It needs a unique index. The same goes for `find_or_create_by`.
- `after_save` runs inside the transaction. Mail, HTTP or `perform_later` there holds the connection, or the job starts before the commit. Look for `after_commit`.
- `dependent: :destroy` loads and deletes children one by one.
- `counter_cache` and `touch: true` update one parent row, so busy parents become a queue.
- `load_async` and `Thread.new` need extra connections.
- `Timeout.timeout` can stop code in the middle of anything, and leave a connection in a bad state.
- Memory that rises and stays high is often fragmentation. Compare with `jemalloc` before calling it a leak.
- Class variables, constants and `||=` at class level live for the life of the process and are shared by threads.

## Cheap evidence

Rails log (query count and time per request), `bullet`, `rack-mini-profiler`, `stackprof`, `Puma.stats` (backlog), `ActiveRecord::Base.connection_pool.stat`.
