# Any other language or framework

No guide exists for this stack. The method still works. Answer these ten questions from the project's files and the official documentation **before** you judge anything, and put the answers in the report. Say which came from documentation and which from the code.

1. **What does one request occupy?** A process, a thread, a small task or a callback on an event loop. What is the most there can be at once?
2. **What happens to request number max + 1?** Refused, queued with a limit, or queued without one?
3. **Does waiting cost anything?** If a request waits 5 s for a database, what can nobody else use?
4. **Does a calculation block others?** One lock for the whole interpreter, one event loop, or real parallel threads?
5. **How are database connections shared?** Is there a pool? Its size, and the wait to borrow? Per process or for the whole machine?
6. **What are the default timeouts** for outgoing HTTP, queries and the request itself? Assume "none" until you have seen a number.
7. **Who frees memory, and when?** Garbage collection, reference counts (look for cycles), end of request, or by hand (follow every early exit).
8. **What stays alive between requests?** Globals, statics, singletons, caches, images of the program.
9. **When does the data library run a query?** At the call, at first use, or on access to a property? Does it open transactions by itself?
10. **What hidden code runs around a handler?** Middleware, hooks, macros, generated code, aspects, triggers.

Then run the normal [question pass](../question-pass.md). Search for the general signs: calls in loops, missing limits, borrowed things not returned, checks before inserts, remote calls inside transactions.

**First hints for some stacks** †: 
Groovy (Grails), and anything on the JVM: read [java.md](java.md). 
Crystal, Nim, Zig, D, V: closest to [go.md](go.md) or [cpp.md](cpp.md), so check who frees memory and whether tasks really run in parallel. 
Haskell and OCaml: lazy values that build up in memory, long bracketed resources, async exceptions. 
Lua (OpenResty): blocking calls inside nginx workers, shared dictionaries. 
R (Plumber), Julia: usually one request at a time per process. 
COBOL, ABAP, PL/SQL, Apex: work happens in batches and in the database. Look at cursor loops, commit size, locks and platform limits per transaction.

If the list of routes comes back empty, search by hand for where the server is started and follow it to the router.
