#!/usr/bin/env python3
"""Keep a list of everything a review must look at, and fail if anything has no verdict.

  python3 -I ledger.py new   <source folder> <ledger file> [--changed <git commit>]
  python3 -I ledger.py check <source folder> <ledger file> [--changed <git commit>] [--report <report file>]
  python3 -I ledger.py set   <ledger file> <verdict file>
  python3 -I ledger.py table <ledger file>

`set` reads many verdicts at once. One per line, cells separated by a tab or by " | ":
  F1 | title | 50 customer queries for one page, InvoiceApi.java:41
  R3 S41 S42 | F1 | one query per order
  S17 | ok | page size is capped at 100 on line 31
  + | src/orders.ts:41 | the total is read before the lock
A line that starts with + adds a suspicion of your own. It becomes a row (O1, O2, ...) that needs a verdict too.
Every finding needs a title line, so that a second reviewer knows what is already covered.
`table` prints the coverage table for the report.

`new` writes one row for each route, each source file without a route, each schema or settings file, and each
place from scan_candidates.py.
With --changed it keeps only files that differ from that commit, plus files that git does not track yet.
`new` on an existing ledger keeps the verdicts of rows that did not change.

The file has tab-separated columns:  id, kind, place, what, verdict, reason
Rows of kind "finding" hold the titles. A verdict is one of:
  F1  or  F1,F4   it is part of these findings
  ok              looked at, nothing wrong; the reason says what makes it safe
  dropped         looked wrong and is not; the reason says why
`check` ends with exit code 1 if a row is missing, has no verdict, has no reason, or names a finding that
the report does not have, or if the report points to a line that does not exist. It proves that every row got an answer. It cannot prove that the answers are right.
"""
import argparse
import collections
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True  # leave no files in the skill's folder
sys.path.insert(0, str(HERE))
from list_routes import SKIP, TEST_FILE  # noqa: E402
from scan_candidates import CODE, RULES, Scan  # noqa: E402

FINDINGS = r"F\d+(?:,F\d+)*"
HEAD = "id\tkind\tplace\twhat\tverdict\treason"
VAGUE = re.compile(r"(?:ok|fine|safe|reviewed|checked|n/?a|no issues?|looks? (?:ok|good|fine)|not an? (?:issue|problem)|done|-|\.)*[\s.]*", re.I)


def changed_files(source, commit):
    def git(*args):
        done = subprocess.run(["git", "-C", source, *args], capture_output=True, text=True)
        if done.returncode:
            sys.exit(f"git failed: {done.stderr.strip()}")
        return {line for line in done.stdout.split("\0") if line}
    return git("diff", "--name-only", "-z", "--relative", "--diff-filter=d", commit, "--") | git("ls-files", "-z", "--others", "--exclude-standard")


def expected(source, commit):
    """Every row the review must answer: key -> (kind, place, what)."""
    only = changed_files(source, commit) if commit else None
    rows, seen = collections.OrderedDict(), collections.Counter()

    def add(kind, rel, line, what):
        if only is not None and rel not in only:
            return
        base = (kind, rel, what)       # no line number, so a moved line keeps its verdict
        seen[base] += 1
        rows[(*base, seen[base])] = (kind, f"{rel}:{line}", what)

    done = subprocess.run([sys.executable, "-I", str(HERE / "list_routes.py"), source], capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stderr)
    with_route = set()
    for line in done.stdout.splitlines():
        verb, route, place = line.split("\t")
        rel, number = place.rsplit(":", 1)
        if verb != "GROUP":
            with_route.add(rel)
            add("route", rel, number, f"{verb} {route}")
    scan = Scan(source)
    for s in scan.sources:
        if s.rel not in with_route and s.functions:
            add("file", s.rel, 1, "no route here: what calls it, and what does it hold or repeat?")
    for rel, _ in scan.schema:
        add("file", rel, 1, "schema: keys, indexes, constraints, and what removes old rows")
    for rule, rel, line, name, extra in scan.run():
        add("scan", rel, line, f"{rule} in {name}{f' [{extra}]' if extra else ''}: {RULES[rule]}")
    for rel in settings(source):
        add("file", rel, 1, "settings: pools, time limits, memory, copies, health checks, shutdown")
    return rows


def settings(source):
    """Files that set limits: application settings, containers, deployment. Not lock files, editor or test settings."""
    for folder, names, files in os.walk(source):
        names[:] = sorted(n for n in names if n not in SKIP and (not n.startswith(".") or n == ".platform"))
        for name in sorted(files):
            path = pathlib.Path(folder, name)
            low = name.lower()
            known = path.suffix in {".yml", ".yaml", ".toml", ".properties", ".conf", ".tf", ".ini", ".hocon"} or low.startswith(("dockerfile", "procfile", "appsettings", ".env.example", "nginx"))
            tool = re.match(r"(?:\.|pnpm|mkdocs|openapi|swagger|pyproject|rustfmt|clippy|codecov|messages|phpunit|tox|pytest)", low) or "lock" in low or re.search(r"i18n|locale|translation", str(path.relative_to(source)).lower())
            if known and not tool and not path.is_symlink():
                yield str(path.relative_to(source))


def key_of(rows):
    seen = collections.Counter()
    for row in rows:
        if row[1] in ("finding", "own"):
            continue
        base = (row[1], row[2].rsplit(":", 1)[0], row[3])
        seen[base] += 1
        yield (*base, seen[base]), row


def read(path):
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line == HEAD:
            continue
        cells = line.split("\t")
        if len(cells) < 4:
            sys.exit(f"{path}:{number}: expected tab-separated columns: {HEAD!r}")
        rows.append((cells + ["", ""])[:6])
    return rows


def write(path, rows):
    path.write_text("\n".join([HEAD, *("\t".join(r) for r in rows)]) + "\n", encoding="utf-8")


def new(args):
    before_rows = read(args.ledger) if args.ledger.exists() else []
    old = dict(key_of(before_rows))
    used = [int(r[0][1:]) for r in old.values() if re.fullmatch(r"[RLS]\d+", r[0])]
    number, rows = max(used, default=0), []
    for key, (kind, place, what) in expected(args.source, args.changed).items():
        before = old.get(key)
        if before:
            rows.append([before[0], kind, place, what, before[4], before[5]])
        else:
            number += 1
            rows.append([{"route": "R", "file": "L", "scan": "S"}[kind] + str(number), kind, place, what, "", ""])
    write(args.ledger, rows + [r for r in before_rows if r[1] in ("finding", "own")])
    kinds = collections.Counter(r[1] for r in rows)
    print(f"{args.ledger}: {kinds['route']} routes, {kinds['file']} other files, {kinds['scan']} places to check. "
          f"{sum(1 for r in rows if r[4])} already have a verdict.")


def set_verdict(args):
    rows = read(args.ledger)
    by_id, titles, done = {r[0]: r for r in rows}, 0, set()
    changes, wrong = [], []
    for number, line in enumerate(args.verdicts.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = [c.strip() for c in (line.split("\t") if "\t" in line else re.split(r"\s\|\s", line, maxsplit=2))]
        if len(cells) != 3:
            wrong.append(f"line {number}: expected 3 cells: ids | verdict | reason")
            continue
        if cells[0] == "+":
            changes.append(([], "+", (cells[1], cells[2])))
            continue
        ids, verdict, reason = re.split(r"[\s,]+", cells[0]), cells[1].replace(" ", ""), re.sub(r"\s+", " ", cells[2])
        if verdict == "title":
            if len(ids) != 1 or not re.fullmatch(r"F\d+", ids[0]):
                wrong.append(f"line {number}: a title belongs to one finding, such as F1")
            changes.append((ids, verdict, reason))
        elif verdict not in ("ok", "dropped") and not re.fullmatch(FINDINGS, verdict):
            wrong.append(f"line {number}: the verdict must be title, ok, dropped, or finding IDs such as F1 or F1,F4")
        else:
            unknown = [i for i in ids if i not in by_id or by_id[i][1] == "finding"]
            if unknown:
                wrong.append(f"line {number}: not in the ledger: {', '.join(unknown)}")
            changes.append((ids, verdict, reason))
    if wrong:
        sys.exit("Nothing was changed.\n" + "\n".join(wrong))
    for ids, verdict, reason in changes:
        if verdict == "+":
            name = f"O{1 + max((int(r[0][1:]) for r in rows if r[1] == 'own'), default=0)}"
            rows.append([name, "own", *reason, "", ""])
            print(f"{name}: {reason[0]} {reason[1]}")
            continue
        if verdict == "title":
            if ids[0] not in by_id:
                rows.append([ids[0], "finding", "-", "", "-", "-"])
                by_id[ids[0]] = rows[-1]
            by_id[ids[0]][3] = reason
            titles += 1
            continue
        for i in ids:
            by_id[i][4:] = [verdict, reason]
            done.add(i)
    write(args.ledger, rows)
    print(f"{len(done)} rows and {titles} titles set. {sum(1 for r in rows if not r[4])} rows still open.")


def table(args):
    rows = read(args.ledger)
    print("| Operation | Place | Verdict | Why |\n| --- | --- | --- | --- |")
    for _, kind, place, what, verdict, reason in rows:
        if kind == "route":
            print("| " + " | ".join(c.replace("|", "\\|") for c in (what, place, verdict or "no answer yet", reason)) + " |")


def bad_places(source, text):
    """Places such as src/a.ts:41 in the report that do not exist, or that point to an empty line."""
    files = collections.defaultdict(list)
    for folder, names, found in os.walk(source):
        names[:] = [n for n in names if n not in {"node_modules", ".git"}]
        for name in found:
            files[name].append(pathlib.Path(folder, name))
    for name, number in sorted(set(re.findall(r"([\w./@\[\]-]*[\w\])-]\.[A-Za-z]\w{0,10}):(\d+)", text))):
        homes = [p for p in files.get(name.rsplit("/", 1)[-1], []) if str(p).endswith(name.lstrip("./"))]
        if not homes:
            continue
        lines = [p.read_text(encoding="utf-8", errors="replace").splitlines() for p in homes]
        if not any(0 < int(number) <= len(x) and x[int(number) - 1].strip() for x in lines):
            yield f"the report points to {name}:{number}, which is empty or does not exist"


def check(args):
    everything, problems = read(args.ledger), []
    titles = {r[0]: r[3] for r in everything if r[1] == "finding"}
    rows = [r for r in everything if r[1] != "finding"]
    have = dict(key_of(rows))
    for key, (kind, place, what) in expected(args.source, args.changed).items():
        if key not in have:
            problems.append(f"missing row: {kind} {place} {what}  (run `new` again to add it)")
    named = set()
    for ident, _, place, what, verdict, reason in rows:
        label = f"{ident} {place} {what[:60]}"
        if not verdict:
            problems.append(f"no verdict: {label}")
        elif re.fullmatch(FINDINGS, verdict):
            named |= set(verdict.split(","))
        elif verdict not in ("ok", "dropped"):
            problems.append(f"unknown verdict {verdict!r}: {label}")
        elif VAGUE.fullmatch(reason.strip()):
            problems.append(f"no real reason for {verdict}: {label}")
    for f in sorted(named - titles.keys(), key=lambda x: int(x[1:])):
        problems.append(f"no title for {f}")
    if args.report:
        text = args.report.read_text(encoding="utf-8")
        problems += bad_places(args.source, text)
        quiet = {r[2].rsplit(":", 1)[0] for r in rows if re.fullmatch(FINDINGS, r[4])}
        for rel in sorted(q for q in quiet if q.rsplit("/", 1)[-1] not in text):
            print(f"note: {rel} has findings in the ledger and is never named in the report")
        for f in sorted(named, key=lambda x: int(x[1:])):
            if not re.search(rf"\b{f}\b", text):
                problems.append(f"{f} is in the ledger and not in the report")
        for f in sorted(set(re.findall(r"^\W*(F\d+)\b", text, re.M)) - named, key=lambda x: int(x[1:])):
            print(f"note: {f} is in the report and no ledger row points to it")
    repeated = collections.Counter(r[5].strip().lower() for r in rows if r[4] in ("ok", "dropped"))
    for reason, count in repeated.items():
        if count >= 12:
            print(f"note: {count} rows share the reason {reason[:60]!r}; make sure that each was really looked at")
    for p in problems[:60]:
        print(p)
    if len(problems) > 60:
        print(f"... and {len(problems) - 60} more")
    print(f"{'NOT COMPLETE' if problems else 'COMPLETE'}: {sum(1 for r in rows if r[4])} of {len(rows)} rows have a verdict, {len(problems)} problems.")
    sys.exit(1 if problems else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(required=True)
    for name, run in (("new", new), ("check", check)):
        p = sub.add_parser(name)
        p.add_argument("source")
        p.add_argument("ledger", type=pathlib.Path)
        p.add_argument("--changed", metavar="COMMIT")
        if name == "check":
            p.add_argument("--report", type=pathlib.Path)
        p.set_defaults(run=run)
    p = sub.add_parser("set")
    p.add_argument("ledger", type=pathlib.Path)
    p.add_argument("verdicts", type=pathlib.Path)
    p.set_defaults(run=set_verdict)
    p = sub.add_parser("table")
    p.add_argument("ledger", type=pathlib.Path)
    p.set_defaults(run=table)
    args = parser.parse_args()
    if getattr(args, "source", None) and not pathlib.Path(args.source).is_dir():
        sys.exit(f"Not a folder: {args.source}")
    args.run(args)


if __name__ == "__main__":
    main()
