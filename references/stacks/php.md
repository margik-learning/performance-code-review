# PHP

**One request uses:** one whole PHP-FPM process, from start to end, with its own memory. Waiting costs as much as working. Memory is cleared after each request, so classic leaks matter only in workers and in Octane, Swoole, RoadRunner or FrankenPHP worker mode.

## Limits to check

| Limit | Default |
| --- | --- |
| PHP-FPM `pm.max_children` | **5** in the sample pool file. This is the number of requests served at once. |
| Memory per request | 128 MB. Compare `max_children` × real use with the machine. |
| `max_execution_time` | 30 s, but on Linux time spent waiting for a database or network is not counted † |
| `request_terminate_timeout` | Off |
| Guzzle | **No** timeout. Laravel's `Http` client: 30 s, 10 s to connect. |
| Symfony HttpClient | 60 s without data. No limit on the total. |
| Database connections | One per process, no pool. FPM processes + queue workers = connections. |
| Laravel queue | Job limit 60 s, 1 try, hidden for 90 s (`retry_after`). If the job limit is longer than `retry_after`, a job can run twice. |

## Where work hides

- **The session file is locked** for the whole request. Parallel calls from one user run one after another. Look for `session_write_close()` or another session store.
- One slow remote call × 5 processes = a stopped site.
- Eloquent: relations read in a loop or in a resource class; accessors and `$appends` that query; `count()` on a relation in PHP; `all()` and `get()` where `chunk` or `cursor` is needed. Look for `with()` and `withCount()`. `Model::preventLazyLoading()` finds these in tests, and is off by default.
- `$with` on a model loads those relations on **every** query. It is a safeguard for this list and a cost for the next one. It does not reach relations of relations.
- In API resources, the value given to `when()` or `unless()` is worked out even if it is then left out, unless it is a closure.
- Laravel paging helpers written by hand: is `limit` from the request capped?
- `create()` followed by `attach()` or `sync()` with no `DB::transaction`. `firstOrCreate` with no unique index.
- A job sent inside a transaction can run before the commit: `after_commit` is `false` by default.
- Doctrine: lazy relations in Twig; `flush()` in a loop; long imports without `clear()`; `findAll()`.
- Symfony events and Laravel listeners run **inside** the request unless they are queued. Mail is a common one.
- OPcache off, or checking file times in production; `config:cache` and `route:cache` not run.
- Long-running workers: static properties and singletons keep data from one job to the next.

## Cheap evidence

FPM status page (`listen queue`, `max children reached`), FPM slow log, `DB::listen` or Debugbar, Blackfire, `EXPLAIN`.
