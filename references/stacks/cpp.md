# C and C++

**One request uses:** whatever the server's design says. Find out first: one process per request, one thread per request, or an event loop. In an event loop, one blocking call stops every connection on that thread.

## Limits to check

There are few defaults to lean on. Find where each is set, and report it when it is not.

| Limit | Drogon | Anything else |
| --- | --- | --- |
| I/O threads | **1** | Search for `thread`, `pthread_create`, `fork`, `epoll`, `libevent`, `asio` |
| Database connections | **1** per client, with no query timeout | One global handle? Is it shared safely? |
| Outgoing HTTP | No timeout | libcurl: **no** total timeout, 300 s to connect |
| Body size | 1 MB | Is there one before memory is reserved? |
| Idle connections | Closed after 60 s | Slow clients that never finish? |

## Where work hides

- Synchronous database, file or `sleep` calls in a callback or on the event loop: `execSqlSync`, `PQexec`, `mysql_query`, `curl_easy_perform`.
- Callback style: every path, including each error, must call the callback exactly once. A path that forgets leaves the client waiting. Two calls are a bug.
- Locks: a `std::lock_guard` kept during a copy, a JSON walk or I/O; two mutexes taken in different orders; one mutex for a whole map.
- In-memory stores (`std::unordered_map` as a member): what removes entries? Who can create them?
- Memory that is lost on error paths: `new` or `malloc` before an early `return`, `PQclear`, `mysql_free_result`, `curl_easy_cleanup`. In C, follow each `goto` or `return`.
- Lifetime: a reference, `this` or `string_view` captured by a callback that runs after the object is gone.
- Copies: passing `std::string`, `Json::Value` or `std::vector` by value; growing strings in a loop.
- Coroutines: a parameter taken by reference may be gone after `co_await`.
- Exceptions that cross a callback or C boundary end the process.
- Sizes from the client used in an allocation, or added up without an overflow check.
- Data races are undefined behaviour, not only wrong values.

A crash takes down every request in the process. So give memory errors reachable from a request high priority, and hand suspected memory-safety holes to a security review.

## Cheap evidence

`-fsanitize=address,undefined` and `-fsanitize=thread` on a test build, `valgrind`, `perf top`, `strace -c`, `heaptrack`, `gdb -p <pid> -batch -ex "thread apply all bt"`.
