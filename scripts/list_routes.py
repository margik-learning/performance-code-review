#!/usr/bin/env python3
"""List likely HTTP routes in a source folder. Text search only: a starting list, not proof.

Usage: python3 -I list_routes.py <source folder>

Prints one line per route:  VERB <tab> path <tab> file:line
A GROUP line is a prefix that applies to routes near it. It is not counted as a route.

Knows the common forms of:
  Java, Kotlin   Spring, JAX-RS, Ktor, Javalin        C#      ASP.NET controllers, minimal APIs
  JS, TS         Express, Fastify, Hono, NestJS       PHP     Laravel, Symfony, Slim
                 and folder routes: Next.js, SvelteKit, Nuxt
  Python         FastAPI, Flask, Django, DRF          Ruby    Rails, Sinatra
  Go             net/http, gin, chi, echo, fiber      Rust    axum, actix-web, Rocket
  Scala          Play routes files, http4s, Akka/Pekko   Elixir  Phoenix, Plug
  Swift          Vapor        C++   Drogon, Crow      Dart    shelf_router, dart_frog
  Clojure        Compojure, Reitit                    Perl    Mojolicious, Dancer
Reads files and prints. It never runs or changes the reviewed code.
"""
import os
import pathlib
import re
import sys

SKIP = {"node_modules", "target", "build", "_build", "deps", "dist", "vendor", ".git", "venv", ".venv", "bin", "obj",
        "test", "tests", "t", "spec", "__tests__", "__pycache__", ".next", "migrations"}
TEST_FILE = re.compile(r"(_test\.(go|exs?|dart|rb|py)|\.(test|spec)\.[cm]?[jt]sx?|_spec\.rb|\.g\.dart|\.d\.ts|Tests?\.(java|kt|cs|php|swift|scala))$")
VERB = "get|post|put|patch|delete|head|options"
STR = r"""(?:[rRbuf]?["'`]([^"'`\n]*)["'`])"""
REST = [("GET", ""), ("GET", "/new"), ("POST", ""), ("GET", "/:id"), ("GET", "/:id/edit"), ("PUT/PATCH", "/:id"), ("DELETE", "/:id")]
ACTIONS = ["index", "new", "create", "show", "edit", "update", "destroy"]


def blank(match):
    return re.sub(r"[^\n]", " ", match[0])


def without_comments(text, suffix):
    """Replace comments with spaces, so that line numbers stay right."""
    if suffix in {".py", ".rb", ".ex", ".exs", ".pl", ".pm", ".php"} or suffix == "routes":
        text = re.sub(r"^[ \t]*#(?!\[).*$", blank, text, flags=re.M)
    if suffix in {".pl", ".pm"}:
        text = re.sub(r"^=\w+.*?(?:^=cut.*?$|\Z)", blank, text, flags=re.M | re.S)
        text = re.sub(r"^__(?:DATA|END)__.*", blank, text, flags=re.M | re.S)
    if suffix in {".ex", ".exs", ".py"}:
        text = re.sub(r'"""(?:.*?)"""', blank, text, flags=re.S)
    if suffix == ".clj":
        text = re.sub(r"^[ \t]*;.*$", blank, text, flags=re.M)
    if suffix in {".java", ".kt", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".cs", ".php", ".rs", ".scala", ".swift", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".dart"}:
        text = re.sub(r"(?:(?<=\s)|^)/\*.*?\*/", blank, text, flags=re.S | re.M)
        text = re.sub(r"^[ \t]*//.*$", blank, text, flags=re.M)
    return text


def closing(text, start):
    """Position just after the bracket that closes the one opened before start."""
    depth, at = 1, start
    while at < len(text) and depth:
        depth += {"(": 1, ")": -1}.get(text[at], 0)
        at += 1
    return at


def find(pattern, verb=1, path=2, flags=re.I | re.M, fixed=None):
    rx = re.compile(pattern, flags)

    def run(text):
        for m in rx.finditer(text):
            yield m.start(), (fixed or m[verb] or "ANY").upper(), (m[path] or "") if path else ""
    return run


# ---- Java and Kotlin ----
def spring(text):
    level, marks = set(), []
    head = r'(?=(?:\s*@\w+(?:\([^)]*\))?)*\s*(?:(?:public|final|abstract|open|internal|data)\s+)*(?:class|interface)\b)'
    for m in re.finditer(r'@RequestMapping\(\s*(?:(?:value|path)\s*=\s*)?[\[{]?\s*"([^"]*)"[^)]*\)' + head, text):
        level.add(m.end())
        marks.append((m.end(), m[1]))
    classes = [m.start() for m in re.finditer(r"^(?:(?:public|final|abstract|open|internal)\s+)*(?:class|interface)\s+\w+", text, re.M)]
    for m in re.finditer(r"@(Get|Post|Put|Patch|Delete|Request)Mapping\b(\([^)]*\))?", text):
        if m.end() in level:
            continue
        start = max([c for c in classes if c < m.start()], default=0)
        prev = max([c for c in classes if c < start], default=0)
        base = next((b for e, b in marks if prev <= e <= start), "")
        args = m[2] or ""
        named = re.search(r"(?:value|path)\s*=\s*([\[{][^}\]]*[}\]]|\"[^\"]*\")", args)
        lead = re.match(r'\(\s*(?:[\[{][^\]}]*[}\]]|"[^"]*"(?:\s*,\s*"[^"]*")*)', args)
        paths = re.findall(r'"([^"]*)"', named[1] if named else lead[0] if lead else "") or [""]
        verb = m[1].upper()
        if verb == "REQUEST":
            verb = "/".join(re.findall(r"RequestMethod\.(\w+)", args)) or "ANY"
        for p in paths:
            yield m.start(), verb, base + ("/" if p and base and not p.startswith("/") else "") + p


def jaxrs(text):
    if not re.search(r"\b(?:jakarta|javax)\.ws\.rs\b", text):
        return
    top = re.search(r'@Path\("([^"]*)"\)(?=(?:\s*@\w+(?:\([^)]*\))?)*\s*(?:(?:public|final|abstract|open)\s+)*(?:class|interface)\b)', text)
    base = "/" + top[1].strip("/") if top else ""
    for m in re.finditer(r"@(GET|POST|PUT|PATCH|DELETE)\b((?:\s*@\w+(?:\([^)]*\))?)*)", text):
        before = re.search(r'@Path\("([^"]*)"\)(?:\s*@\w+(?:\([^)]*\))?)*\s*$', text[max(0, m.start() - 300):m.start()])
        own = re.search(r'@Path\("([^"]*)"\)', m[2]) or (before if before and (not top or before[1] != top[1]) else None)
        yield m.start(), m[1], base + ("/" + own[1].strip("/") if own else "")


def ktor(text):
    if not re.search(r"\bio\.ktor\.(?:server|routing|application|auth|locations|websocket)\b", text):
        return
    for m in re.finditer(rf'(?<![\w.])(route|{VERB}|webSocket|sse)\s*(?:\(\s*(?:path\s*=\s*)?("[^"\n]*"|\w+)[^{{}}\n]*\)|<\s*([\w.]+)\s*>)?\s*\{{', text):
        verb = m[1].upper()
        if m[2] and m[2][0] != '"' and verb not in ("ROUTE", "WEBSOCKET", "SSE"):
            continue  # client.post(url) { ... } inside a with block, or a helper
        if verb not in ("ROUTE", "WEBSOCKET") and m[2] is None and not m[3] and "routing" not in text and "Route" not in text:
            continue
        yield m.start(), "GROUP" if verb == "ROUTE" else verb, (m[2].strip('"') if m[2][0] == '"' else f"{m[2]} (a variable)") if m[2] else f"<{m[3]}>" if m[3] else ""


# ---- JavaScript and TypeScript ----
def chained(text):
    """router.route('/x').get(a).post(b), often with one verb per line."""
    for m in re.finditer(rf"\.route\(\s*{STR}\s*\)", text):
        at = m.end()
        while True:
            verb = re.match(rf"\s*\.({VERB}|all)\(", text[at:])
            if not verb:
                break
            yield m.start(), verb[1].upper(), m[1]
            at = closing(text, at + verb.end())


def nest(text):
    if "@nestjs/common" not in text:
        return
    base = ""
    for m in re.finditer(rf"@(Controller|Get|Post|Put|Patch|Delete|All|Sse)\(\s*(?:{STR}|\{{[^}}]*path:\s*{STR}[^}}]*\}})?", text):
        p = (m[2] or m[3] or "").strip("/")
        if m[1] == "Controller":
            base = "/" + p if p else ""
        else:
            yield m.start(), m[1].upper(), base + ("/" + p if p else "") or "/"


# ---- Python ----
def python(text):
    for m in re.finditer(rf"^[ \t]*@([\w.]+)\.({VERB}|route|websocket|api_route)\(\s*(?:path\s*=\s*)?{STR}([^\n]*)", text, re.M | re.I):
        verb = m[2].upper()
        if verb in ("ROUTE", "API_ROUTE"):
            tail = text[m.end(3):text.find("def ", m.end(3)) + 1 or None]
            methods = re.search(r"methods\s*=\s*[\[({]([^\])}]*)", tail)
            verb = "/".join(re.findall(r"\w+", methods[1])).upper() if methods else "GET"
        yield m.start(), verb, m[3]
    yield from find(rf"\b(?:APIRouter|Blueprint)\([^)]*?(?:prefix|url_prefix)\s*=\s*{STR}", path=1, fixed="GROUP")(text)
    yield from find(rf"\b(?:include_router|register_blueprint)\([^)]*?prefix\s*=\s*([^,)\n]+)", path=1, fixed="GROUP")(text)
    if re.search(r"urlpatterns|\brouter\.register\(", text):
        for m in re.finditer(rf"(?<![\w.])(?:url|path|re_path)\(\s*(?:{STR}|(\w+))\s*,\s*(include\()?", text):
            yield m.start(), "GROUP" if m[3] else "ANY", m[1] if m[1] is not None else f"{m[2]} (a variable)"
        for m in re.finditer(rf"\brouter\.register\(\s*{STR}\s*,\s*([\w.]+)", text):
            yield m.start(), "VIEWSET", f"{m[1]}  (see {m[2]} for its actions)"


# ---- Go ----
def go(text):
    for m in re.finditer(rf"\.({VERB}|any|HandleFunc|Handle|Group|Route|PathPrefix)\(\s*{STR}\s*(,|\))", text, re.I):
        verb, p = m[1].upper(), m[2]
        if p and not p.startswith(("/", "GET ", "POST ", "PUT ", "PATCH ", "DELETE ")):
            continue  # header.Get("X"), form.Get("name")
        if m[3] == ")" and verb not in ("GROUP", "PATHPREFIX"):
            continue
        if verb in ("GROUP", "ROUTE", "PATHPREFIX"):
            verb = "GROUP"
        elif verb.startswith("HANDLE"):
            after = re.match(r'[^\n]*?\.Methods\(([^)]*)\)', text[m.end():])
            verb = "/".join(re.findall(r"\w+", after[1])).upper().replace("HTTP/METHOD", "") if after else "ANY"
            if " " in p:
                verb, p = p.split(" ", 1)
        yield m.start(), verb, p


# ---- C# ----
def aspnet(text):
    yield from find(rf"\.Map({VERB})\(\s*{STR}")(text)
    yield from find(rf"\.MapGroup\(\s*{STR}", path=1, fixed="GROUP")(text)
    yield from find(rf"\.Map(Hub)<[^>]*>\(\s*{STR}")(text)
    yield from find(r"\.Map(Grpc)Service<([^>]*)>")(text)
    yield from find(rf"\.Map(Methods)\(\s*{STR}")(text)
    marks = [(m.start(), m[1]) for m in re.finditer(r'\[Route\(\s*"([^"]*)"[^\]]*\](?=(?:\s*\[[^\]]*\])*\s*(?:(?:public|internal|sealed|abstract|partial)\s+)*class\b)', text)]
    classes = [(m.start(), m[1]) for m in re.finditer(r"\bclass\s+(\w+)", text)]
    for m in re.finditer(r'\[Http(Get|Post|Put|Patch|Delete)(?:\(\s*(?:"([^"]*)")?[^\]]*?\))?[\],]', text):
        name = next((n for s, n in reversed(classes) if s < m.start()), "")
        base = next((b for s, b in reversed(marks) if s < m.start()), "").replace("[controller]", re.sub(r"Controller$", "", name))
        own = m[2] or ""
        yield m.start(), m[1].upper(), "/" + (own.lstrip("~/") if own.startswith(("/", "~/")) else "/".join(x for x in (base.strip("/"), own.strip("/")) if x))


# ---- PHP ----
def only_except(names, tail, words=ACTIONS):
    keep = re.search(r"only\b['\"]?\s*(?:=>|:|\()\s*(\[[^\]]*\]|%i\[[^\]]*\]|:\w+|['\"]\w+['\"])", tail)
    drop = re.search(r"except\b['\"]?\s*(?:=>|:|\()\s*(\[[^\]]*\]|%i\[[^\]]*\]|:\w+|['\"]\w+['\"])", tail)
    chosen = [w for w in words if not keep or re.search(rf"\b{w}\b", keep[1])]
    return [w for w in chosen if not drop or not re.search(rf"\b{w}\b", drop[1])]


def php(text):
    if re.search(r"\bRoute::", text):
        for m in re.finditer(rf"(?:Route::|->)({VERB}|any|view|redirect)\(\s*{STR}\s*,", text, re.I):
            if text[m.start():m.start() + 2] == "->" and "Route::" not in text[text.rfind(";", 0, m.start()) + 1:m.start()]:
                continue
            yield m.start(), {"VIEW": "GET", "REDIRECT": "ANY"}.get(m[1].upper(), m[1].upper()), m[2]
        for m in re.finditer(rf"Route::match\(\s*\[([^\]]*)\]\s*,\s*{STR}", text):
            yield m.start(), "/".join(re.findall(r"\w+", m[1])).upper(), m[2]
        for m in re.finditer(rf"(?:Route::|->)(apiResource|resource|singleton)\(\s*{STR}([^;]*);", text):
            # Laravel calls the actions create/store where Rails says new/create
            words = [("index", "GET", ""), ("create", "GET", "/create"), ("store", "POST", ""), ("show", "GET", "/{id}"),
                     ("edit", "GET", "/{id}/edit"), ("update", "PUT/PATCH", "/{id}"), ("destroy", "DELETE", "/{id}")]
            if m[1] == "apiResource":
                words = [w for w in words if w[0] not in ("create", "edit")]
            left = only_except(None, m[3], [w[0] for w in words])
            for name, verb, tail in words:
                if name in left:
                    yield m.start(), verb, m[2] + tail
        yield from find(rf"(?:Route::|->)prefix\(\s*{STR}", path=1, fixed="GROUP")(text)
        yield from find(rf"['\"]prefix['\"]\s*=>\s*{STR}", path=1, fixed="GROUP")(text)
    elif re.search(r"Slim\\|FastRoute|RouteCollectorProxy", text):
        yield from find(rf"\$\w+->({VERB}|any|group)\(\s*{STR}\s*,")(text)
    # Symfony attributes and annotations
    for m in re.finditer(r"(?:#\[|@)Route\((?:[^()]|\([^()]*\))*\)\]?", text):
        own = re.search(r"(?:\(\s*|path:\s*|path\s*=\s*)" + STR, m[0])
        methods = re.search(r"methods\s*[:=]\s*[\[{]?([^\]})]*)", m[0])
        on_class = re.match(r"(?:\s*,[^\n]*\])?(?:\s*\*/)?(?:\s*#\[(?:[^\[\]]|\[[^\]]*\])*\])*\s*(?:(?:final|abstract|readonly)\s+)*class\b", text[m.end():])
        verb = "GROUP" if on_class else "/".join(re.findall(r"[A-Z]{3,}", methods[1])) if methods else "ANY"
        yield m.start(), verb or "ANY", own[1] if own else ""


# ---- Ruby ----
def ruby(text):
    if re.search(r"routes\.draw", text):
        for m in re.finditer(r"^[ \t]*(resources|resource)\s+((?::\w+\s*,?\s*)+)([^\n]*(?:,\s*\n[^\n]*)*)", text, re.M):
            for name in re.findall(r":(\w+)(?!\w*:)", m[2]):
                left = only_except(None, m[3])
                for action, (verb, tail) in zip(ACTIONS, REST):
                    if action in left and not (m[1] == "resource" and action == "index"):
                        yield m.start(), verb, name + (tail if m[1] == "resources" else tail.replace("/:id", ""))
        for m in re.finditer(rf"^[ \t]*({VERB}|match)\s*\(?\s*(?:{STR}|:(\w+))", text, re.M):
            yield m.start(), "ANY" if m[1] == "match" else m[1].upper(), m[2] or m[3]
        yield from find(r"^[ \t]*(root)\b[ \t]+(.*)$")(text)
        yield from find(r"^[ \t]*devise_for\s+(.*)$", path=1, fixed="DEVISE")(text)
        yield from find(rf"^[ \t]*mount\b[^\n]*(?:=>|at:)\s*{STR}", path=1, fixed="MOUNT")(text)
        yield from find(r"^[ \t]*(?:namespace|scope)\s*\(?\s*([^\n]*?)\s*do\b", path=1, fixed="GROUP")(text)
    elif re.search(r"sinatra|Grape::API|Roda", text, re.I):
        yield from find(rf"^[ \t]*({VERB})\s*\(?\s*{STR}")(text)


# ---- Rust ----
def rust(text):
    for m in re.finditer(rf"\.route\(\s*{STR}\s*,", text):
        body = text[m.end():closing(text, m.end())]
        verbs = re.findall(rf"(?<!\w)({VERB}|any|method_routing::\w+)(?:_service)?\(", body)
        for verb in verbs or ["ANY"]:
            yield m.start(), verb.split("::")[-1].upper(), m[1]
    yield from find(rf"#\[({VERB})\(\s*{STR}")(text)
    for m in re.finditer(rf"\bresource\(\s*{STR}\s*\)", text):
        stop = re.search(r"\b(?:resource|scope)\(|\.route\(\s*\"", text[m.end():])
        body = text[m.end():m.end() + stop.start() if stop else len(text)]
        for r in re.finditer(rf"(?<!\w)({VERB})\(\)|\.to(?:_async)?\(", body):
            if r[1]:
                yield m.start(), r[1].upper(), m[1]
        if not re.search(rf"(?<!\w)(?:{VERB})\(\)", body):
            yield m.start(), "ANY", m[1]
    yield from find(rf"(?:\bscope|\.nest)\(\s*{STR}", path=1, fixed="GROUP")(text)


# ---- Scala ----
def play(text):
    for m in re.finditer(r"^(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[ \t]+(\S+)[ \t]+\S", text, re.M):
        yield m.start(), m[1], m[2]
    yield from find(r"^->[ \t]+(\S+)", path=1, fixed="GROUP")(text)


def scala(text):
    yield from find(r"\bcase\s+(GET|POST|PUT|PATCH|DELETE)\s*\(\s*p\"([^\"]*)\"")(text)
    for m in re.finditer(r"\bcase\s+(?:\w+\s*@\s*)?\(?(GET|POST|PUT|PATCH|DELETE)\)?\s*->\s*Root\b([^\n]*?)(?=\s+as\s|\s*:\?|\s*=>|$)", text, re.M):
        yield m.start(), m[1], re.sub(r"\s*/\s*\"?([^\"/]+)\"?", r"/\1", m[2]).strip() or "/"
    if re.search(r"(?:akka|pekko)\.http\.scaladsl\.server|sttp\.tapir", text):
        yield from find(rf"\b(?:path|pathPrefix)\(\s*([^)\n{{]+)", path=1, fixed="GROUP")(text)
        yield from find(rf"(?<![\w.])({VERB})\s*\{{", path=None)(text)


# ---- Elixir ----
def elixir(text):
    if not re.search(r"^\s*scope\b|Plug\.Router|:router\b", text, re.M):
        return
    yield from find(rf"^[ \t]*({VERB}|match|live|forward)[ (]\s*\"([^\"]*)\"")(text)
    for m in re.finditer(r"^[ \t]*resources?[ (]\s*\"([^\"]*)\"([^\n]*(?:,\s*\n[^\n]*)*)", text, re.M):
        left = only_except(None, m[2], ["index", "new", "create", "show", "edit", "update", "delete"])
        single = "singleton: true" in m[2]
        for action, (verb, tail) in zip(["index", "new", "create", "show", "edit", "update", "delete"], REST):
            if action in left and not (single and action == "index"):
                yield m.start(), verb, m[1] + (tail.replace("/:id", "") if single else tail)
    yield from find(r"^[ \t]*scope[ (]\s*(?:path:\s*)?\"([^\"]*)\"", path=1, fixed="GROUP")(text)


# ---- Swift ----
def swift(text):
    if not re.search(r"import Vapor|RoutesBuilder|import Hummingbird", text):
        return
    for m in re.finditer(rf"(?<![\w.])(\$?\w+)\.(?:({VERB})|(on)|(webSocket))\s*(\(|\{{)", text):
        if m[1] in ("Environment", "parameters", "query", "content", "headers", "client", "cookies", "session", "data", "cache"):
            continue
        end = closing(text, m.end()) if m[5] == "(" else m.end()
        args = text[m.end():end - 1] if m[5] == "(" else ""
        if m[5] == "(" and not re.search(r"\buse:", args) and not re.match(r"\s*\{", text[end:]):
            continue
        method = re.match(r"\s*\.(\w+)", args) if m[3] else None
        path = "/".join(re.findall(r'"([^"]*)"', args)) or re.split(r",\s*use:", args)[0].strip()
        yield m.start(), (m[2] or (method[1] if method else "") or "ws").upper(), "" if path.startswith("use:") else re.sub(r"\s+", " ", path)
    for m in re.finditer(r"\.(?:grouped|group)\(([^)\n]*)\)", text):
        parts = re.findall(r'"([^"]*)"', m[1])
        if parts and not any(" " in x for x in parts):
            yield m.start(), "GROUP", "/".join(parts)


# ---- C++ ----
def cpp(text):
    if re.search(r"drogon", text, re.I):
        for m in re.finditer(r"\b(ADD_METHOD_TO|METHOD_ADD|PATH_ADD|WS_PATH_ADD|WS_ADD_PATH_VIA_REGEX|ADD_METHOD_VIA_REGEX)\(\s*([^;]*?)\)\s*;", text, re.S):
            p = re.search(r'"([^"]*)"', m[2])
            verbs = "/".join(re.findall(r"\b(Get|Post|Put|Patch|Delete|Head|Options)\b", re.sub(r'"[^"]*"|\w+::\w+(?=\s*,\s*")', "", m[2]))).upper()
            if p:
                yield m.start(), "WS" if m[1].startswith("WS") else verbs or "ANY", p[1]
        for m in re.finditer(r'\bregisterHandler(ViaRegex)?\(\s*"([^"]*)"', text):
            body = text[m.end():m.end() + 4000].split("registerHandler")[0]
            verbs = re.search(r"\{\s*((?:(?:drogon::)?(?:Get|Post|Put|Patch|Delete)\s*,?\s*)+)", body)
            yield m.start(), "/".join(re.findall(r"Get|Post|Put|Patch|Delete", verbs[1])).upper() if verbs else "ANY", m[2]
    for m in re.finditer(r'\bCROW_(?:BP_)?ROUTE\(\s*\w+\s*,\s*"([^"]*)"\s*\)([^{;]*)', text):
        yield m.start(), "/".join(re.findall(r'"(\w+)"_method|HTTPMethod::(\w+)', m[2]) and [a or b for a, b in re.findall(r'"(\w+)"_method|HTTPMethod::(\w+)', m[2])]).upper() or "GET", m[1]
    yield from find(r'\bCROW_(WEBSOCKET)_ROUTE\(\s*\w+\s*,\s*"([^"]*)"')(text)
    yield from find(rf'\b(?:svr|server|srv)\.({VERB})\(\s*R?"(?:\()?([^"]*)"')(text)


# ---- Dart ----
def dart(text):
    yield from find(rf"@Route\.({VERB}|all|mount)\(\s*{STR}")(text)
    yield from find(rf"@Route\(\s*'(\w+)'\s*,\s*{STR}")(text)
    if re.search(r"shelf_router|\bRouter\(\)|dart_frog", text):
        for m in re.finditer(rf"\.\.?({VERB}|all|mount)\(\s*{STR}\s*,", text):
            yield m.start(), "GROUP" if m[1] == "mount" else m[1].upper(), m[2]
        yield from find(rf"\.\.?add\(\s*'(\w+)'\s*,\s*{STR}")(text)


# ---- Clojure ----
def clojure(text):
    yield from find(r"\((GET|POST|PUT|PATCH|DELETE|ANY)\s+\"([^\"]*)\"", flags=re.M)(text)
    yield from find(r"\((?:context|route/context)\s+\"([^\"]*)\"", path=1, fixed="GROUP")(text)
    if re.search(r"reitit|pedestal", text):
        for m in re.finditer(r"\[\s*\"(/[^\"]*)\"", text):
            stop = re.search(r"\[\s*\"/", text[m.end():])
            body = text[m.end():m.end() + (stop.start() if stop else 1500)]
            verbs = re.findall(r"(?<![\w-]):(get|post|put|patch|delete)\b", body)
            for verb in verbs or ["GROUP"]:
                yield m.start(), verb.upper(), m[1]


# ---- Perl ----
def perl(text):
    if not re.search(r"Mojolicious|Dancer", text):
        return
    yield from find(rf"^[ \t]*({VERB}|any|websocket)\s*\(?\s*(?:\[[^\]]*\]\s*=>\s*)?{STR}\s*(?:=>|;)")(text)
    yield from find(rf"->({VERB}|any|websocket)\(\s*(?:\[[^\]]*\]\s*=>\s*)?'(/[^'\n]*)'\s*\)\s*->\s*to\b")(text)
    yield from find(rf"(?<!ua)->({VERB}|any|websocket)\(\s*'(/[^'\n]*)'\s*=>")(text)
    yield from find(rf"\$r(?:outes)?->under\(\s*{STR}", path=1, fixed="GROUP")(text)


JS = [find(rf"\b(?:app|router|server|fastify|api|route|routes|\w*Router)\.({VERB}|all)\(\s*{STR}\s*,"), chained, nest,
      find(rf"\b(?:app|router|\w*Router)\.use\(\s*{STR}\s*,", path=1, fixed="GROUP")]
RULES = {
    (".java",): [spring, jaxrs, find(rf"\b(?:app|router)\.({VERB})\(\s*{STR}\s*,")],
    (".kt",): [spring, jaxrs, ktor],
    (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"): JS,
    (".py",): [python],
    (".go",): [go],
    (".cs",): [aspnet],
    (".php",): [php],
    (".rb", ".ru"): [ruby],
    (".rs",): [rust],
    (".scala",): [scala],
    ("routes",): [play],
    (".ex", ".exs"): [elixir],
    (".swift",): [swift],
    (".cc", ".cpp", ".cxx", ".h", ".hpp"): [cpp],
    (".dart",): [dart],
    (".clj",): [clojure],
    (".pl", ".pm"): [perl],
}
def from_file_name(path, text):
    """Frameworks where the folder is the route: dart_frog, Next.js, SvelteKit, Nuxt/Nitro."""
    parts, name = list(path.parts), path.name
    if path.suffix == ".dart" and "routes" in parts and re.search(r"\bonRequest\(", text):
        inside = parts[parts.index("routes") + 1:]
        return [("ANY", "/" + "/".join(inside)[:-5].removesuffix("index").rstrip("/"))]
    if path.suffix in {".ts", ".js", ".tsx", ".jsx"}:
        verbs = re.findall(r"export\s+(?:async\s+function|function|const)\s+(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\b", text)
        if verbs and "app" in parts and path.stem == "route":
            inside = parts[parts.index("app") + 1:-1]
        elif verbs and "routes" in parts and path.stem == "+server":
            inside = parts[parts.index("routes") + 1:-1]
        elif "pages" in parts and "api" in parts and "export default" in text:
            inside, verbs = parts[parts.index("pages") + 1:-1] + [path.stem], ["ANY"]
        elif "server" in parts and re.search(r"defineEventHandler|eventHandler\(", text) and {"api", "routes"} & set(parts):
            inside, verbs = parts[parts.index("server") + 1:-1] + [path.stem], ["ANY"]
        else:
            return []
        return [(v, "/" + "/".join(p for p in inside if not p.startswith("(") and p != "index")) for v in verbs]
    return []


BY_SUFFIX = {s: rules for suffixes, rules in RULES.items() for s in suffixes}


def kind(path):
    """The language key of a file. Play keeps its routes in conf/routes or *.routes."""
    if path.name == "routes" or path.suffix == ".routes":
        return "routes"
    return path.suffix


def main():
    if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    root, total, skipped = pathlib.Path(sys.argv[1]), 0, 0
    for folder, names, files in os.walk(root):
        names[:] = sorted(n for n in names if n not in SKIP)
        for name in sorted(files):
            path = pathlib.Path(folder, name)
            rules = BY_SUFFIX.get(kind(path))
            if not rules or path.is_symlink() or TEST_FILE.search(name):
                continue
            if path.stat().st_size > 2_000_000:
                skipped += 1
                continue
            text = without_comments(path.read_text(encoding="utf-8", errors="replace"), kind(path))
            seen = {hit for rule in rules for hit in rule(text)}
            seen |= {(0, verb, route) for verb, route in from_file_name(path.relative_to(root), text)}
            for start, verb, route in sorted(seen):
                number = text.count("\n", 0, start) + 1
                print(f"{verb}\t{route or '(no path here: see the class or group)'}\t{path.relative_to(root)}:{number}")
                total += verb != "GROUP"
    note = f" Skipped {skipped} very large files." if skipped else ""
    print(f"{total} likely routes.{note} Check for dynamic routes, prefixes set elsewhere, jobs and consumers.", file=sys.stderr)


if __name__ == "__main__":
    main()
