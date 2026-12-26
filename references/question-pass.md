# The question pass

Ask all of these for every operation. "Not applicable" is a fine answer. Skipping is not. Write each "yes" or "not sure" down at once. For many operations, read file by file and keep the questions beside you. You do not need to write 26 answers per route.

**Waiting**
1. Do independent remote calls run one after another? Could they overlap, be batched, or be skipped? Look for calls in a loop and for asking each shard in turn.
2. Does every wait have a limit: remote call, connection borrow, lock, queue? What still runs after the caller gives up?
3. Is a connection, lock or row lock held during a remote call, a slow calculation or a slow client's download?
4. Are retries limited, spaced out and safe to repeat? Multiply tries × timeout × calls to get the longest wait.

**Work that grows**

5. Does the number of queries or calls grow with the rows (N+1: one query for the list, then one per row)? Does the page have a hard limit?
6. Does each filter and sort have a matching index? Try a rare value and a missing value, not only a common one: `ORDER BY id LIMIT 20` can walk the whole table to find a rare match.
7. Does it fetch more than it uses: whole objects to add numbers, every column for a list, every row in memory, large uncompressed answers?
8. Is there a list search, a string join, a pattern compile or a full re-serialisation inside a loop? Is text built for a log level that is off? Is something hashed, signed, compressed or rendered on every call?
9. What happens at the largest value that each input accepts?

**Things that stay**

10. Is everything borrowed given back on every path, including early returns and errors?
11. What removes entries from each map, cache, queue and table? Include sent-message tables, expired entries and automatic clean-up that is switched off.
12. Can a request parameter create a new client, pool, thread, lock or file?

**Contention**

13. Does everyone need the same row or lock? What else runs while it is held? Do two paths take locks in different orders?
14. Can retry-on-conflict loop for ever?
15. Can a report, export or job take the resources that user requests need?
16. Do writes commit one at a time, or one per request for tiny events, where a batch would be safe?

**Correct under pressure**

17. Can an update match no row and still report success? Can a value pass a limit it must not, such as stock below zero?
18. If it fails halfway or runs twice, what is saved, lost or repeated? Is an irreversible step taken before its checks finish?
19. Do cache keys, clean-up commands or summary rebuilds touch data they do not own?
20. What breaks with a second copy running, a restart, a lagging replica, or many entries expiring together?

**Hidden behaviour**

21. Does a framework annotation really take effect here? A call from inside the same class often bypasses it.
22. Does the protection count its own refusals as failures, or protect the wrong limit?
23. Do the measurements see all the work, including the ORM and helper threads?

**Compare**

24. Does every flag, count and filter name the row it is about? "Did this user like *anything*" is easy to write in place of "did this user like *this article*".
25. Do near-twin paths differ (list and feed, create and update, favorite and unfavorite) in order, limit, owner check, transaction or error handling? Explain each difference.
26. Is every "check, then insert" backed by a unique constraint, and is the resulting conflict handled?

**Once for the whole service**

27. Pool size × copies (web and workers): is it below the limit of the database? Can one request need a second connection while it holds the first?
28. Does a health check restart or remove every copy at once when a shared dependency is slow? Does it wait in the same queue as users?
29. At shutdown, what is still running, and is it longer than the time the platform allows? Are open streams closed?
30. Is each time limit shorter than the wait of its caller? Is there one at all for queries, locks and idle transactions?
31. Does every partial index match the filter of its query exactly? Do empty values (NULL) slip past a unique rule?
32. Are locks that belong to a database session, or commands that block, used on a connection that others share?
33. Is a message sent before the commit, or lost if the process stops right after it?
