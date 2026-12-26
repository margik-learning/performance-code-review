# Decide the priority

Two careful people should reach the same priority. So do not feel your way to a word. Answer two questions, read the table, and write the code next to the priority, for example `High · A2`.

**1. What is the worst realistic effect?** Take the first letter that is true.

| | Effect |
| --- | --- |
| **A** | Data or money is wrong, lost or doubled. Or operations that have nothing to do with this one stop: a pool is empty, memory runs out, everyone waits for one lock, threads are all stuck. |
| **B** | A step is skipped or a request is refused, and someone can see it and try again. Or this operation, or others that share something with it, gets clearly slower. Or its work grows with stored data or with input, and nothing limits it. |
| **C** | A small cost with a fixed upper limit, paid only by this operation. Or a small wrong value that nobody acts on, such as a view counter that misses one. |

**2. What does it take to happen?**

| | Trigger |
| --- | --- |
| **1** | Normal use of the live path. No bad luck needed. Growth in rows, or in the time since the last restart, counts as normal use. |
| **2** | One ordinary piece of bad luck: a slow dependency, a restart, two users at the same moment, a retry, a second copy, a busy hour. |
| **3** | Only an operator action, a variant that is not the default (when a required parameter has no default, every choice is normal use), or two or more pieces of bad luck together. |

| | 1 | 2 | 3 |
| --- | --- | --- | --- |
| **A** | High | High | Medium |
| **B** | Medium | Medium | Low |
| **C** | Low | Low | Low |

## Cases that flip most often

| Case | Code | Why |
| --- | --- | --- |
| A pooled connection is held during a remote call | A2, High | One slow dependency empties the pool, and unrelated pages stop. |
| The same, with a short total time limit and few callers | B2, Medium | Pages wait, and they recover. Say which limit you relied on. |
| One query per row, page size capped | B1, Medium | |
| One query per row, or a whole list, with no cap | B1, Medium | Raise it to A1 only if you can show the memory or the pool running out. |
| A map, queue or list that only grows | A1, High | Time alone fills the memory. With a small fixed set of keys it is C1. |
| Missing index on a table that grows | B1, Medium | |
| Remote calls one after another, each with a limit | B1, Medium | |
| No time limit on a remote call in a request | A2, High | Threads stay stuck for as long as the other side likes. |
| Two requests can both pass a check, then both write | A2, High | If the duplicate does no harm, C2. |
| Text joined in a loop over a capped list | C1, Low | |

**One finding, several codes?** Use the highest for the heading and write the others at their places. **Many findings with the same priority?** Put first what loses money or data, then what stops everyone, then what is cheapest to fix.

If you do not know one fact that would change the row, use the row that the code supports now, and write the fact: "Medium · B1. A2 if the pool is shared with checkout." Do not lower a priority because the fix is hard, or raise it because the fix is easy.
