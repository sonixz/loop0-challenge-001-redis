"""Independent checks for the CodeCrafters Redis *Streams* extension (stages CC3 to XU1).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only.

Usage: python3 tests/independent_streams.py <path-to-server-dir> [last_stage_slug]
"""

import os
import select
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_lists import Client, rand  # noqa: E402

ORDER = ["cc3", "cf6", "hq8", "yh3", "xu6", "zx1", "yp1", "fs1", "um0", "ru9", "bs1", "hw1", "xu1"]
SMALLER = "ERR The ID specified in XADD is equal or smaller than the target stream top item"
ZERO = "ERR The ID specified in XADD must be greater than 0-0"
RESULTS = []


def check(name, got, want):
    if isinstance(got, Exception):
        got = f"error: {got}"
    ok = got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r} want {want!r}")


def blocked(client, seconds):
    """Read a reply if one arrives within seconds; otherwise 'still blocked' (the client stays usable)."""
    ready, _, _ = select.select([client.sock], [], [], seconds)
    return client.read() if ready else "still blocked"


def cc3(c):
    k = rand()
    c.cmd("SET", k, "foo")
    check("cc3 TYPE string", c.cmd("TYPE", k), "string")
    check("cc3 TYPE missing", c.cmd("TYPE", rand()), "none")
    lk = rand()
    c.cmd("RPUSH", lk, "a")
    check("cc3 TYPE list (extra)", c.cmd("TYPE", lk), "list")


def cf6(c):
    k = rand()
    check("cf6 XADD explicit id", c.cmd("XADD", k, "0-1", "foo", "bar"), "0-1")
    check("cf6 TYPE stream", c.cmd("TYPE", k), "stream")
    check("cf6 GET on stream is WRONGTYPE (extra)", str(c.cmd("GET", k)).startswith("WRONGTYPE"), True)


def hq8(c):
    k = rand()
    check("hq8 XADD 1-1", c.cmd("XADD", k, "1-1", "foo", "bar"), "1-1")
    check("hq8 XADD 1-2", c.cmd("XADD", k, "1-2", "bar", "baz"), "1-2")
    check("hq8 equal id rejected", c.cmd("XADD", k, "1-2", "baz", "foo"), f"error: {SMALLER}")
    check("hq8 smaller ms rejected", c.cmd("XADD", k, "0-3", "baz", "foo"), f"error: {SMALLER}")
    check("hq8 0-0 rejected", c.cmd("XADD", k, "0-0", "baz", "foo"), f"error: {ZERO}")
    fresh = rand()
    check("hq8 0-0 on a new key rejected", c.cmd("XADD", fresh, "0-0", "a", "b"), f"error: {ZERO}")
    check("hq8 rejected XADD creates no key", c.cmd("TYPE", fresh), "none")


def yh3(c):
    k = rand()
    check("yh3 0-* on empty stream", c.cmd("XADD", k, "0-*", "foo", "bar"), "0-1")
    check("yh3 5-* first", c.cmd("XADD", k, "5-*", "foo", "bar"), "5-0")
    check("yh3 5-* again", c.cmd("XADD", k, "5-*", "bar", "baz"), "5-1")


def xu6(c):
    k = rand()
    before = int(time.time() * 1000)
    got = c.cmd("XADD", k, "*", "foo", "bar")
    after = int(time.time() * 1000)
    ms, _, seq = got.partition("-")
    check("xu6 * uses current time in ms", before <= int(ms) <= after, True)
    check("xu6 * sequence 0", seq, "0")


def three(c):
    k = rand()
    for i, (a, b) in enumerate([("foo", "bar"), ("bar", "baz"), ("baz", "foo")], 1):
        c.cmd("XADD", k, f"0-{i}", a, b)
    return k


def zx1(c):
    k = three(c)
    check("zx1 XRANGE 0-2 0-3", c.cmd("XRANGE", k, "0-2", "0-3"), [["0-2", ["bar", "baz"]], ["0-3", ["baz", "foo"]]])
    check("zx1 XRANGE without sequence", c.cmd("XRANGE", k, "0", "0"), [["0-1", ["foo", "bar"]], ["0-2", ["bar", "baz"]], ["0-3", ["baz", "foo"]]])


def yp1(c):
    k = three(c)
    check("yp1 XRANGE - 0-2", c.cmd("XRANGE", k, "-", "0-2"), [["0-1", ["foo", "bar"]], ["0-2", ["bar", "baz"]]])


def fs1(c):
    k = three(c)
    check("fs1 XRANGE 0-2 +", c.cmd("XRANGE", k, "0-2", "+"), [["0-2", ["bar", "baz"]], ["0-3", ["baz", "foo"]]])


def um0(c):
    k = rand()
    c.cmd("XADD", k, "0-1", "temperature", "96")
    check("um0 XREAD one stream", c.cmd("XREAD", "STREAMS", k, "0-0"), [[k, [["0-1", ["temperature", "96"]]]]])
    check("um0 XREAD exclusive", c.cmd("XREAD", "STREAMS", k, "0-1"), None)


def ru9(c):
    a, b = rand(), rand()
    c.cmd("XADD", a, "0-1", "temperature", "95")
    c.cmd("XADD", b, "0-2", "humidity", "97")
    check("ru9 XREAD two streams in order", c.cmd("XREAD", "streams", a, b, "0-0", "0-1"),
          [[a, [["0-1", ["temperature", "95"]]]], [b, [["0-2", ["humidity", "97"]]]]])


def bs1(c):
    k = rand()
    c.cmd("XADD", k, "0-1", "temperature", "96")
    waiter = Client()
    waiter.send("XREAD", "BLOCK", 1000, "streams", k, "0-1")
    time.sleep(0.3)
    c.cmd("XADD", k, "0-2", "temperature", "95")
    check("bs1 blocked XREAD gets the new entry", waiter.read(), [[k, [["0-2", ["temperature", "95"]]]]])
    t0 = time.monotonic()
    got = waiter.cmd("XREAD", "block", 1000, "streams", k, "0-2")
    elapsed = time.monotonic() - t0
    check("bs1 timeout gives null array", got, None)
    check("bs1 timeout honoured (0.9-2.0 s)", 0.9 <= elapsed < 2.0, True)


def hw1(c):
    k = rand()
    c.cmd("XADD", k, "0-1", "temperature", "96")
    waiter = Client()
    waiter.send("XREAD", "BLOCK", 0, "streams", k, "0-1")
    check("hw1 BLOCK 0 still blocked after 1 s", blocked(waiter, 1.0), "still blocked")
    c.cmd("XADD", k, "0-2", "temperature", "95")
    check("hw1 BLOCK 0 then entry", waiter.read(), [[k, [["0-2", ["temperature", "95"]]]]])


def xu1(c):
    k = rand()
    c.cmd("XADD", k, "0-1", "temperature", "96")
    waiter = Client()
    waiter.send("XREAD", "BLOCK", 0, "streams", k, "$")
    time.sleep(0.5)
    c.cmd("XADD", k, "0-2", "temperature", "95")
    check("xu1 $ returns only the new entry", waiter.read(), [[k, [["0-2", ["temperature", "95"]]]]])
    check("xu1 $ with timeout gives null array", waiter.cmd("XREAD", "BLOCK", 1000, "streams", k, "$"), None)


def main():
    server_dir = sys.argv[1]
    last = sys.argv[2] if len(sys.argv) > 2 else ORDER[-1]
    stages = ORDER[: ORDER.index(last) + 1]
    proc = subprocess.Popen([sys.executable, "-m", "app.main"], cwd=server_dir,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        c = Client()
        for name in stages:
            try:
                globals()[name](c)
            except Exception as exc:  # report, never hide
                RESULTS.append(False)
                print(f"FAIL  {name}: {type(exc).__name__}: {exc}")
                c = Client()
        ok = all(RESULTS)
        print(f"SUMMARY independent streams (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
              f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
              f"python {sys.version.split()[0]}, {os.uname().sysname})")
        return 0 if ok else 1
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
