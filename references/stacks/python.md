# Python

**One request uses:** one worker process or thread (Django, Flask, sync Gunicorn), or turns on one event loop (`async def`). In the standard build, one process runs Python code on one core at a time.

## Limits to check

| Limit | Default |
| --- | --- |
| Gunicorn | **1** worker, **1** thread, 30 s timeout. Workers are never recycled (`max_requests` 0). |
| FastAPI and Starlette, plain `def` handlers | A shared pool of 40 threads |
| SQLAlchemy | 5 connections plus 10 extra, 30 s wait. So 40 threads can queue for 15 connections. |
| Django database connections | One per thread, closed after each request (`CONN_MAX_AGE` 0). No pool unless `OPTIONS["pool"]` is set. Persistent connections should be off under ASGI. |
| `requests` | **No** timeout |
| `httpx` | 5 s |
| Django REST framework | **No** maximum: `max_limit` and `max_page_size` are `None` |
| Celery | Takes 4 messages per process in advance. Marks a task done **before** it runs unless `acks_late` is on. |

## Where work hides

- Blocking calls inside `async def`: `requests`, `time.sleep`, `psycopg2`, password hashing. They stop every request in that process.
- One query per row in serialisers, properties and templates. `SerializerMethodField` and nested serialisers are the usual place. Look for `select_related`, `prefetch_related`, `selectinload`, and check that **every** list view has them, not only the main one.
- `.count()` or `.filter()` on a prefetched relation goes back to the database.
- `len(query.all())` to count. `if queryset:` loads everything.
- Django runs each query in its own transaction unless `ATOMIC_REQUESTS` or `atomic()` is used. A create that also adds tags may be saved halfway.
- `get_or_create` without a unique constraint makes duplicates.
- Mail or a remote call in the request, or a task queued inside a transaction: the worker may run before the commit. Look for `on_commit`.
- SQLAlchemy lazy load after the session closes; one session shared by threads; a session kept open during a remote call.
- Module-level lists and dictionaries that grow; `lru_cache` on a method keeps its objects alive.
- With pre-forked workers, connections opened before the fork are shared by mistake.

## Cheap evidence

`django.db.connection.queries` or SQLAlchemy `echo=True`, `py-spy dump` and `py-spy top`, `tracemalloc`, `EXPLAIN`.
