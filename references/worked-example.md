# Worked example

The app, file names and numbers below are invented to show the format. They are not results from a real review. Copy the shape, not the findings, and never copy a number.

## Quick mode

> **Asked:** "Is `POST /avatars` OK?"
>
> **Not yet. One large picture can stop a whole copy of the service.** (Quick review, source and one small local test.)
>
> **F1 · High · A1 · Confirmed issue · The whole upload is read into memory with no size limit.** `AvatarController.java:52` calls `readAllBytes()`, and no upload limit is set in the configuration. Memory used grows with the file size, times the number of uploads at once. *Executed:* on a local copy with a 256 MB heap, one generated 300 MB file ended in an out-of-memory error. **Fix:** set a maximum size and stream the file to storage. **Check:** repeat the upload; it must be refused with 413 while other pages still answer.
>
> Not checked: whether a proxy in front of the service already limits uploads. If it does, the priority drops to Low.

## Standard mode, one finding with two classes

> **F2 · Medium · B1 · Search asks the price service once per result**
> - **Confirmed issue:** `SearchService.java:88-93` calls the price service inside the result loop. A page of 50 results makes 50 calls, one after another.
> - **Potential risk:** search becomes slow when the price service is slower than usual. This depends on its response time, which was not supplied.
> - **Scale:** added wait = results × time per call. At an assumed 10 ms per call, 50 results add about 0.5 s.
> - **Fix:** ask for all 50 prices in one call. **Cost:** one failed call now loses every price, so decide what the page shows then.
> - **Check (proposed, not run):** count calls per search before and after. It must fall from 50 to 1, with the same prices shown.
> - **Next limit:** the largest batch that the price service accepts.

## Candidate list with endings

| Place | Suspicion | Ending |
| --- | --- | --- |
| `AvatarController.java:52` | Upload size has no limit | Reported, F1 |
| `SearchService.java:88` | One remote call per result | Reported, F2 |
| `SearchService.java:61` | Filter on `city` has no index | Dropped: the index is added in migration 14 |
| `ReportJob.java:30` | Report loads every row | Dropped: the query is limited to one day and reads in batches of 500 |

The two dropped rows matter. Each looked likely from one file, and a second file proved it wrong.
