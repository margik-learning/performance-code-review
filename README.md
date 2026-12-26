# performance-code-review

**Your page is fast with 10 orders. What happens with 10,000?**

Slow code rarely looks slow. It passes the tests, it works on your laptop, and then real customers arrive. This skill teaches your coding agent to read your backend code like a patient senior engineer: follow one request from the click to the database and back, and ask "what is this waiting for, and who else is waiting too?"

You get a short list of problems, most important first. Each one shows the line, the reason, a fix, and a way to check that the fix worked.

> **One thing to know first:** it finds problems by *reading*. It does not run load tests, though it can do small checks on a local copy if you ask. When only a measurement can give the answer, it says so and tells you which test to run.

**Your route:** [try it](#step-1-try-it-in-2-minutes) → [meet the N+1 problem](#step-2-meet-the-n1-problem) → [review your own code](#step-3-review-your-own-code) → [check only what changed](#step-4-check-only-the-code-that-changed) → [know its limits](#step-5-know-what-it-cannot-do)

---

## Step 1: Try it in 2 minutes

Pick your tool. Run the commands from the main folder of your project.

### Claude Code

1. Download the skill into your project:

   ```bash
   git clone --depth 1 https://github.com/margik-learning/performance-code-review .claude/skills/performance-code-review
   ```

2. Remove its git history, so that it becomes a normal folder in your project:

   ```bash
   rm -rf .claude/skills/performance-code-review/.git
   ```

3. Open Claude Code, type `/performance-code-review`, and add your question.

### Cursor (now called Grok Build)

Cursor was renamed Grok Build in late 2026. The folder is still called `.cursor`, so these steps are for the desktop app under either name.

1. Download the skill into your project:

   ```bash
   git clone --depth 1 https://github.com/margik-learning/performance-code-review .cursor/skills/performance-code-review
   ```

2. Remove its git history:

   ```bash
   rm -rf .cursor/skills/performance-code-review/.git
   ```

3. Check that it arrived: open **Customize** in the sidebar, then **Skills**.
4. In the Agent chat, type `/`, pick `performance-code-review`, and add your question.

Do you use Grok Build in the terminal instead? Use `.grok/skills/` in place of `.cursor/skills/`.

### Codex

1. Download the skill into your project:

   ```bash
   git clone --depth 1 https://github.com/margik-learning/performance-code-review .agents/skills/performance-code-review
   ```

2. Remove its git history:

   ```bash
   rm -rf .agents/skills/performance-code-review/.git
   ```

3. Open Codex, write `$performance-code-review`, and add your question.

### Another tool

1. Copy this folder into the place where your tool looks for skills. Its documentation will tell you where.
2. No skills in your tool? Put the folder anywhere in your project and write: "Read `performance-code-review/SKILL.md` and follow it."

<details>
<summary>On Windows, or want it in all your projects?</summary>

- **Windows:** the `git clone` line is the same. For step 2 in PowerShell, use `Remove-Item -Recurse -Force` and then the same path.
- **All your projects:** put the folder in the same place inside your home folder, for example `~/.claude/skills/`, `~/.cursor/skills/` or `~/.agents/skills/`.
- **Keep the folder name** `performance-code-review`. Some tools need it to match the skill's name.

</details>

### Your first question

You don't need an app for this one. Paste it into your agent. In Codex, change the `/` to `$`.

```text
/performance-code-review Quick review: is this OK?

List<Order> orders = orderRepository.findLatest(50);
for (Order order : orders) {
    Customer customer = customerRepository.findById(order.getCustomerId());
    page.add(order.getId(), customer.getName());
}
```

Before you read the answer, make your own guess: **how many times does this code ask the database for something?**

<details>
<summary>Show the answer</summary>

**51 times.** Once for the list of orders, and then once more for each of the 50 orders. (A cache could make it fewer, and a good review will say so.)

You have just met the most famous performance bug in backend code. Let's give it a name.

</details>

---

## Step 2: Meet the N+1 problem

You need 50 eggs. You drive to the shop, buy **one** egg, and drive home. Then you do it again. 50 times.

The shop is not slow. The *driving* is. That is an **N+1 query**: one query to get a list of N things, and then N more queries to get a detail for each one.

```mermaid
flowchart LR
  A[Open the orders page] --> B[1 query: get 50 orders]
  B --> C[50 queries: one customer each]
  C --> D[51 trips to the database]
```

**Why nobody notices:** with 3 orders on your laptop, 4 queries feel instant. With 50 orders, many users and a database on another machine, all those trips add up.

**The fix:** bring all the eggs home in one trip.

```sql
SELECT o.id, c.name
FROM orders o
JOIN customers c ON c.id = o.customer_id
ORDER BY o.created_at DESC
LIMIT 50;
```

One trip instead of 51. It also hides in places with no visible loop, because many database libraries quietly run a query when you touch `order.customer`. The skill looks for both kinds, and for the same mistake with calls to other services.

N+1 is only one of the things it checks. It also looks for:

- lists with no limit, and searches with no index
- database connections that are held too long or never given back
- calls to other services with no time limit, and retries that make a bad day worse
- caches and queues that only grow
- two users changing the same thing at the same moment

---

## Step 3: Review your own code

Start small. You can always go deeper. These examples use `/`. In Codex, use `$`.

**1. One endpoint or one query? Ask for Quick.**

```text
/performance-code-review Quick review: is GET /orders/{id} OK? Check for N+1 queries too.
```

**2. A pull request or a new feature? Ask for Standard.** It reviews only what the branch changed, plus the code that uses it.

```text
/performance-code-review Standard review of this branch against main. Review only what changed.
Separate new problems from old ones.
```

**3. A whole service, before real users arrive? Ask for Full.**

```text
/performance-code-review Full review of this service before we go live. We expect about 50 requests a second.
```

**Tip:** tell it your numbers if you know them, such as users, requests a second and rows in the big tables. "It depends" then turns into a real answer.

**4. Something important? Ask for a second pass, with fresh eyes.** Start a new session, so that the second reviewer is not charmed by the first report.

```text
/performance-code-review Second pass. Read references/second-pass.md, and use the ledger in review-ledger.tsv.
Find only what the first review missed.
```

For this, tell the first review to keep its ledger in `review-ledger.tsv`. The ledger is a simple list of every route, file and suspicious place, with a verdict for each. A script fails the review if one has no answer.

**5. Can you run the app on your laptop? Let it prove its point.** Ask: "The app can run locally with test data. Do the small runtime checks too." It can count queries, or press one page and watch whether another one suffers. On our practice app, with a pool of only 2 connections, 20 people on one page that kept its database connection while waiting made an unrelated page go from 7 ms to 2 seconds. With the fix, it stayed at 6 ms.

**How to read the result.** Every claim has one of three labels:

| Label | In plain words |
| --- | --- |
| **Confirmed issue** | "It is right here in the code." |
| **Potential risk** | "This will hurt *if* these things happen." |
| **Requires investigation** | "I can't tell by reading. Measure this." |

You also get a list of things that looked wrong and turned out fine, so nobody has to check them again.

---

## Step 4: Check only the code that changed

Your agent writes code fast. It can write slow code fast too. So add a quick check after each round. You don't pay to review the whole app again. It looks at three things only:

- the lines that changed since the last review
- the code that calls them
- anything they share, such as the database connections

1. **Let your agent finish** a piece of work.
2. **Paste this:**

   ```text
   /performance-code-review Iteration review. Check only what changed since the last review.
   Keep the record in performance-review.md. Tell me what is new, fixed and still open,
   and end with STOP, CONTINUE or ASK A PERSON. Do not change any code.
   ```

3. **Do what the last word says:**

   | It says | You do |
   | --- | --- |
   | **CONTINUE** | Give the named problems to your agent, then go back to step 1. |
   | **STOP** | Move on. Nothing important from this work is left to fix. |
   | **ASK A PERSON** | Take a look yourself. The agent is going in circles, or the choice is yours. |

Here is what a round looks like (the example is invented):

```text
Round 2 · 2 files, 1 operation and 1 caller · since 4be19c2
New:        F3 · Low · InvoiceApi.java:47 · all columns are read, 4 are used
Fixed:      F1, F2
Verdict:    STOP · no High or Medium issue is open. F3 can wait.
```

**Want it to happen by itself?** Add this to `AGENTS.md`, or to `CLAUDE.md` for Claude Code:

```text
After you change backend code, run an Iteration review with the performance-code-review skill
and keep its record in performance-review.md. Fix what it names, and stop when it says
STOP or ASK A PERSON.
```

The record file is the skill's memory, so tomorrow's session knows what today's session found. Commit it to share it with your team, or add it to `.gitignore`. Curious how both rounds went? [See the full example](references/iteration-review.md#example-of-two-rounds).

---

## Step 5: Know what it cannot do

A good reviewer tells you what they are not sure about. So here it is.

- **It misses things, and no review by reading can be fool-proof.** Here is what we measured in December 2026. We gave two apps with planted problems to separate AI reviewers, hid the comments that gave the answers away, and had other AI reviewers mark the results.

  | Test | Result |
  | --- | --- |
  | Java practice app, 87 planted problems | **85 found, 2 half found.** The first version of this skill found 60, with a different reviewer. The version just before this one also found 85, so this app is now too easy to show a difference. |
  | New TypeScript app that the skill had never seen, 40 planted problems | **40 of 40**, in two reviews out of two. The version before it did the same. |
  | The same TypeScript app, 75 more real problems that nobody planted | **One review found 40 or 44. With a second pass, 57 or 58.** For the 35 that matter most: 27 or 28, then 31 or 33. |
  | False alarms | 172 findings checked in the source: none was plain wrong, 6 were exaggerated or had a wrong detail. |

  The third line is the honest picture: planted problems are easier than real ones, and **about one real problem in four was still missed after two passes**. The true share is higher, because we can only count what some reviewer found. The apps were small, the planted problems were written with AI help, and nobody has scored it on a big real service yet. A few parts were improved after these tests and were tried on one more small app, but not scored again.
- **The scripts are a safety net, not a brain.** They make sure that every route and file gets an answer. They point at common shapes, such as a query in a loop. They did not see most of the worst problems, and the score did not rise because of them. **The second pass is what found more**, so do not skip it when it matters.
- **Some problems are not in the code.** How many users you can handle, a query plan that turns bad after a year of data, a slow network, settings in your cloud account: reading shows *why* something may slow down, not when. Use the [small checks](references/runtime-checks.md) on a local copy, and a real load test before a big launch.
- **The changed-code check is new.** We tried it for two rounds on one Java practice app. It found all six problems that were planted in a new feature. When told "everything is fixed", it found what was not, and two new problems that the fix had added. It also made mistakes: one report had a wrong line number, one missed three of the pages that a change reached, and the same problem was High in one run and Medium in another. There is now a table for priorities, but in our last test two runs still disagreed on 3 of 40. One app is a small test, and it has not been used on a long real project yet.
- **Default values change between versions.** The numbers in the guides were read in December 2026, and items marked † were not looked up. Check any number before you build a decision on it.
- **Two runs can give two answers,** and so can two AI models.

### Does it know my language?

There is a guide for each of these 16. "Tested" means that real operations in at least one open-source or practice app were reviewed while the guide was written, and that the route script was run on code it had not seen before. **The apps were read, not put under load.**

| Language | Tested | Not tested |
| --- | --- | --- |
| Java | Yes | |
| Kotlin | Yes | |
| Scala | Yes | |
| Clojure | Yes | |
| JavaScript, TypeScript | Yes, on Node | Bun, Deno |
| Python | Yes | |
| Go | Yes | |
| .NET | Yes, C# | F#, Visual Basic |
| PHP | Yes | |
| Ruby | Yes | |
| Rust | Yes | |
| Elixir | Yes | Erlang, Gleam |
| Swift | Yes, small apps | |
| C++ | Yes, example apps | Plain C |
| Dart | Yes, very small samples | |
| Perl | Yes, small apps | |

Yours is not here? The skill works through ten questions about your language first. That path is not tested, so check its answers with extra care.

---

## How many tokens does it use?

Not many. The skill opens a guide only when it needs one, so most of the tokens go to reading *your* code, not to these instructions.

| When | Instructions loaded |
| --- | --- |
| Waiting, before you use it | about 200 (only the name and description) |
| You start it (`SKILL.md`) | about 2,700 |
| Quick review | about 3,700 to 4,400 |
| Changed-code check (step 4) | about 5,800 |
| Standard review | about 5,200 to 9,500 |
| Full review, one language, every guide opened | about 12,800 |

Each row is the total for that review, not an extra on top of the row above. The numbers were counted in December 2026 with OpenAI's `o200k_base` tokenizer. Your tool may count differently, so treat them as a guide. Your code, the agent's thinking and its answer come on top, and they are much bigger. A full review of our 3,600-line test app used about 175,000 tokens in all, and the second pass about 140,000 more.

**To spend less:** ask for Quick on one endpoint, use the changed-code check after each round, and save Full for before you go live.

---

## Look inside

| Open this | To find |
| --- | --- |
| [`SKILL.md`](SKILL.md) | The method, step by step |
| [`references/question-pass.md`](references/question-pass.md) | The 26 questions it asks about every operation, and 7 about the whole service. Useful for humans too. |
| [`references/second-pass.md`](references/second-pass.md) | What the second reviewer looks for |
| [`references/severity.md`](references/severity.md) | How High, Medium and Low are decided |
| [`references/runtime-checks.md`](references/runtime-checks.md) | Small checks on a running local copy |
| [`references/worked-example.md`](references/worked-example.md) | A sample review, with invented data |
| [`references/stacks/`](references/stacks/) | One guide per language |
| [`scripts/list_routes.py`](scripts/list_routes.py) | Lists the routes in your code |
| [`scripts/scan_candidates.py`](scripts/scan_candidates.py) | Lists places with a suspicious shape, such as a query in a loop |
| [`scripts/ledger.py`](scripts/ledger.py) | Keeps the list of verdicts, and fails if one is missing |
| [`scripts/burst.py`](scripts/burst.py) | Sends a short burst of requests to an app on your own computer, and to nothing else |

The scripts need Python 3 and nothing else. The first two only read files, and you can run them by themselves:

```bash
python3 -I scripts/list_routes.py <source folder>
python3 -I scripts/scan_candidates.py <source folder>
```

Treat each list as a start. On 16 code bases that it had not seen, the first run of the route script missed almost every route in two of them. Those two were fixed, but your framework may surprise it as well.

## License

MIT. Use it, change it, share it. See [LICENSE](LICENSE).
