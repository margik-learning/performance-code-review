#!/usr/bin/env python3
"""Send a short burst of requests to an app on THIS computer, and time them. Python only, no packages.

  python3 -I burst.py <url> [--total 200] [--at-once 20] [--watch <url>] [--timeout 30]

--watch calls a second, cheap page once every 50 ms before and during the burst. If that page gets slower,
the two share something: a connection pool, a lock, a thread pool or the CPU.

It sends GET requests, and refuses every address that is not this computer. The numbers compare two versions
or two pages on one machine. They do not say how many users production can serve.
"""
import argparse
import http.client
import ipaddress
import socket
import statistics
import sys
import threading
import time
from urllib.parse import urlsplit


def local(url):
    parts = urlsplit(url)
    if parts.scheme != "http" or not parts.hostname:
        sys.exit(f"Not a plain http address: {url}")
    try:
        answers = socket.getaddrinfo(parts.hostname, parts.port or 80, type=socket.SOCK_STREAM)
    except socket.gaierror:
        sys.exit(f"Unknown address: {parts.hostname}")
    found = {i[4][0] for i in answers}
    if not all(ipaddress.ip_address(a.split("%")[0]).is_loopback for a in found):
        sys.exit(f"Refused: {parts.hostname} is not this computer.")
    return parts


def once(parts, timeout):
    start = time.perf_counter()
    try:
        conn = http.client.HTTPConnection(parts.hostname, parts.port or 80, timeout=timeout)
        conn.request("GET", (parts.path or "/") + (f"?{parts.query}" if parts.query else ""))
        answer = conn.getresponse()
        answer.read()
        conn.close()
        status = answer.status
    except (OSError, http.client.HTTPException) as e:
        status = type(e).__name__
    return (time.perf_counter() - start) * 1000, status


def report(name, rows):
    good = sorted(ms for ms, status in rows if isinstance(status, int) and status < 400)
    bad = {}
    for _, status in rows:
        if not (isinstance(status, int) and status < 400):
            bad[status] = bad.get(status, 0) + 1
    times = f"middle {statistics.median(good):.0f} ms, slowest 5% from {good[int(len(good) * .95)]:.0f} ms, worst {good[-1]:.0f} ms" if good else "no good answer"
    print(f"{name}: {len(rows)} calls, {times}" + (f", failed: {bad}" if bad else ""))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("url")
    p.add_argument("--total", type=int, default=200)
    p.add_argument("--at-once", type=int, default=20)
    p.add_argument("--watch")
    p.add_argument("--timeout", type=float, default=30)
    a = p.parse_args()
    if not (1 <= a.total <= 5000 and 1 <= a.at_once <= 200):
        p.error("--total must be 1 to 5000 and --at-once 1 to 200")
    target, watch = local(a.url), local(a.watch) if a.watch else None
    once(target, a.timeout)  # the first call often pays for start-up work
    if watch:
        once(watch, a.timeout)
        alone = []
        for _ in range(20):
            alone.append(once(watch, a.timeout))
            time.sleep(.05)
        report("watched page, before", alone)
    rows, during, left, lock, over = [], [], [a.total], threading.Lock(), threading.Event()

    def worker():
        while True:
            with lock:
                if not left[0]:
                    return
                left[0] -= 1
            row = once(target, a.timeout)
            with lock:
                rows.append(row)

    def watcher():
        while not over.is_set():
            during.append(once(watch, a.timeout))
            over.wait(.05)

    crowd = [threading.Thread(target=worker) for _ in range(a.at_once)]
    side = threading.Thread(target=watcher) if watch else None
    start = time.perf_counter()
    for t in crowd + ([side] if side else []):
        t.start()
    for t in crowd:
        t.join()
    took = time.perf_counter() - start
    over.set()
    if side:
        side.join()
    report(f"burst, {a.at_once} at once", rows)
    print(f"{len(rows) / took:.0f} calls a second")
    if watch:
        report("watched page, during", during)


if __name__ == "__main__":
    main()
