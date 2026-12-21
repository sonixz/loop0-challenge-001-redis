"""Independent checks for the CodeCrafters Redis *Pub/Sub* extension (stages MX3 to ZE9).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only. Uses port 6390.

Usage: python3 tests/independent_pubsub.py <path-to-server-dir> [last_stage_slug]
"""

import os
import select
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_replication import Conn  # noqa: E402

ORDER = ["mx3", "zc8", "aw8", "lf1", "hf2", "dn4", "ze9"]
RESULTS = []


def check(name, got, want):
    ok = want(got) if callable(want) else got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r}" + ("" if callable(want) else f" want {want!r}"))


def pending(c, seconds=0.3):
    if c.buf:
        return c.value()
    ready, _, _ = select.select([c.sock], [], [], seconds)
    return c.value() if ready else "nothing"


def main():
    server_dir = sys.argv[1]
    last = sys.argv[2] if len(sys.argv) > 2 else ORDER[-1]
    stages = ORDER[: ORDER.index(last) + 1]
    proc = subprocess.Popen([sys.executable, "-m", "app.main", "--port", "6390"], cwd=server_dir,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        a, b, c, pub = Conn.to(6390), Conn.to(6390), Conn.to(6390), Conn.to(6390)
        check("mx3 SUBSCRIBE", a.cmd("SUBSCRIBE", "foo"), ["subscribe", "foo", 1])
        if "zc8" in stages:
            check("zc8 second channel", a.cmd("SUBSCRIBE", "baz"), ["subscribe", "baz", 2])
            check("zc8 same channel again", a.cmd("SUBSCRIBE", "baz"), ["subscribe", "baz", 2])
            check("zc8 count is per client", b.cmd("SUBSCRIBE", "foo"), ["subscribe", "foo", 1])
        if "aw8" in stages:
            check("aw8 SET refused in subscribed mode", a.cmd("SET", "k", "v"), lambda g: g.startswith("-ERR Can't execute 'set'"))
            check("aw8 ECHO refused", a.cmd("ECHO", "x"), lambda g: g.startswith("-ERR Can't execute 'echo'"))
        if "lf1" in stages:
            check("lf1 PING in subscribed mode", a.cmd("PING"), ["pong", ""])
            check("lf1 PING elsewhere", pub.cmd("PING"), "+PONG")
        if "hf2" in stages:
            c.cmd("SUBSCRIBE", "bar")
            check("hf2 PUBLISH counts subscribers", pub.cmd("PUBLISH", "foo", "hello"), 2 if "zc8" in stages else 1)
            check("hf2 PUBLISH to bar", pub.cmd("PUBLISH", "bar", "world"), 1)
            if "dn4" in stages:
                check("dn4 a got foo", pending(a), ["message", "foo", "hello"])
                if "zc8" in stages:
                    check("dn4 b got foo", pending(b), ["message", "foo", "hello"])
                check("dn4 c got bar", pending(c), ["message", "bar", "world"])
                check("dn4 a did not get bar", pending(a), "nothing")
            if "ze9" in stages:
                check("ze9 UNSUBSCRIBE", a.cmd("UNSUBSCRIBE", "foo"), ["unsubscribe", "foo", 1 if "zc8" in stages else 0])
                pub.cmd("PUBLISH", "foo", "after")
                check("ze9 unsubscribed client gets nothing", pending(a), "nothing")
                if "zc8" in stages:
                    check("ze9 other subscriber still gets it", pending(b), ["message", "foo", "after"])
    except Exception as exc:  # report, never hide
        RESULTS.append(False)
        print(f"FAIL  {type(exc).__name__}: {exc}")
    finally:
        proc.terminate()
        proc.wait(timeout=5)
    ok = all(RESULTS)
    print(f"SUMMARY independent pubsub (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
          f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
          f"python {sys.version.split()[0]}, {os.uname().sysname})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
