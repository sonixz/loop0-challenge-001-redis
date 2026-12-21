"""Independent checks for the *Bitmaps* extension (BQ9 to FR8). NOT CodeCrafters-validated.

Usage: python3 tests/independent_bitmaps.py <path-to-server-dir> [last_stage_slug]
"""
import sys
from harness import Conn, check, run

ORDER = ["bq9", "qj1", "yj2", "pk5", "yf6", "nx3", "hv4", "dk2", "fr8"]


def c():
    return Conn.to(6390)


def bq9():
    x = c()
    check("bq9 SETBIT returns old bit", x.cmd("SETBIT", "b1", 3, 1), 0)
    check("bq9 SETBIT again returns 1", x.cmd("SETBIT", "b1", 3, 1), 1)


def qj1():
    x = c()
    x.cmd("SETBIT", "b2", 2, 1)
    check("qj1 GETBIT set", x.cmd("GETBIT", "b2", 2), 1)
    check("qj1 GETBIT unset", x.cmd("GETBIT", "b2", 3), 0)
    check("qj1 GETBIT missing key", x.cmd("GETBIT", "nokey", 2), 0)
    check("qj1 GETBIT past the end", x.cmd("GETBIT", "b2", 100), 0)


def yj2():
    x = c()
    x.cmd("SET", "b3", "A")  # 0b01000001
    check("yj2 GETBIT on SET string", [x.cmd("GETBIT", "b3", i) for i in (0, 1, 7)], [0, 1, 1])


def pk5():
    x = c()
    x.cmd("SETBIT", "b4", 1, 1)
    check("pk5 GET bitmap", x.cmd("GET", "b4"), "@")


def yf6():
    x = c()
    x.cmd("SETBIT", "b5", 1, 1)
    check("yf6 STRLEN 1", x.cmd("STRLEN", "b5"), 1)
    check("yf6 grow", x.cmd("SETBIT", "b5", 10, 1), 0)
    check("yf6 GETBIT new", x.cmd("GETBIT", "b5", 10), 1)
    check("yf6 STRLEN 2", x.cmd("STRLEN", "b5"), 2)
    check("yf6 STRLEN missing", x.cmd("STRLEN", "nokey"), 0)


def nx3():
    x = c()
    x.cmd("SETBIT", "b6", 1, 1)
    x.cmd("SETBIT", "b6", 10, 1)
    check("nx3 BITCOUNT all", x.cmd("BITCOUNT", "b6"), 2)
    check("nx3 BITCOUNT 0 0", x.cmd("BITCOUNT", "b6", 0, 0), 1)
    check("nx3 BITCOUNT 1 1", x.cmd("BITCOUNT", "b6", 1, 1), 1)
    check("nx3 BITCOUNT 2 5", x.cmd("BITCOUNT", "b6", 2, 5), 0)


def pair(x, a, abits, b, bbits):
    for k, bits in ((a, abits), (b, bbits)):
        for i in bits:
            x.cmd("SETBIT", k, i, 1)


def hv4():
    x = c()
    pair(x, "k1", (0, 4), "k2", (0, 6))
    check("hv4 BITOP AND length", x.cmd("BITOP", "AND", "d1", "k1", "k2"), 1)
    check("hv4 bits", [x.cmd("GETBIT", "d1", i) for i in (0, 4, 6)], [1, 0, 0])


def dk2():
    x = c()
    pair(x, "k3", (1, 10), "k4", (1,))
    check("dk2 BITOP AND different lengths", x.cmd("BITOP", "AND", "d2", "k3", "k4"), 2)
    check("dk2 bits", [x.cmd("GETBIT", "d2", i) for i in (1, 10)], [1, 0])


def fr8():
    x = c()
    pair(x, "k5", (0, 4), "k6", (0, 6))
    check("fr8 BITOP OR", x.cmd("BITOP", "OR", "d3", "k5", "k6"), 1)
    check("fr8 bits", [x.cmd("GETBIT", "d3", i) for i in (0, 4, 6)], [1, 1, 1])
    pair(x, "k7", (1, 10), "k8", (1,))
    check("fr8 BITOP OR different lengths", x.cmd("BITOP", "OR", "d4", "k7", "k8"), 2)
    check("fr8 bit past shorter source", x.cmd("GETBIT", "d4", 10), 1)


if __name__ == "__main__":
    sys.exit(run("bitmaps", ORDER, globals(), sys.argv))
