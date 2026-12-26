# The second pass

A reviewer who has found ten problems feels finished. That is when the quiet ones stay behind. The second pass looks only for what the first one left out.

**Who does it.** A new agent with an empty context, if your tool can start one. It gets the source folder, the ledger with its finding titles, the [question pass](question-pass.md), the [severity guide](severity.md) and this page. It does not get the report, because a good story from the first pass makes the same gaps look closed. No second agent? Do it yourself after the first pass is written down, starting from the last file and going backwards.

**What to do**

1. Read every `ok` and `dropped` row in the ledger. Open the line. Is the reason really true *there*? A limit that is somewhere else, a cap that only the default value has, or "the framework does this" without a check is not a reason.
2. Read the files with the fewest finding IDs first, from top to bottom. Ask what each function does on its slowest day.
3. Go through the quiet list below. These were missed most often, because nothing looks broken.
4. A problem counts as covered when a finding title names that cause, even if this place is missing. Then add the place to that finding. Write only what is new: place, what happens, class, priority. Add it to the ledger with the next free finding ID. Changed your mind about a row? Change its verdict and say why.

**The quiet list**

- Remote calls or shard queries one after another that do not need each other's answers.
- Whole objects loaded to show two fields or to add up one number.
- Text or JSON built for a log level that is off.
- Hashing, signing, compressing or rendering in every request, or on the event loop.
- Rows that are done and never deleted: sent messages, finished jobs, old sessions. Clean-up that is switched off.
- A rare or missing value that makes `ORDER BY … LIMIT` walk the whole table.
- A heavy report or job that borrows from the pool that every page uses.
- One counter row that every request updates. One commit for each tiny write.
- A loop that tries again after a conflict, with no last try.
- Many cache entries made together that expire together. Many callers who rebuild the same one.
- An annotation that does nothing, because the class calls itself.
- Settings: pool size times copies against the database limit, time limits that are longer than the caller waits, shutdown that drops work in progress.
- Two pages that should behave the same and do not.

**When to stop.** One second pass is enough. More passes find less and less.
