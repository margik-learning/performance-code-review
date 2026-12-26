# performance-code-review

A skill for AI coding agents such as Claude Code and Codex. It reviews backend code and design for speed, resource use, scaling, reliability and cost.

**It works by reading, not by running load tests.** It follows each API from the request to the database and back, and asks what work it does, what it holds while it waits, and who else needs the same thing. Where only a measurement can give the answer, it proposes the test. It may run a small check on a throwaway local copy, such as looking at a query plan.

## What you get

- Findings in priority order, each with the file and line, the reason, a fix and a way to check it.
- A clear label on each claim: **confirmed issue**, **potential risk** or **requires investigation**.
- A list of suspicions that were checked and dropped.

It has four modes:

| Mode | Use it for |
| --- | --- |
| Quick | One endpoint, one query or a small change |
| Iteration | After each round of your coding agent's work |
| Standard | A pull request, a feature, an incident or a design |
| Full | A whole service, before production |

## Install

Copy this whole folder into your project's skills folder. Keep the folder name `performance-code-review`.

| Tool | One project | All your projects |
| --- | --- | --- |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Codex | `.agents/skills/` | `~/.agents/skills/` |

For example, for Claude Code, from the root of your project:

```bash
mkdir -p .claude/skills
cp -r /path/to/performance-code-review .claude/skills/
```

`SKILL.md` must end up at `.claude/skills/performance-code-review/SKILL.md`. If you cloned this repository, delete the `.git` folder inside the copy before you commit it to your project.

## Use

Start the skill by name, then say what to review.

| Tool | How to start it |
| --- | --- |
| Claude Code | Type `/performance-code-review` and then your request |
| Codex | Write `$performance-code-review` and then your request |
| Other agents that support skills | Copy the folder to that tool's skills folder and ask for "performance-code-review" by name |
| Agents without skills | Write "Read `<folder>/SKILL.md` and follow it", and then your request |

The examples below use Claude Code. In another tool, change only the first word.

**Quick**, for one endpoint or query:

```text
/performance-code-review Quick review: is GET /orders/{id} OK?
```

**Standard**, for a pull request or a feature:

```text
/performance-code-review Standard review of this branch against main. Separate new problems from old ones.
```

**Full**, for a whole service:

```text
/performance-code-review Full review of this service before we go live. We expect about 50 requests a second.
```

If you know your traffic and data size, add them. The answers become more exact.

### After each agent iteration

Yes, you can run it every time your coding agent finishes a piece of work. It then looks only at what changed since the last review, at the code that calls it, and at the resources they share. Paste this:

```text
/performance-code-review Iteration review. Check only what changed since the last review.
Keep the record in performance-review.md. Tell me what is new, fixed and still open,
and end with STOP, CONTINUE or ASK A PERSON. Do not change any code.
```

A round looks like this (invented example):

```text
Round 2 · 2 files, 1 operation and 1 caller · since 4be19c2
New:        F3 · Low · InvoiceApi.java:47 · all columns are read, 4 are used
Fixed:      F1, F2
Verdict:    STOP · no High or Medium issue is open. F3 can wait.
```

- **CONTINUE:** give the named findings back to your agent, then paste the prompt again.
- **STOP:** nothing important from this work is left to fix.
- **ASK A PERSON:** the agent is going round in circles, or the choice is yours to make.

To make it a habit, add this line to your project's `CLAUDE.md` or `AGENTS.md`:

```text
After you change backend code, run an Iteration review with the performance-code-review skill
and keep its record in performance-review.md. Fix what it names, and stop when it says
STOP or ASK A PERSON.
```

The record file lets a new session continue where the last one ended. Commit it to share it with your team, or add it to `.gitignore`. See [both rounds of the example](references/iteration-review.md#example-of-two-rounds).

### The route script

The route script needs Python 3 and nothing else. You can run it by itself; it only reads files:

```bash
python3 -I scripts/list_routes.py <source folder>
```

## Languages

There is a guide for each of these 16 languages. "Tested" means two things: operations in at least one open-source or practice app were reviewed while the guide was written, and the route script was run on a code base that it had not seen before. **The apps were read, not put under load.**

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

For any other language, including Groovy, the skill uses a general list of ten questions. That path is not tested.

## Known limits

- **It misses things.** An earlier version found about two thirds of the known problems in a Java practice app. This version has not been scored in that way.
- **It cannot tell you how much traffic you can handle.** Reading shows why something will slow down, not the exact point where it does. Use a load test for that.
- **The route script gives a starting list.** On 16 unseen code bases, its first run missed almost every route in two of them. Those cases were fixed, but an unfamiliar framework can still give a short or empty list. Compare it with a second search.
- **Default values change between versions.** The numbers in the guides were read in December 2026. Items marked † were not looked up. Confirm any number that a decision depends on.
- **The iteration mode is new.** Its git steps were tried on a small repository. It has not been used on a long real project yet.
- **Results differ between runs and between AI models.** Check a finding before you act on it. No outside expert has checked the skill's findings.

## What is inside

| Path | What it is |
| --- | --- |
| `SKILL.md` | The review method |
| `references/` | Checklists, report format and a worked example with invented data |
| `references/stacks/` | One guide per language, and `other.md` for the rest |
| `scripts/list_routes.py` | Lists likely HTTP routes in a source folder |
| `agents/openai.yaml` | Name, description and icon for Codex |

## License

MIT. See [LICENSE](LICENSE).
