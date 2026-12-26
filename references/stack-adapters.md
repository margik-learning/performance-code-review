# Stack adapters

The method is the same for every language. What changes is where work hides, which limits apply by default, and how a request gets a thread, a connection and memory. Open **only** the guide for the language in front of you.

| Language | Guide | Covers |
| --- | --- | --- |
| Java | [java.md](stacks/java.md) | Spring, Hibernate, HikariCP, Tomcat, JAX-RS |
| Kotlin | [kotlin.md](stacks/kotlin.md) | Ktor, coroutines, Exposed, Spring in Kotlin |
| Scala | [scala.md](stacks/scala.md) | Play, Slick, Anorm, Akka/Pekko, Cats Effect, ZIO |
| Clojure | [clojure.md](stacks/clojure.md) | Ring, Compojure, Reitit, next.jdbc |
| JavaScript, TypeScript | [node.md](stacks/node.md) | Node, Express, Fastify, NestJS, Prisma, TypeORM, Bun, Deno |
| Python | [python.md](stacks/python.md) | Django, DRF, Flask, FastAPI, SQLAlchemy, Celery |
| Go | [go.md](stacks/go.md) | net/http, gin, GORM, database/sql |
| C#, F#, VB | [dotnet.md](stacks/dotnet.md) | ASP.NET Core, EF Core, Dapper |
| PHP | [php.md](stacks/php.md) | PHP-FPM, Laravel, Symfony, Doctrine, Octane |
| Ruby | [ruby.md](stacks/ruby.md) | Rails, Puma, Active Record, Sidekiq |
| Rust | [rust.md](stacks/rust.md) | Tokio, axum, actix-web, sqlx, Diesel |
| Elixir, Erlang, Gleam | [elixir.md](stacks/elixir.md) | Phoenix, Ecto, OTP processes, Oban |
| Swift | [swift.md](stacks/swift.md) | Vapor, Fluent, Hummingbird |
| C, C++ | [cpp.md](stacks/cpp.md) | Drogon, Crow, nginx modules, hand-written servers |
| Dart | [dart.md](stacks/dart.md) | shelf, dart_frog, isolates |
| Perl | [perl.md](stacks/perl.md) | Mojolicious, Dancer, Plack, DBI |
| Anything else | [other.md](stacks/other.md) | How to work out an unknown runtime in ten questions |

A service often mixes stacks. Read one guide for each language that runs in the traced path.

**How far to trust the numbers.** Defaults in the guides were read in official documentation or in the project's own source in December 2026, on its newest branch. Items marked † come from general knowledge and were not looked up. Your installed version may differ, and a config file often overrides the default. Confirm any number that a finding depends on, in this order: the running configuration, the project's config files, the documentation for the installed version, then this guide.

## Data stores

| Store | Check |
| --- | --- |
| **PostgreSQL** | A foreign key does **not** create an index on the referencing column. `max_connections` is typically 100, so add up pool size × processes × copies. Long transactions delay vacuum. Each connection is a process. `EXPLAIN (ANALYZE, BUFFERS)` runs the statement. |
| **MySQL InnoDB** | A foreign key **does** create that index if none fits. Secondary indexes carry the primary key. Default isolation is repeatable read, with gap locks †. |
| **SQLite** | One writer at a time. Fine for tests; a server that writes from many requests queues on it. |
| **SQL Server, Oracle** | Readers can block writers under SQL Server's default read committed †. Neither indexes a foreign key by itself †. |
| **MongoDB** | Drivers usually allow 100 connections per pool †. Check unbounded arrays, `COLLSCAN` in `explain()`, and one lookup per document. |
| **DynamoDB, Cassandra** | Cost follows the partition. Check hot partitions, `Scan` or `ALLOW FILTERING`, large items and unbounded partitions †. |
| **Redis** | One slow command delays every client. Look for `KEYS`, large values, missing expiry, shared key prefixes, and what the app does when Redis is down. |
| **Elasticsearch, OpenSearch** | Deep paging, wildcard at the start of a term, mapping growth, and refresh after every write †. |
| **Kafka, SQS, RabbitMQ and similar** | Work can be delivered twice. Compare processing time with the lease or visibility time. Check a maximum number of tries, a dead-letter place and hot partitions. |

## Serverless and managed platforms

Each instance may open its own pool, so instances × pool size meets the database limit. Check cold starts, the platform's request time limit, work started after the response, and billing by duration while waiting.
