"""Independent checks for the *Sorted sets* extension (CT1 to SQ7). NOT CodeCrafters-validated.

Usage: python3 tests/independent_zset.py <path-to-server-dir> [last_stage_slug]
"""
import sys
from harness import Conn, check, run

ORDER = ["ct1", "hf1", "lg6", "ic1", "bj4", "kn4", "gd7", "sq7"]


def c():
    return Conn.to(6390)


def five(k):
    x = c()
    for score, m in (("100.0", "foo"), ("100.0", "bar"), ("20.0", "baz"), ("30.1", "caz"), ("40.2", "paz")):
        x.cmd("ZADD", k, score, m)
    return x


def ct1():
    check("ct1 ZADD new", c().cmd("ZADD", "z1", "10.0", "m"), 1)


def hf1():
    x = c()
    check("hf1 ZADD second member", x.cmd("ZADD", "z2", "20.0", "a") + x.cmd("ZADD", "z2", "30.1", "b"), 2)
    check("hf1 ZADD update", x.cmd("ZADD", "z2", "100.0", "a"), 0)


def lg6():
    x = five("z3")
    check("lg6 ranks", [x.cmd("ZRANK", "z3", m) for m in ("baz", "caz", "paz", "bar", "foo")], [0, 1, 2, 3, 4])
    check("lg6 missing member", x.cmd("ZRANK", "z3", "nope"), None)
    check("lg6 missing key", x.cmd("ZRANK", "nokey", "m"), None)


def ic1():
    x = five("z4")
    check("ic1 ZRANGE 2 4", x.cmd("ZRANGE", "z4", 2, 4), ["paz", "bar", "foo"])
    check("ic1 ZRANGE beyond end", x.cmd("ZRANGE", "z4", 3, 10), ["bar", "foo"])
    check("ic1 ZRANGE start > stop", x.cmd("ZRANGE", "z4", 3, 1), [])
    check("ic1 ZRANGE missing key", x.cmd("ZRANGE", "nokey", 0, 1), [])


def bj4():
    x = c()
    for score, m in (("20.0", "foo"), ("30.1", "bar"), ("40.2", "baz"), ("25.0", "paz"), ("25.0", "caz")):
        x.cmd("ZADD", "z5", score, m)
    check("bj4 ZRANGE 2 -1", x.cmd("ZRANGE", "z5", 2, -1), ["paz", "bar", "baz"])
    check("bj4 ZRANGE -2 -1", x.cmd("ZRANGE", "z5", -2, -1), ["bar", "baz"])
    check("bj4 ZRANGE -10 0", x.cmd("ZRANGE", "z5", -10, 0), ["foo"])


def kn4():
    x = c()
    for score, m in (("20.0", "a"), ("30.1", "b"), ("40.2", "c"), ("50.3", "d")):
        x.cmd("ZADD", "z6", score, m)
    check("kn4 ZCARD", x.cmd("ZCARD", "z6"), 4)
    x.cmd("ZADD", "z6", "100.0", "a")
    check("kn4 ZCARD after update", x.cmd("ZCARD", "z6"), 4)
    check("kn4 ZCARD missing", x.cmd("ZCARD", "nokey"), 0)


def gd7():
    x = c()
    x.cmd("ZADD", "z7", "30.1", "m2")
    check("gd7 ZSCORE", x.cmd("ZSCORE", "z7", "m2"), "30.1")
    x.cmd("ZADD", "z7", "100.99", "m2")
    check("gd7 ZSCORE updated", x.cmd("ZSCORE", "z7", "m2"), "100.99")
    check("gd7 ZSCORE missing member", x.cmd("ZSCORE", "z7", "m100"), None)
    check("gd7 ZSCORE missing key", x.cmd("ZSCORE", "nokey", "m"), None)


def sq7():
    x = c()
    for score, m in (("80.5", "foo"), ("50.3", "baz"), ("80.5", "bar")):
        x.cmd("ZADD", "z8", score, m)
    check("sq7 ZREM", x.cmd("ZREM", "z8", "baz"), 1)
    check("sq7 remaining", x.cmd("ZRANGE", "z8", 0, -1), ["bar", "foo"])
    check("sq7 ZREM missing", x.cmd("ZREM", "z8", "missing"), 0)
    check("sq7 TYPE zset (extra)", x.cmd("TYPE", "z8"), "+zset")


if __name__ == "__main__":
    sys.exit(run("sorted sets", ORDER, globals(), sys.argv))
