#!/usr/bin/env python3
"""List places in source code that often cause performance problems. No AI model, only text rules.

Usage: python3 -I scan_candidates.py <source folder>

Prints one line per place:  RULE <tab> file:line <tab> function <tab> what to check
Every line is a question for the reviewer, not a finding. Many lines will turn out to be fine.
A short list or an empty list does not mean that the code is fine.

It reads functions, loops, SQL text and schema files, and follows calls by name for a few steps,
so it can see a query inside a helper that is called in a loop. It does not know types.
Reads files and prints. It never runs or changes the reviewed code.
"""
import bisect
import collections
import os
import pathlib
import re
import sys

sys.dont_write_bytecode = True  # leave no files in the skill's folder
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from list_routes import SKIP, TEST_FILE, without_comments  # noqa: E402

BRACE = {".java", ".kt", ".scala", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".cs", ".php", ".rs", ".swift",
         ".cc", ".cpp", ".cxx", ".c", ".h", ".hpp", ".dart", ".pl", ".pm", ".groovy"}
INDENT = {".py", ".rb", ".ex", ".exs"}
JS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
CODE = BRACE | INDENT | {".clj"}

RULES = {
    "query-in-loop": "a database call runs once per item; can it be one query?",
    "remote-in-loop": "a remote call runs once per item; can it be batched or run side by side?",
    "remote-in-sequence": "several remote calls run one after another; are they independent?",
    "held-during-remote": "a connection, transaction or lock is held during a remote call or a sleep",
    "held-during-work": "a lock is held during heavy work or a database call",
    "nested-locks": "two locks are taken; does every path take them in the same order?",
    "no-timeout": "no time limit was found for this remote client in this file; look for one in shared configuration",
    "retry-loop": "a loop repeats after a failure or conflict; is it limited, spaced out and safe to repeat?",
    "not-released": "something is borrowed without a block that always gives it back; check early returns and errors",
    "only-grows": "entries are added here and nothing in this file removes them",
    "no-limit": "this reads rows with no limit; what is the largest result?",
    "offset-paging": "OFFSET reads and throws away all earlier rows",
    "no-index": "no index that starts with this column was found in the schema files",
    "rare-value": "filters on one column, sorts on another, with a LIMIT; try a rare value",
    "full-scan": "an aggregate over many rows on each call; what does it cost as the table grows, and whose pool does it use?",
    "add-in-code": "objects are loaded and then added up or counted in code; could the database do it?",
    "write-in-loop": "rows are written or committed one at a time; can they be batched?",
    "hot-row": "an UPDATE changes a counter in place; do many requests need the same row?",
    "maybe-no-row": "an UPDATE or DELETE whose row count is not checked in this function; what if no row matched?",
    "check-then-write": "a read decides a later write; what if two requests do it together?",
    "slow-in-loop": "text joining, list search, pattern compile, or JSON work inside a loop",
    "log-text": "log text is built before the level is checked",
    "heavy-cpu": "expensive CPU work such as hashing, signing, compression or rendering; how often, and on which thread?",
    "new-client": "a client, pool, thread or executor is created inside a function; is it reused and closed?",
    "no-queue-limit": "work is queued or started with no limit, and may be lost at a restart",
    "same-expiry": "a cached value gets a fixed lifetime; do many expire together, and do many callers rebuild at once?",
    "local-state": "state is kept in this process; is each entry removed on every path, and what happens with a second copy or a restart?",
    "self-call": "a method with a framework annotation is called from its own class; does the annotation still work?",
    "never-deleted": "rows are inserted and no DELETE, TRUNCATE or partition for this table was found",
    "cleanup-off": "automatic clean-up is switched off for this table",
    "big-answer": "a request value sets how much work is done; is there a hard maximum?",
    "blocks-thread": "a blocking call; is it on an event loop or a small thread pool?",
}

WORDS = {"if", "for", "while", "switch", "catch", "return", "new", "else", "do", "try", "synchronized", "function", "when",
         "match", "foreach", "lock", "using", "with", "throw", "await", "yield", "elif", "unless", "until", "case", "super",
         "sizeof", "loop", "guard", "defer", "go", "select", "constructor", "assert", "print", "defmodule", "def", "lambda"}
# Names so common that a match in another file means nothing without a matching receiver.
COMMON = {"get", "set", "add", "call", "run", "of", "map", "send", "one", "put", "remove", "find", "all", "list", "create", "update",
          "delete", "save", "load", "read", "write", "open", "close", "start", "stop", "apply", "execute", "query", "handle", "main",
          "init", "index", "show", "store", "destroy", "next", "push", "pop", "reply", "json", "render", "process", "exec", "fetch",
          "count", "sum", "first", "last", "page", "item", "items", "order", "view", "size", "clear", "check", "test", "join", "log",
          "text", "body", "parse", "format", "build", "use", "then", "filter", "each", "enter", "leave", "work", "end", "error",
          "status", "value", "name", "key", "data", "state", "reset", "copy", "min", "max", "keys", "values", "sort", "append"}

SQL_START = r"\s*(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM|WITH\s+\w+|MERGE|select\s+\w+|insert\s+into|update\s+\w+\s+set|delete\s+from|from\s+[A-Z]\w+\s)\b"
STRING = re.compile(r'"""(.*?)"""|\'\'\'(.*?)\'\'\'|`((?:[^`\\]|\\.)*)`|"((?:[^"\\\n]|\\.)*)"|\'((?:[^\'\\\n]|\\.)*)\'|<<[~-]?[\'"]?([A-Z]+)[\'"]?.*?\n(.*?)\n\s*\6', re.S)

DB_CALL = re.compile(
    r"\.(?:executeQuery|executeUpdate|executeBatch|prepareStatement|createQuery|createNativeQuery|createSelectionQuery|"
    r"fetch_?(?:all|one|row|val|many)|fetchrow|findBy\w+|findAll\w*|find_by\w*|findUnique\w*|findMany|findFirst\w*|findOne\w*|findByPk|"
    r"save(?:All|AndFlush)|bulk_create|QueryRow\w*|QueryContext|ExecContext|SaveChanges\w*|ToList(?:Async)?|FirstOrDefaultAsync|SingleAsync|"
    r"queryFor\w+|getResultList|getSingleResult|get_or_create|scalar_one\w*|executemany|query_as|query_scalar)\s*[(<]"
    r"|\b(?:\w*[rR]epo(?:sitory)?|\w*[dD]ao|\w*[dD]b|session|entityManager|em|jdbc\w*|\w*[cC]onn(?:ection)?|cursor|cur|tx|trx|txn|pgPool|\w*[pP]ool|prisma(?:\.\w+)?|knex|pg|sql|pdo|stmt|dbh|sth|sqlx|DB|Repo|\w+Model)(?:\(\))?"
    r"\??(?:\.|->|::)(?:query|execute|exec|save|persist|merge|flush|find|findById|get|one|all|first|select|insert\w*|update\w*|delete\w*|create|upsert\w*|"
    r"count|aggregate|groupBy|raw|table|where|prepare|do|run|scalars?|preload|Query|Exec|Get|Select|Find|First|Create|Save|Where|Raw)!?\s*[(<]"
    r"|\.objects\.\w+\(|\bsqlx::query|\bjdbc/(?:execute|query|insert|update|delete)|->(?:query|prepare|execute|fetchAll)\(|\bActiveRecord\b|\b[A-Z]\w+\.(?:find|find_by|where|create!?|find_each)\s*[({]")
REMOTE_CALL = re.compile(
    r"\baxios\b(?:\.\w+)?\(|\b(?:requests|httpx)\.(?:get|post|put|patch|delete|request)\(|\bgot(?:\.\w+)?\(|"
    r"\.retrieve\(\)|\brestTemplate\.|\bBodyHandlers\.|\.exchangeTo\w+\(|\bhttp\.(?:Get|Post|PostForm|Do|request|get|post)\(|"
    r"\b\w*[hH]ttp(?:Client)?\.(?:Do|Get|Post|Send|send|sendAsync|get|post|put|request|SendAsync|GetAsync|PostAsync|GetStringAsync|GetFromJsonAsync|PostAsJsonAsync|execute|newCall)\(|"
    r"\bNet::HTTP\b|\bFaraday\b|\bHTTParty\b|\bHTTPoison\.|\bReq\.(?:get|post)!?|\bTesla\.|\bcurl_exec\(|\bHttp::\w+\(|->request\(|\breqwest::|"
    r"\bURLSession\b|\bLWP::|\$ua->|\bclj-http|\(client/(?:get|post)|\bs3\w*\.\w+\(|\bsend_?[mM]ail\(|\bmailer\.\w+\(|\.deliver_now|\bstub\.\w+\(|"
    r"\.requestFactory\(|\bstripe\.\w+|\burlopen\(|\baiohttp\b.*\.get\(|\bsession\.(?:post|put)\(\s*[\"'f]")
JS_FETCH = re.compile(r"(?<![.\w])fetch\(")
LOOP_HEAD = re.compile(r"(?<![\w.])(?:for|foreach|while)\s*(?:await\s*)?\(|(?<![\w.])(?:for|while|loop)\b(?=[^\n;(]*\{)|(?<![\w.])do\s*\{")
LOOP_CALL = re.compile(r"(?<!Optional)\.(forEach|map|flatMap|each|each_with_index|find_each|for_each|mapToObj|mapM_|traverse|mapNotNull|map_async|foreach|parTraverse|filterAsync)\s*(?=[({])|\bEnum\.(?:each|map|flat_map)\(|\barray_map\(")
LOCK = re.compile(r"\bsynchronized\s*\(|(?<!un)(?<!Try)\b(?:lock|Lock|RLock|mutex|mu|\w+(?:Lock|Mutex|_lock|_mutex|\.mu))\.(?:lock|Lock|acquire|RLock|synchronize)\b|\block\s*\(\s*\w+\s*\)\s*\{|\bwith\s+\w*(?:lock|mutex)\w*\s*:|\bpg_advisory_(?:xact_)?lock\b|\bFOR\s+UPDATE\b(?!\s+SKIP)")
BORROW = re.compile(r"\b(?:getConnection|get_connection|openSession|borrowObject|pool\.(?:connect|acquire|getconn|checkout|Acquire|Get)|\w*[pP]ool\.connect|DriverManager\.\w+|createClient)\s*\(|\b(?:db|DB|pool)\.(?:Begin|BeginTx|Query|QueryContext|Conn)\(|\b(?:\w*[sS]emaphore|slots|permits|\w*[lL]imit(?:er)?)\.acquire\(|\bnew\s+(?:FileInputStream|FileReader|FileWriter|BufferedReader|HttpClient|SqlConnection|NpgsqlConnection)\s*\(")
OPEN_FILE = re.compile(r"(?<![\w.])open\(")
TX_HEAD = re.compile(r"(?:@Transactional\b|\bsetAutoCommit\(\s*(?:false|\w+[^)]*)\)|\bBEGIN\b|\.transaction\s*[({]|\$transaction\s*\(|\btransaction\.atomic|\bRepo\.transaction|\bwithTransaction\s*\(|\bBeginTransaction\w*\(|\bDB::transaction|\bActiveRecord::Base\.transaction|\.begin\(\)|\.Begin\(|\.BeginTx\()")
WAIT = re.compile(r"\bThread\.sleep\(|\btime\.sleep\(|\btime\.Sleep\(|\bsleep\(|\bTask\.Delay\(|\busleep\(|\bLockSupport\.park\w*\(")
SLEEP_ANY = re.compile(WAIT.pattern + r"|\bsetTimeout\(|\bdelay\(|backoff|jitter|\bpause\(", re.I)
CPU = re.compile(r"\b(?:bcrypt|scrypt|pbkdf2|argon2)\w*|\bPBEKeySpec\b|\bSignature\.getInstance|\bcreateSign\(|\bKeyPairGenerator\b|\bMessageDigest\.getInstance|\bhashSync\(|\b(?:gzip|deflate|brotliCompress)\w*Sync\(|\bGZIPOutputStream\b|\bgzip\.(?:compress|NewWriter)|\b(?:render|generate|create)\w*(?:Pdf|PDF|Image|Thumbnail|Document|Report)\(|\bImageIO\.|\bsharp\(|\bPIL\b|\bcreateHash\(|\bhashlib\.\w+", re.M)
BLOCKING = re.compile(r"\b(?:read|write|append|copy|exec|spawn|exists|stat|lstat|mkdir|readdir|unlink|rm|rename|scrypt|pbkdf2|hash|compare|genSalt|gzip|gunzip|deflate|inflate|brotli)\w*Sync\(|\.block\(\)|\brunBlocking\b|\.Result\b(?!\w)|\.Wait\(\)|\.GetAwaiter\(\)\.GetResult|\btime\.sleep\(|\bThread\.sleep\(|\bblock_on\(|\bexecSync\b")
GROW_NAME = r"(?:Map|HashMap|ConcurrentHashMap|ConcurrentMap|TreeMap|List|ArrayList|CopyOnWriteArrayList|Set|HashSet|Queue|Deque|Dictionary|ConcurrentDictionary|ConcurrentBag|HashSet|defaultdict|dict|deque)"
FIELD = re.compile(
    rf"^[ \t]*(?:(?:private|public|protected|internal|static|final|readonly|volatile|lazy|override|const|let|var|val|export|mutable|my|our|this\.)\s*)*"
    rf"(?:[\w.]*{GROW_NAME}\s*<[^=;\n]*>\s+(\w+)\s*[=;{{]|(?:this\.|self\.|@)?(\w+)\s*(?::[^=\n]+)?=\s*(?:new\s+[\w.]*{GROW_NAME}\b|[\w.]*{GROW_NAME}\s*[(<]|\{{\s*\}}\s*;?\s*$|\[\s*\]\s*;?\s*$|make\(map|(?:mutable)?(?:Map|List|Set)Of\b|mutable\w+Of\b|map\[))", re.M)
GO_FIELD = re.compile(r"^\s*(\w+)\s+(?:map\[|\[\][\w*.]+\s*$)", re.M)


def blank_inline(text, suffix):
    if suffix in BRACE:
        text = re.sub(r"(?m)(?<=[\s;{})])//[^\n]*", lambda m: " " * len(m[0]), text)
        text = re.sub(r"/\*\*?(?=[\s*]).*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), text, flags=re.S)
    elif suffix in {".py", ".rb", ".ex", ".exs"}:
        text = re.sub(r"(?m)(?<=\s)#(?!\{)[^\n\"']*$", lambda m: " " * len(m[0]), text)
    return text


def mask_strings(text):
    """Same length, string contents replaced, so that brackets inside strings do not count."""
    return STRING.sub(lambda m: m[0][0] + re.sub(r"[^\n]", "_", m[0][1:-1]) + m[0][-1] if len(m[0]) > 1 else m[0], text)


def pairs(mask):
    """Start of each bracket to its end."""
    stack, out, close = [], {}, {")": "(", "}": "{", "]": "["}
    for i, ch in enumerate(mask):
        if ch in "({[":
            stack.append((ch, i))
        elif ch in close:
            for j in range(len(stack) - 1, max(-1, len(stack) - 4), -1):
                if stack[j][0] == close[ch]:
                    out[stack[j][1]] = i
                    del stack[j:]
                    break
    return out


class Source:
    def __init__(self, root, path):
        self.path, self.rel, self.suffix = path, str(path.relative_to(root)), path.suffix
        raw = path.read_text(encoding="utf-8", errors="replace")
        self.text = blank_inline(without_comments(raw, self.suffix), self.suffix)
        self.mask = mask_strings(self.text)
        self.pair = pairs(self.mask)
        self.lines = [0] + [m.end() for m in re.finditer("\n", self.text)]
        self.strings = [(m.start(), m.end(), next((g for i, g in enumerate(m.groups()) if g is not None and i != 5), ""))
                        for m in STRING.finditer(self.text)]
        self.functions = self.find_functions()
        self.loops = self.find_loops()

    def line(self, at):
        return bisect.bisect_right(self.lines, at)

    def by_indent(self, at):
        """End of the block that starts on the line of `at`, judged by indentation."""
        n = self.line(at) - 1
        head = self.text[self.lines[n]:self.lines[n + 1] if n + 1 < len(self.lines) else None]
        depth, last = len(head) - len(head.lstrip()), n
        for k in range(n + 1, len(self.lines)):
            row = self.text[self.lines[k]:self.lines[k + 1] if k + 1 < len(self.lines) else None]
            if row.strip():
                if len(row) - len(row.lstrip()) <= depth and not re.match(r"\s*[)\]}]", row):
                    break
                last = k
        return self.lines[last + 1] if last + 1 < len(self.lines) else len(self.text)

    def find_functions(self):
        out = []
        if self.suffix in BRACE:
            for m in re.finditer(r"(?<![\w.@])([A-Za-z_$][\w$]*)\s*(?:<[^<>()]*>)?\s*\(", self.mask):
                if m[1] in WORDS or re.search(r"\bnew\s+[\w.]*$", self.mask[max(0, m.start() - 40):m.start()]):
                    continue
                end = self.pair.get(m.end() - 1)
                if end is None:
                    continue
                tail = re.compile(r"\s*(?:->\s*[\w<>:&\s,']+|:\s*[^={;\n]+(?:\{[^}\n]*\}[^={;\n]*)?|throws\s+[\w.,\s]+|const|override|noexcept|async\*?|where\s[^{]*|\(?[\w*.\[\], ]+\)?)?\s*(=>|=)?\s*\{").match(self.mask, end + 1)
                if tail and self.pair.get(tail.end() - 1):
                    out.append((m[1], m.start(), tail.end() - 1, self.pair[tail.end() - 1]))
                elif self.suffix in {".kt", ".scala", ".dart"}:
                    one = re.match(r"[^\n{=]*=>?\s*[^\n]+", self.mask[end + 1:])
                    if one and re.search(r"\b(?:fun|def)\s+$", self.mask[max(0, m.start() - 12):m.start()]):
                        out.append((m[1], m.start(), end + 1, end + 1 + one.end()))
            # const load = async (x) => {...}   and   name: function (...) {...}
            for m in re.finditer(r"\b([\w$]+)\s*(?::[^=\n(]+)?[=:]\s*(?:async\s*)?(?:function\s*)?\(", self.mask):
                end = self.pair.get(m.end() - 1)
                if end is None:
                    continue
                tail = re.match(r"\s*(?::\s*[^=]+?)?\s*=>\s*|\s*\{", self.mask[end + 1:end + 400])
                if tail:
                    at = end + 1 + tail.end()
                    if tail[0].rstrip().endswith("{"):
                        at -= 1
                    stop = self.pair.get(at) if self.mask[at:at + 1] == "{" else self.statement_end(at)
                    out.append((m[1], m.start(), at, stop or at))
            # route handlers and other callbacks without a name
            for m in re.finditer(r"\.(get|post|put|patch|delete|all|use|on|process)\(", self.mask):
                if self.suffix in {".js", ".ts", ".mjs", ".cjs", ".tsx"} and self.mask[m.end():m.end() + 1] in "\"'`" and self.pair.get(m.end() - 1):
                    if re.search(r"=>|function", self.mask[m.end():self.pair[m.end() - 1]]):
                        label = self.text[m.end():m.end() + 60].split(self.text[m.end()])[1]
                        out.append((f"{m[1]} {label}", m.start(), m.end(), self.pair[m.end() - 1]))
            for m in re.finditer(r"\bsub\s+(\w+)\s*\{", self.mask):
                if self.pair.get(m.end() - 1):
                    out.append((m[1], m.start(), m.end() - 1, self.pair[m.end() - 1]))
        elif self.suffix in INDENT:
            for m in re.finditer(r"^[ \t]*(?:async\s+)?(?:def|defp)\s+(?:self\.)?([\w?!]+)", self.mask, re.M):
                out.append((m[1], m.start(1), m.end(), self.by_indent(m.start(1))))
        else:
            for m in re.finditer(r"\((?:defn-?|defmethod|defmacro)\s+(?:\^\S+\s+)?([^\s\[\]()]+)", self.mask):
                out.append((m[1], m.start(), m.end(), self.pair.get(m.start(), m.end())))
        out = [f for f in out if f[3] > f[2]]
        return sorted({(f[2], f[3]): f for f in out}.values(), key=lambda f: f[1])

    def statement_end(self, at):
        """End of one statement: the next ; at the same depth, or the end of the bracket around it."""
        i = at
        while i < len(self.mask):
            ch = self.mask[i]
            if ch in "({[" and i in self.pair:
                i = self.pair[i]
                if ch == "{" and self.mask[at:i].lstrip().startswith(("{", "for", "if", "while", "try", "switch")):
                    return i
            elif ch in ";)}]":
                return i
            i += 1
        return i

    def find_loops(self):
        out = []
        if self.suffix in BRACE:
            for m in LOOP_HEAD.finditer(self.mask):
                at = m.end()
                if m[0].endswith("("):
                    at = self.pair.get(m.end() - 1, m.end()) + 1
                elif not m[0].endswith("{"):
                    at = self.mask.find("{", m.end())
                else:
                    at = m.end() - 1
                while at < len(self.mask) and self.mask[at] in " \n\t\r":
                    at += 1
                end = self.pair.get(at) if self.mask[at:at + 1] == "{" else self.statement_end(at)
                if end and end > at:
                    out.append((m.start(), at, end))
        elif self.suffix in INDENT:
            for m in re.finditer(r"^[ \t]*(?:async\s+)?(?:for|while|until|loop)\b", self.mask, re.M):
                out.append((m.start(), m.end(), self.by_indent(m.end() - 1)))
            for m in re.finditer(r"[\[({][^\[\](){}\n]{0,300}?\bfor\s+\w+[^\n]*?\bin\b", self.mask):
                if m.start() in self.pair:
                    out.append((m.start(), m.start(), self.pair[m.start()]))
            for m in re.finditer(r"\.(?:each|map|flat_map|find_each|each_with_index|times)\b[^\n]*\bdo\b", self.mask):
                out.append((m.start(), m.end(), self.by_indent(m.start())))
        else:
            for m in re.finditer(r"\((?:doseq|for|map|mapv|run!|mapcat|dotimes|loop|pmap)\s", self.mask):
                out.append((m.start(), m.start(), self.pair.get(m.start(), m.end())))
        for m in LOOP_CALL.finditer(self.mask):
            at = m.end() if self.mask[m.end():m.end() + 1] in "({" else m.end() - 1
            if at in self.pair:
                out.append((m.start(), at, self.pair[at]))
        return out

    def function_at(self, at):
        inside = [f for f in self.functions if f[1] <= at <= f[3]]
        return max(inside, key=lambda f: f[1]) if inside else None


class Scan:
    def __init__(self, root):
        self.root, self.sources, self.schema, self.hits = pathlib.Path(root), [], [], {}
        self.skipped = 0
        for folder, names, files in os.walk(self.root):
            names[:] = sorted(n for n in names if (n not in SKIP or n == "migrations") and not n.startswith("."))
            for name in sorted(files):
                path = pathlib.Path(folder, name)
                if path.is_symlink() or TEST_FILE.search(name) or path.suffix not in CODE | {".sql", ".prisma"}:
                    continue
                if path.stat().st_size > 600_000 or ".min." in name or self.generated(path):
                    self.skipped += 1
                    continue
                if path.suffix in {".sql", ".prisma"} or "migrations" in path.parts or name == "schema.rb":
                    self.schema.append((str(path.relative_to(self.root)), path.read_text(encoding="utf-8", errors="replace")))
                if path.suffix in CODE and "migrations" not in path.parts:
                    self.sources.append(Source(self.root, path))
        self.sql_names()
        self.kinds()

    @staticmethod
    def generated(path):
        """Bundled browser code has very long lines and is not what we review."""
        if path.suffix not in {".js", ".mjs", ".cjs"}:
            return False
        text = path.read_text(encoding="utf-8", errors="replace")
        return max(map(len, text.splitlines()), default=0) > 2000

    def hit(self, rule, source, at, extra=""):
        f = source.function_at(at)
        name, line = f[0] if f else "(top level)", source.line(at)
        key = (rule, source.rel, name, f[1] if f else 0) if rule not in ("no-index", "never-deleted", "only-grows", "local-state") else (rule, source.rel, extra, 0)
        if key not in self.hits or self.hits[key][0] > line:
            self.hits[key] = (line, name, extra)

    # ---- What does each function do? ----
    def sql_names(self):
        """Names of constants that hold SQL, such as FIND_ITEMS."""
        self.sql, self.constants = [], collections.defaultdict(list)
        for s in self.sources:
            for start, end, body in s.strings:
                if re.match(SQL_START, body):
                    before = re.search(r"([A-Za-z_]\w*)\s*(?::\s*[\w&' ]+)?=\s*(?:[a-z]*|\w+\()\s*$", s.text[max(0, start - 60):start])
                    # A statement can go on in later strings: SELECT + "WHERE ...", or query += "..."
                    full, at = body, end
                    for a, b, more in s.strings:
                        if a >= at and re.fullmatch(r"[\s+.\w()?:]{0,80}", s.text[at:a]) and "+" in s.text[at:a]:
                            full, at = full + " " + more, b
                    self.sql.append((s, start, full))
                    if before:
                        self.constants[before[1]].append((s, body))
        for s in self.sources:   # HEAD + "WHERE o.id = ?"
            for m in re.finditer(r"\b([A-Z][A-Z0-9_]+)\s*\+\s*(?=[\"'`])", s.text):
                known = [b for t, b in self.constants.get(m[1], []) if t is s]
                tail = next((b for a, _, b in s.strings if a == m.end()), "")
                if known and tail:
                    self.sql.append((s, m.start(), known[0] + " " + tail))

    def direct(self, s, start, end):
        """Positions of direct database and remote calls between two points."""
        db = [m.start() for m in DB_CALL.finditer(s.mask, start, end)]
        remote = [m.start() for m in REMOTE_CALL.finditer(s.mask, start, end)]
        if s.suffix in JS:
            remote = sorted(remote + [m.start() for m in JS_FETCH.finditer(s.mask, start, end)])
        for a, b, body in s.strings[bisect.bisect_left(s.strings, (start,)):]:
            if a >= end:
                break
            if re.match(SQL_START, body) and re.search(r"\(\s*[^;(]*$", s.mask[max(start, a - 200):a]):
                db.append(a)
        for m in re.finditer(r"[(,]\s*([A-Z][A-Z0-9_]{2,})\b", s.mask[start:end]):
            if m[1] in self.constants:
                db.append(start + m.start(1))
        return sorted(p for p in db if p not in remote), remote

    def kinds(self):
        self.does = collections.defaultdict(set)      # (file, function name) -> {"db", "remote", ...}
        self.where = collections.defaultdict(set)     # function name -> files
        self.owners = collections.defaultdict(set)    # file -> class names, in lower case
        self.calls = {}
        for s in self.sources:
            self.owners[s.rel] = {re.sub(r"[^a-z0-9]", "", s.path.stem.lower())} | {c.lower() for c in re.findall(r"\b(?:class|object|module|interface|struct)\s+(\w+)", s.mask)}
            for name, _, start, end in s.functions:
                key = (s.rel, name)
                db, remote = self.direct(s, start, end)
                self.does[key] |= ({"db"} if db else set()) | ({"remote"} if remote else set())
                self.where[name].add(s.rel)
        for s in self.sources:
            self.calls[s.rel] = [(m.start(2), (m[1] or "").rstrip(".?->:") or ("?" if s.mask[max(0, m.start() - 1):m.start()] in tuple(".>:") else ""), m[2]) for m in
                                 re.finditer(r"((?:[\w$]+(?:\(\))?(?:\?\.|\.|->|::))?)([\w$]+[!?]?)\s*(?=\(|\s*::?\s*\()|(?<=::)()(\w+)", s.mask) if m[2] and m[2] not in WORDS]
        for _ in range(4):
            changed = False
            for s in self.sources:
                for name, _, start, end in s.functions:
                    key = (s.rel, name)
                    for at, receiver, called in self.calls_between(s, start, end):
                        new = self.does_call(s, receiver, called) - self.does[key]
                        if new:
                            self.does[key] |= new
                            changed = True
            if not changed:
                break

    def calls_between(self, s, start, end):
        rows = self.calls[s.rel]
        for i in range(bisect.bisect_left(rows, (start,)), len(rows)):
            if rows[i][0] >= end:
                return
            yield rows[i]

    def does_call(self, s, receiver, called):
        homes = self.where.get(called)
        if not homes:
            return set()
        plain = receiver in ("", "this", "self", "@", "$this", "Self")
        if s.rel in homes and plain:
            return self.does[(s.rel, called)]
        want = re.sub(r"[^a-z0-9]", "", receiver.lower().split(".")[-1])
        named = [h for h in homes if want and len(want) > 2 and any(want in o or (len(o) > 3 and o in want) for o in self.owners[h])]
        if named:
            return set.union(*(self.does[(h, called)] for h in named))
        if called not in COMMON and len(called) > 4 and len(homes) == 1:
            return self.does[(next(iter(homes)), called)]
        return set()

    def reaches(self, s, start, end, kind):
        db, remote = self.direct(s, start, end)
        found = list(db if kind == "db" else remote)
        for at, receiver, called in self.calls_between(s, start, end):
            if kind in self.does_call(s, receiver, called):
                found.append(at)
        return sorted(set(found))

    # ---- The rules ----
    def loops(self, s):
        for head, start, end in s.loops:
            body = s.mask[start:end]
            # rows that a driver hands over one by one are not a query per row
            for rule, kind in (("query-in-loop", "db"), ("remote-in-loop", "remote")):
                at = self.reaches(s, start, end, kind)
                if at:
                    self.hit(rule, s, at[0])
            if re.search(r"executeUpdate\(|\.commit\(|\.save\(|INSERT\s+INTO|\.create\(|\.persist\(|SaveChanges|\.insert\w*\(", s.text[start:end]):
                self.hit("write-in-loop", s, head)
            slow = re.search(r"\+=\s*[\"'`f$]|\b(\w+)\s*=\s*\1\s*\+\s*[\"'`]|\+=\s*\w+[^;\n]*\+\s*[\"'`]|\.(?:contains|includes|indexOf|find|findIndex|some|filter|matches|replaceAll)\(|Pattern\.compile\(|\bre\.compile\(|new RegExp\(|regexp\.(?:MustCompile|Compile)\(|JSON\.(?:parse|stringify)\(|writeValueAs\w+\(|json\.dumps\(|\bin\s+\w*(?:list|List)\b|\.\.\.\w+[,\s\]}]", body)
            if slow and s.function_at(head):
                self.hit("slow-in-loop", s, start + slow.start())
            header = s.mask[head:start + 1]
            endless = re.match(r"(?:for\s*\(\s*;?[^;]*;\s*;|while\s*\(?\s*(?:true|1|True)\b|for\s*\{|loop\b|do\s*\{)", header) or re.search(r"\b(?:attempt|retr(?:y|ies)|tries|done|ok|success)\w*\b", header, re.I)
            if endless and (re.search(r"\b(?:catch|except|rescue|err\s*!=\s*nil|version)\b", s.text[start:end])) and self.reaches(s, start, end, "remote") + self.reaches(s, start, end, "db"):
                self.hit("retry-loop", s, head, "no pause seen" if not SLEEP_ANY.search(s.mask, start, end) else "")
            if re.search(r"\b(?:executor|pool|queue|\w*[eE]xecutor|\w*[qQ]ueue)\w*\.(?:submit|execute|add|push|offer)\(|\bgo\s+func|\basyncio\.create_task\(|\bTask\.Run\(|Thread\w*\.(?:start|of\w+)\(|\bnew Thread\(", body):
                self.hit("no-queue-limit", s, head)

    def held(self, s):
        blocks = []
        for m in LOCK.finditer(s.text):
            f = s.function_at(m.start())
            if not f:
                continue
            brace = s.mask.find("{", m.end())
            end = s.pair.get(brace, f[3]) if "synchronized" in m[0] or m[0].rstrip().endswith("{") else (s.by_indent(m.start()) if s.suffix == ".py" and m[0].startswith("with") else f[3])
            blocks.append((m.start(), m.end(), end, "lock"))
        for m in TX_HEAD.finditer(s.text):
            f = s.function_at(m.start())
            if m[0].startswith("@"):
                f = next((g for g in s.functions if g[1] > m.end()), None)
                if f and f[1] - m.end() < 400:
                    blocks.append((f[2], f[2], f[3], "transaction"))
            elif f:
                blocks.append((m.start(), m.end(), f[3], "transaction"))
        # a callback that is handed a connection:  withConnection(c -> {...}),  pool.use(async (c) => {...})
        for m in re.finditer(r"\b(?:with|in|use|using|run)\w*(?:Connection|Transaction|Session|Tx|Conn|Client)\w*\s*\(|\bpool\.use\(", s.mask):
            end = s.pair.get(m.end() - 1)
            if end and re.search(r"->|=>|\{|::|function|lambda", s.mask[m.end():end]):
                blocks.append((m.start(), m.end(), end, "connection"))
        for m in BORROW.finditer(s.mask):
            f = s.function_at(m.start())
            if f and re.search(r"onn|ession|pool|Begin", m[0]):
                blocks.append((m.start(), m.end(), f[3], "connection"))
        for head, start, end, what in blocks:
            text = s.mask[start:end]
            stop = re.search(r"\.(?:commit|Commit|release|unlock|Unlock|close|Close)\(\s*\)\s*;?\s*\n(?!\s*\}?\s*(?:catch|finally))", text)
            limit = start + stop.start() if stop and what != "connection" else end
            for at in self.reaches(s, start, limit, "remote")[:1]:
                self.hit("held-during-remote", s, at, what)
            wait = WAIT.search(s.mask, start, limit)
            if wait:
                self.hit("held-during-remote", s, wait.start(), what + ", sleep")
            if what == "lock":
                work = CPU.search(s.mask, start, limit)
                at = [work.start()] if work else self.reaches(s, start, limit, "db") or [
                    a for a, _, called in self.calls_between(s, start, limit) if s.rel in self.where.get(called, ())]
                if at or end - start > 400:
                    self.hit("held-during-work", s, at[0] if at else head)
                if LOCK.search(s.text, start, end):
                    self.hit("nested-locks", s, head)

    def functions(self, s):
        for name, head, start, end in s.functions:
            text, mask = s.text[start:end], s.mask[start:end]
            if s.function_at(start + 1) and s.function_at(start + 1)[1] != head:
                continue
            remote = self.reaches(s, start, end, "remote")
            lines = {s.line(p) for p in remote}
            if len(lines) > 1:
                self.hit("remote-in-sequence", s, remote[0], f"lines {', '.join(map(str, sorted(lines)[:8]))}")
            db = self.reaches(s, start, end, "db")
            if len(db) > 1 and re.search(r"\bif\b|\bunless\b|\?", mask):
                writes = [a for a, _, b in s.strings if start <= a < end and re.match(r"\s*(?:INSERT|UPDATE|insert|update)\b", b)]
                reads = [a for a, _, b in s.strings if start <= a < end and re.match(r"\s*(?:SELECT|select)\b", b)]
                orm = re.search(r"\.(?:save|create|insert\w*|update\w*|persist|Create|Save)!?\(", mask)
                if (reads and writes and min(reads) < max(writes)) or (orm and re.search(r"\.(?:find\w*|exists\w*|count|first|get)\(", mask[:orm.start()])):
                    self.hit("check-then-write", s, writes[-1] if writes else start + orm.start())
            for m in CPU.finditer(mask):
                self.hit("heavy-cpu", s, start + m.start(), m[0].strip("( "))
                break
            m = BLOCKING.search(mask)
            if m:
                self.hit("blocks-thread", s, start + m.start(), m[0].strip("( "))
            m = re.search(r"\bnew\s+[\w.]*(?:HttpClient|OkHttpClient|RestTemplate|HikariDataSource|HikariConfig|Pool|Redis|PrismaClient|MongoClient|Thread|ThreadPoolExecutor|ForkJoinPool|S3Client|ObjectMapper|Worker|Agent)\s*\(|\bHttpClient\.newBuilder\(|\bRestClient\.(?:create|builder)\(|\bExecutors\.\w+\(|\bcreate_?[eE]ngine\(|\bhttpx\.(?:Async)?Client\(|\brequests\.Session\(|\baiohttp\.ClientSession\(|\bsql\.Open\(|\bcreateClient\(|\bThread\.of\w+\(|&http\.(?:Client|Transport)\{|\bredis\.(?:Redis|from_url|NewClient)\(|\bboto3\.\w+\(", mask)
            if m and name not in ("constructor", "__init__", "main", "init") and name.lower() not in self.owners[s.rel]:
                self.hit("new-client", s, start + m.start(), m[0].strip("( "))
            m = re.search(r"\blog\w*\.(?:debug|trace|fine|Debug|Trace|Debugf|info)\(\s*(?:[\"'`f$][^\n]*[\"'`]\s*\+|[^\n]*(?:JSON\.stringify|writeValueAsString|json\.dumps|to_json|inspect|ToJson|util\.inspect|MarshalIndent))", text)
            if m:
                self.hit("log-text", s, start + m.start())
            m = re.search(r"\b(?:setImmediate|asyncio\.create_task|asyncio\.ensure_future|CompletableFuture\.(?:run|supply)Async|GlobalScope\.launch|Task\.Run|tokio::spawn|Task\.start|\w*[eE]xecutor\w*\.(?:submit|execute)|inMemory\(\)\.submit)\s*\(|\bgo\s+(?:func\b|\w+[.\w]*\()|\bThread\w*\.new\b|\bThread\.of\w+\(\)|\b\w*[qQ]ueue\.(?:push|add|offer|put)\(|new LinkedBlockingQueue<[^>]*>\(\s*\)|\bExecutors\.new(?:Fixed|Cached|Single|Virtual)\w+\(", mask)
            if m:
                self.hit("no-queue-limit", s, start + m.start(), m[0].strip("( "))
            m = re.search(r"\b(?:set|setex|put|SetEx|set_ex)\w*\([^;\n]*(?:\bEX\b|\bPX\b|\bttl\w*|Duration\.of\w+|time\.(?:Second|Minute|Hour)|timeout\s*=|\bex\s*=|expires?\w*|\bTTL\w*)|\bsetex\(|@Cacheable\b", text, re.I)
            if m:
                self.hit("same-expiry", s, start + m.start())
            m = re.search(r"(?:getResultList\(\)|\.findAll\w*\(|\.findBy\w+\([^)]*\)|\.findMany\(|\.all\(\)|\.objects\.\w+\([^)]*\)|\.rows\b)", mask)
            if m and re.search(r"\.reduce\(|\.sum\(|\bsum\(|total\s*(?:\+?=|=\s*total)|\.length\b|\.size\(\)|\.count\(\)|\blen\(|mapTo(?:Int|Long|Double)\(|\+=", mask[m.end():]):
                self.hit("add-in-code", s, start + m.start())
            update = [a for a, _, b in s.strings if start <= a < end and re.match(r"\s*(?:UPDATE|DELETE)\b", b, re.I) and "RETURNING" not in b.upper()]
            if update and not re.search(r"row_?count|affected|RowsAffected|changes\b|==\s*[01]\b|===\s*[01]\b|!=\s*1\b|!==\s*1\b|return\s+ps\.executeUpdate|num_rows", mask, re.I):
                self.hit("maybe-no-row", s, update[0])
        for name, inner in ((m[1], m.end()) for m in re.finditer(r"@(?:Transactional|Async|Cacheable|Retryable|CacheEvict)\b(?:\([^)]*\))?[^;{}()]*?\b(\w+)\s*\(", s.mask)):
            for at, receiver, called in self.calls[s.rel]:
                f = s.function_at(at)
                if called == name and receiver in ("", "this") and at > 0 and f and f[0] != name and f[2] < at:
                    self.hit("self-call", s, at, name)

    def releases(self, s):
        opened = OPEN_FILE.finditer(s.mask) if s.suffix in {".py", ".rb"} else ()
        for m in [*BORROW.finditer(s.mask), *opened]:
            f = s.function_at(m.start())
            before = s.mask[max(0, m.start() - 160):m.start()]
            after = s.mask[m.end():f[3] if f else len(s.mask)]
            line = before.rsplit("\n", 1)[-1]
            safe = re.search(r"\btry\s*\([^{]*$|\bwith\s+[^\n]*$|\busing\b[^\n]*$|\bawait using\b", before) or re.search(r"\.use\s*\{", after[:120])
            if safe or not f or line.lstrip().startswith("return"):
                continue
            tidy = re.search(r"\bfinally\b|\bdefer\b|\bensure\b|\bafter\b", after)
            # Work or a return between the borrow and the guarded block can still leave without giving back.
            gap = after[:after.find("try")] if "try" in after else after
            if not tidy or (re.search(r"\breturn\b|\bthrow\b", gap) and "defer" not in after):
                self.hit("not-released", s, m.start(), m[0].strip("( "))

    def fields(self, s):
        names = [(m[1] or m[2], m.start()) for m in FIELD.finditer(s.mask)]
        if s.suffix == ".go":
            names += [(m[1], m.start()) for m in GO_FIELD.finditer(s.mask)]
        for name, at in names:
            f = s.function_at(at + 1)
            if not name or (f and not re.search(r"(?:this|self)\.|@", s.mask[at:at + 40])) or name in ("return",):
                continue
            n = re.escape(name)
            add = re.search(rf"\b{n}\s*(?:\??\.|->)(?:put\w*|add\w*|append|push|set|computeIfAbsent|GetOrAdd|TryAdd|Add|Enqueue|offer|merge|setdefault|insert|update|extend)\s*\(|\b{n}\[[^\]\n]*\](?:\s*\?\?|\s*\|\|)?\s*=[^=]|\b{n}\s*<<|\b{n}\s*=\s*append\(", s.mask)
            if not add or not s.function_at(add.start()):
                continue
            if re.search(r"static\s*\{", s.mask[max(0, add.start() - 200):add.start()]):
                continue
            drop = re.search(rf"\b{n}\s*(?:\??\.|->)(?:remove\w*|delete|clear|pop\w*|poll\w*|shift|Remove\w*|TryRemove|evict\w*|splice|discard|take|drainTo)\s*\(|\bdelete\s*\(?\s*(?:\w+\.)*{n}\b|\bdel\s+(?:self\.)?{n}\[|removeEldestEntry", s.mask)
            self.hit("local-state" if drop else "only-grows", s, add.start(), name)

    def clients(self, s):
        m = REMOTE_CALL.search(s.mask) or (s.suffix in JS and JS_FETCH.search(s.mask)) or re.search(r"\bRestClient\b.*builder|\bHttpClient\b", s.mask)
        if m and not re.search(r"timeout|deadline|AbortSignal|AbortController|setReadTimeout|WithTimeout|max_time", s.text, re.I):
            self.hit("no-timeout", s, m.start())

    def input_sizes(self, s):
        for name, head, start, end in s.functions:
            sign = s.text[max(0, head - 200):end]
            m = re.search(r"\b(?:limit|size|count|rows|per_?page|pageSize|n|items|workers|kb|quantity|days|months)\b[^\n]{0,60}(?:req\.query|request\.args|Query\(|params\[|\$_GET|FromQuery|query\.)|(?:req\.query|request\.args|query)\W{1,4}(?:\w+\W{1,3})?(?:limit|size|count|per_?page|pageSize|days)\b|@RequestParam[^,)]*?\)?\s+(?:int|long|Integer)\s+(?:limit|size|count|rows|n|items|workers|kb|seconds|lines|pageSize|orders)\b", sign)
            if m and not re.search(r"\bmin\(|\bMin\(|Math\.min|clamp|le=|max_value|@Max|\.max\(|LIMIT\s+\d+|MAX_", sign):
                self.hit("big-answer", s, max(head, max(0, head - 200) + m.start()))

    # ---- SQL and schema ----
    def schema_facts(self):
        text = "\n".join(t for _, t in self.schema)
        text = re.sub(r"--[^\n]*", "", text)
        self.leading, self.tables, self.unique = collections.defaultdict(set), {}, set()
        for m in re.finditer(r"CREATE\s+(?:UNLOGGED\s+|TEMP\w*\s+)?TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\"`\[]?(?:\w+\.)?(\w+)[\"`\]]?\s*\(", text, re.I):
            depth, i = 1, m.end()
            while i < len(text) and depth:
                depth += {"(": 1, ")": -1}.get(text[i], 0)
                i += 1
            body, table = text[m.end():i - 1], m[1].lower()
            self.tables[table] = body + text[i:i + 120].split(";")[0]
            for row in re.split(r",(?![^()]*\))", body):
                row = row.strip()
                head = re.match(r"[\"`]?(\w+)", row)
                key = re.search(r"(?:PRIMARY\s+KEY|UNIQUE)(?:\s+KEY)?\s*\w*\s*\(\s*[\"`]?(\w+)|^(?:KEY|INDEX)\s+\S+\s*\(\s*[\"`]?(\w+)", row, re.I)
                if key:
                    self.leading[table].add((key[1] or key[2]).lower())
                    if key[1] and re.search(r"\(\s*[\"`]?\w+[\"`]?\s*\)", key[0] + row[key.end():]):
                        self.unique.add((table, key[1].lower()))
                elif head and re.search(r"PRIMARY\s+KEY|\bUNIQUE\b", row, re.I):
                    self.leading[table].add(head[1].lower())
                    self.unique.add((table, head[1].lower()))
        for m in re.finditer(r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+(?:CONCURRENTLY\s+)?(?:IF\s+NOT\s+EXISTS\s+)?[\"`]?\w*[\"`]?\s*ON\s+(?:ONLY\s+)?[\"`]?(?:\w+\.)?(\w+)[\"`]?\s*(?:USING\s+\w+\s*)?\(\s*(?:lower\()?[\"`]?(\w+)", text, re.I):
            self.leading[m[1].lower()].add(m[2].lower())
        for m in re.finditer(r"ALTER\s+TABLE\s+(?:ONLY\s+)?(?:\w+\.)?(\w+)[^;]*?(?:PRIMARY\s+KEY|UNIQUE)\s*\(\s*(\w+)", text, re.I):
            self.leading[m[1].lower()].add(m[2].lower())
        for m in re.finditer(r"add_index\s+[:\"'](\w+)[\"']?,\s*\[?\s*[:\"'](\w+)", text):
            self.leading[m[1].lower()].add(m[2].lower())
        for rel, body in self.schema:
            for m in re.finditer(r"autovacuum_enabled\s*=\s*(?:false|off)", body, re.I):
                self.hits[("cleanup-off", rel, str(m.start()), 0)] = (body.count("\n", 0, m.start()) + 1, "(schema)", "")

    def sql_rules(self):
        self.schema_facts()
        gone = " ".join(b for _, _, b in self.sql) + " " + " ".join(t for _, t in self.schema)
        for s, at, body in self.sql:
            flat = re.sub(r"\s+", " ", body)
            low = flat.lower()
            names = {}
            for m in re.finditer(r"\b(?:from|join|update|into)\s+[\"`]?(?:\w+\.)?(\w+)[\"`]?(?:\s+(?:as\s+)?(?!on\b|where\b|join\b|left\b|inner\b|set\b|order\b|group\b|values\b|limit\b|right\b|cross\b|using\b|for\b)(\w+))?", low):
                names[m[1]] = m[1]
                if m[2]:
                    names[m[2]] = m[1]
            real = {t for t in names.values() if t in self.tables}
            grouped = re.search(r"\b(?:sum|count|avg|min|max)\s*\(", low)
            select = low.lstrip().startswith(("select", "with", "from"))
            where = low.split(" where ", 1)[1] if " where " in low else ""
            where = re.split(r"\b(?:group by|order by|limit|returning|for update)\b", where)[0]
            by_key = " or " not in where and any(
                m[2] in ("id", "uuid") and not m[1] or (names.get(m[1], next(iter(real), "")) , m[2]) in self.unique or (m[2] == "id" and len(names) == 1)
                for m in re.finditer(r"(?:(\w+)\.)?\b(\w+)\s*=\s*(?:lower\()?(?:\?|\$|:|%s|@)", where))
            if select and grouped and not by_key and (" group by " in low or not where or "between" in where or where):
                self.hit("full-scan", s, at)
            if select and not re.search(r"\blimit\b|\bfetch first\b|\btop\s*\(?\d|\brownum\b", low) and not grouped and not by_key and not re.search(r"\bexists\s*\(", low[:20]):
                f = s.function_at(at)
                if not (f and re.search(r"\.(?:setMaxResults|limit|Limit)\(", s.mask[f[2]:f[3]])):
                    self.hit("no-limit", s, at)
            if re.search(r"\boffset\b", low):
                self.hit("offset-paging", s, at)
            if re.match(r"\s*update\b", low) and re.search(r"set [^;]*?\b(\w+)\s*=\s*(?:\w+\.)?\1\s*[+-]", low):
                self.hit("hot-row", s, at)
            columns = set()
            for m in re.finditer(r"(?:(\w+)\.)?\b([a-z_]\w*)\s*(?:=|<>|>=|<=|>|<|\bin\b|\blike\b|\bilike\b|\bbetween\b|\bis\b)", where):
                table = names.get(m[1]) if m[1] else (next(iter(real)) if len(real) == 1 else None)
                if table in self.tables and re.search(rf"\b{re.escape(m[2])}\b", self.tables[table].lower()):
                    columns.add((table, m[2]))
            if columns and self.tables:
                for table in {t for t, _ in columns}:
                    mine = {c for t, c in columns if t == table}
                    if not mine & self.leading[table]:
                        self.hit("no-index", s, at, f"{table}: {', '.join(sorted(mine))}")
            order = re.search(r"\border by (?:\w+\.)?(\w+)", low)
            if select and order and "limit" in low and columns and order[1] not in {c for _, c in columns}:
                self.hit("rare-value", s, at, f"sorts on {order[1]}")
        for rel, body in self.schema:
            for m in re.finditer(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[\"`]?(?:\w+\.)?(\w+)", body, re.I):
                if re.search(r"job|event|log|outbox|queue|message|token|session|view|visit|audit|history|notif|attempt|webhook|cache|idempot|track", m[1], re.I) and not re.search(
                        rf"(?:DELETE\s+FROM|TRUNCATE(?:\s+TABLE)?|PARTITION\s+OF)\s+[\"`]?(?:\w+\.)?{m[1]}\b", gone, re.I):
                    self.hits[("never-deleted", rel, m[1], 0)] = (body.count("\n", 0, m.start()) + 1, "(schema)", m[1])
        for s in self.sources:
            for m in re.finditer(r"\.findAll\(\s*\)|\.find\(\s*(?:\{\s*\})?\s*\)|\.objects\.all\(\)|\.findMany\(\s*(?:\{(?![^;]*\btake\b)|\))|\bKEYS\b|\.keys\(\s*[\"'`]|\.toArray\(\)|\.ToListAsync\(\)|\b[A-Z]\w+\.all\b(?!\()|\bRepo\.all\(|getResultList\(\)", s.text):
                f = s.function_at(m.start())
                if f and not re.search(r"setMaxResults|\.limit\(|\.Take\(|\btake:|\[:\w+\]|\blimit:", s.text[f[2]:f[3]]):
                    self.hit("no-limit", s, m.start())
            for m in re.finditer(r"\.(?:skip|Skip|offset|Offset)\(\s*[\w(]", s.mask):
                self.hit("offset-paging", s, m.start())

    def run(self):
        for s in self.sources:
            for rule in (self.loops, self.held, self.functions, self.releases, self.fields, self.clients, self.input_sizes):
                rule(s)
        self.sql_rules()
        rows = [(rule, rel, line, name, extra) for (rule, rel, _, _), (line, name, extra) in self.hits.items()]
        order = list(RULES)
        return sorted(set(rows), key=lambda r: (r[1], r[2], order.index(r[0])))


def main():
    if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    scan = Scan(sys.argv[1])
    rows = scan.run()
    for rule, rel, line, name, extra in rows:
        print(f"{rule}\t{rel}:{line}\t{name}\t{RULES[rule]}{f' [{extra}]' if extra else ''}")
    skipped = f" Skipped {scan.skipped} very large files." if scan.skipped else ""
    schema = "" if scan.tables else " No CREATE TABLE statements were found, so indexes were not checked."
    print(f"{len(rows)} places to check in {len(scan.sources)} files.{skipped}{schema} These are questions, not findings.", file=sys.stderr)


if __name__ == "__main__":
    main()
