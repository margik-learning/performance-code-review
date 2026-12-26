# Small checks on a running copy

Some answers are not in the source: which SQL the framework really sends, which plan the database picks, who waits for whom. If the app can run on this computer with made-up data, these checks take minutes. Run them only on a throwaway local copy. First check that its settings point at nothing real.

Do them for the candidates that reading could not settle, and for one list page and one page that calls another service in any case.

**1. Count the queries.** Call the page for a parent with 5 rows and for one with 50. The number of statements must not change. If it grows with the rows, you have an N+1 query, wherever it hides.

- PostgreSQL with `pg_stat_statements` in `shared_preload_libraries`: `SELECT pg_stat_statements_reset();`, call the page once, then `SELECT calls, query FROM pg_stat_statements ORDER BY calls DESC LIMIT 10;`. Without it, set `log_statement = 'all'` and count the log lines.
- MySQL: `SET GLOBAL general_log = 'ON'`, or `performance_schema.events_statements_summary_by_digest`.
- No access to the database: turn on the ORM's own SQL log.

Keep the best one as a test in the project: "50 rows, at most 3 statements".

**2. Ask for the plan with enough rows.** Fill the table with a realistic number of rows, run `ANALYZE`, then `EXPLAIN (ANALYZE, BUFFERS)` for a common value, a rare value and a missing value. A full scan of 100 rows proves nothing.

**3. See who gets hurt.** Make the pool small (2 connections), make the dependency slow (a stub that waits 1 second), then press one page while you watch another one that does not use the dependency:

```bash
python3 -I scripts/burst.py http://localhost:8080/checkout/1 --at-once 20 --watch http://localhost:8080/products/1
```

If the watched page slows down, they share something, and it is held during the wait. The script only talks to this computer.

**4. Repeat and look at what stays.** Call one page 1,000 times with different IDs, wait, and compare memory, open connections and open files with the start. Do it twice: the first round fills caches that are meant to be there.

Write each result with the numbers, the data size and the machine. A quiet result is evidence for this load and this data only. It does not clear a candidate that needs a year of rows or a real crowd. Say so, and propose the larger test.
