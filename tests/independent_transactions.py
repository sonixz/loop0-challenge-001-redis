"""Independent checks for the CodeCrafters Redis *Transactions* extension (stages SI4 to HQ1).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only.

Usage: python3 tests/independent_transactions.py <path-to-server-dir> [last_stage_slug]
"""

import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_lists import Client, rand  # noqa: E402

ORDER = ["si4", "lz8", "mk1", "pn0", "lo4", "we1", "rs9", "fy6", "rl9", "sg9", "jf8",
         "jb7", "jq9", "mh8", "fp0", "uo9", "bn1", "fn4", "hq1"]
NOT_INT = "error: ERR value is not an integer or out of range"
RESULTS = []


def norm(v):
    if isinstance(v, Exception):
        return f"error: {v}"
    if isinstance(v, list):
        return [norm(x) for x in v]
    return v


def check(name, got, want):
    got = norm(got)
    ok = want(got) if callable(want) else got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r}" + ("" if callable(want) else f" want {want!r}"))


def si4(c):
    k = rand()
    c.cmd("SET", k, "41")
    check("si4 INCR existing", c.cmd("INCR", k), 42)
    check("si4 value stored as string", c.cmd("GET", k), "42")


def lz8(c):
    check("lz8 INCR missing", c.cmd("INCR", rand()), 1)


def mk1(c):
    k = rand()
    c.cmd("SET", k, "xyz")
    check("mk1 INCR non-integer", c.cmd("INCR", k), NOT_INT)


def pn0(c):
    t = Client()
    check("pn0 MULTI", t.cmd("MULTI"), "OK")


def lo4(c):
    check("lo4 EXEC without MULTI", Client().cmd("EXEC"), "error: ERR EXEC without MULTI")


def we1(c):
    t = Client()
    t.cmd("MULTI")
    check("we1 empty EXEC", t.cmd("EXEC"), [])
    check("we1 second EXEC", t.cmd("EXEC"), "error: ERR EXEC without MULTI")


def rs9(c):
    t, k = Client(), rand()
    t.cmd("MULTI")
    check("rs9 SET queued", t.cmd("SET", k, "41"), "QUEUED")
    check("rs9 INCR queued", t.cmd("INCR", k), "QUEUED")
    check("rs9 not executed yet", Client().cmd("GET", k), None)


def fy6(c):
    t, k, b = Client(), rand(), rand()
    t.cmd("MULTI")
    for cmd in (("SET", k, "6"), ("INCR", k), ("INCR", b), ("GET", b)):
        t.cmd(*cmd)
    check("fy6 EXEC replies", t.cmd("EXEC"), ["OK", 7, 1, "1"])
    check("fy6 effect visible", Client().cmd("GET", k), "7")


def rl9(c):
    t, k = Client(), rand()
    t.cmd("MULTI")
    t.cmd("SET", k, "41")
    t.cmd("INCR", k)
    check("rl9 DISCARD", t.cmd("DISCARD"), "OK")
    check("rl9 nothing applied", t.cmd("GET", k), None)
    check("rl9 DISCARD without MULTI", t.cmd("DISCARD"), "error: ERR DISCARD without MULTI")


def sg9(c):
    t, f, b = Client(), rand(), rand()
    t.cmd("SET", f, "abc")
    t.cmd("SET", b, "41")
    t.cmd("MULTI")
    t.cmd("INCR", f)
    t.cmd("INCR", b)
    check("sg9 EXEC continues after a failing command", t.cmd("EXEC"), [NOT_INT, 42])
    check("sg9 foo unchanged", t.cmd("GET", f), "abc")
    check("sg9 bar incremented", t.cmd("GET", b), "42")


def jf8(c):
    k = rand()
    clients = [Client() for _ in range(3)]
    for t in clients:
        check("jf8 MULTI", t.cmd("MULTI"), "OK")
        check("jf8 INCR queued", t.cmd("INCR", k), "QUEUED")
    check("jf8 EXEC 1", clients[0].cmd("EXEC"), [1])
    check("jf8 EXEC 2", clients[1].cmd("EXEC"), [2])
    check("jf8 EXEC 3", clients[2].cmd("EXEC"), [3])


def jb7(c):
    check("jb7 WATCH", Client().cmd("WATCH", rand()), "OK")


def jq9(c):
    t = Client()
    t.cmd("MULTI")
    check("jq9 WATCH inside MULTI", t.cmd("WATCH", rand()),
          lambda g: isinstance(g, str) and all(w in g for w in ("ERR", "WATCH", "inside MULTI", "not allowed")))


def watched_abort(label, watch, touch, expect_abort, pre_set=True):
    one, two = Client(), Client()
    f, b = watch[0], rand()
    if pre_set:
        for k in watch:
            one.cmd("SET", k, "100")
    one.cmd("SET", b, "200")
    one.cmd("WATCH", *watch)
    one.cmd("MULTI")
    one.cmd("SET", b, "300")
    two.cmd("SET", touch, "200")
    check(f"{label} EXEC", one.cmd("EXEC"), None if expect_abort else ["OK"])
    check(f"{label} bar", two.cmd("GET", b), "200" if expect_abort else "300")
    return one, two, b


def mh8(c):
    f = rand()
    watched_abort("mh8 watched key changed", [f], f, True)
    watched_abort("mh8 other key changed", [rand()], rand(), False)
    # rewriting the same value still counts as a modification
    one, two, g = Client(), Client(), rand()
    one.cmd("SET", g, "100")
    one.cmd("WATCH", g)
    one.cmd("MULTI")
    one.cmd("GET", g)
    two.cmd("SET", g, "100")
    check("mh8 same value rewritten aborts", one.cmd("EXEC"), None)


def fp0(c):
    f, g = rand(), rand()
    watched_abort("fp0 one of two watched keys changed", [f, g], g, True)


def uo9(c):
    f = rand()
    watched_abort("uo9 missing watched key created", [f], f, True, pre_set=False)


def bn1(c):
    one, two, f = Client(), Client(), rand()
    one.cmd("SET", f, "100")
    one.cmd("WATCH", f)
    two.cmd("SET", f, "200")
    check("bn1 UNWATCH", one.cmd("UNWATCH"), "OK")
    one.cmd("MULTI")
    one.cmd("SET", f, "400")
    check("bn1 EXEC after UNWATCH", one.cmd("EXEC"), ["OK"])
    check("bn1 write applied", two.cmd("GET", f), "400")
    check("bn1 UNWATCH with nothing watched", Client().cmd("UNWATCH"), "OK")


def fn4(c):
    f = rand()
    one, two, b = watched_abort("fn4 first EXEC aborts", [f], f, True)
    one.cmd("MULTI")
    one.cmd("SET", b, "300")
    check("fn4 second EXEC succeeds", one.cmd("EXEC"), ["OK"])
    check("fn4 write applied", two.cmd("GET", b), "300")


def hq1(c):
    one, two, f, b = Client(), Client(), rand(), rand()
    one.cmd("SET", f, "100")
    one.cmd("SET", b, "200")
    one.cmd("WATCH", f)
    one.cmd("MULTI")
    one.cmd("SET", b, "300")
    two.cmd("SET", f, "400")
    check("hq1 DISCARD", one.cmd("DISCARD"), "OK")
    one.cmd("MULTI")
    one.cmd("SET", b, "300")
    check("hq1 EXEC after DISCARD", one.cmd("EXEC"), ["OK"])
    check("hq1 write applied", two.cmd("GET", b), "300")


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
        print(f"SUMMARY independent transactions (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
              f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
              f"python {sys.version.split()[0]}, {os.uname().sysname})")
        return 0 if ok else 1
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
