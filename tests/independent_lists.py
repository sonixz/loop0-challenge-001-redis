"""Independent checks for the CodeCrafters Redis *Lists* extension (stages MH6 to XJ7).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only.

Usage: python3 tests/independent_lists.py <path-to-server-dir> [last_stage_slug]
Runs the checks of every Lists stage up to and including last_stage_slug (default: all).
"""

import os
import random
import socket
import string
import subprocess
import sys
import threading
import time

HOST, PORT = "localhost", 6379
ORDER = ["mh6", "tn7", "lx4", "sf6", "ri1", "gu5", "fv6", "ef1", "jp1", "ec3", "xj7"]


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase, k=n))


class Client:
    def __init__(self):
        self.sock = socket.create_connection((HOST, PORT), timeout=3)
        self.f = self.sock.makefile("rb")

    def send(self, *parts):
        out = f"*{len(parts)}\r\n"
        for p in parts:
            p = str(p)
            out += f"${len(p.encode())}\r\n{p}\r\n"
        self.sock.sendall(out.encode())

    def read(self):
        """Decode one RESP reply into Python values (None for null bulk/array)."""
        line = self.f.readline()
        if not line:
            raise ConnectionError("connection closed")
        kind, body = line[:1], line[1:-2]
        if kind == b"+":
            return body.decode()
        if kind == b"-":
            return Exception(body.decode())
        if kind == b":":
            return int(body)
        if kind == b"$":
            n = int(body)
            if n < 0:
                return None
            data = self.f.read(n + 2)[:-2]
            return data.decode()
        if kind == b"*":
            n = int(body)
            if n < 0:
                return None
            return [self.read() for _ in range(n)]
        raise ValueError(f"unknown RESP type {line!r}")

    def cmd(self, *parts):
        self.send(*parts)
        return self.read()


RESULTS = []


def check(name, got, want):
    ok = got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r} want {want!r}")


def mh6(c):
    k = rand()
    check("mh6 RPUSH new list", c.cmd("RPUSH", k, "element"), 1)


def tn7(c):
    k = rand()
    check("tn7 RPUSH first", c.cmd("RPUSH", k, "e1"), 1)
    check("tn7 RPUSH append", c.cmd("RPUSH", k, "e2"), 2)


def lx4(c):
    k = rand()
    check("lx4 RPUSH 3 elements", c.cmd("RPUSH", k, "a", "b", "c"), 3)
    check("lx4 RPUSH 2 more", c.cmd("RPUSH", k, "d", "e"), 5)


def sf6(c):
    k = rand()
    c.cmd("RPUSH", k, "a", "b", "c", "d", "e")
    check("sf6 LRANGE 0 1", c.cmd("LRANGE", k, 0, 1), ["a", "b"])
    check("sf6 LRANGE 2 4", c.cmd("LRANGE", k, 2, 4), ["c", "d", "e"])
    check("sf6 LRANGE stop past end", c.cmd("LRANGE", k, 1, 99), ["b", "c", "d", "e"])
    check("sf6 LRANGE start past end", c.cmd("LRANGE", k, 5, 9), [])
    check("sf6 LRANGE start > stop", c.cmd("LRANGE", k, 3, 1), [])
    check("sf6 LRANGE missing list", c.cmd("LRANGE", rand(), 0, 1), [])


def ri1(c):
    k = rand()
    c.cmd("RPUSH", k, "a", "b", "c", "d", "e")
    check("ri1 LRANGE -2 -1", c.cmd("LRANGE", k, -2, -1), ["d", "e"])
    check("ri1 LRANGE 0 -3", c.cmd("LRANGE", k, 0, -3), ["a", "b", "c"])
    check("ri1 LRANGE 2 -1", c.cmd("LRANGE", k, 2, -1), ["c", "d", "e"])
    check("ri1 LRANGE -6 1 (clamped)", c.cmd("LRANGE", k, -6, 1), ["a", "b"])
    check("ri1 LRANGE -9 -7 (both out)", c.cmd("LRANGE", k, -9, -7), [])


def gu5(c):
    k = rand()
    check("gu5 LPUSH c", c.cmd("LPUSH", k, "c"), 1)
    check("gu5 LPUSH b a", c.cmd("LPUSH", k, "b", "a"), 3)
    check("gu5 LRANGE order", c.cmd("LRANGE", k, 0, -1), ["a", "b", "c"])


def fv6(c):
    k = rand()
    n = random.randint(1, 9)
    c.cmd("RPUSH", k, *[rand(3) for _ in range(n)])
    check("fv6 LLEN", c.cmd("LLEN", k), n)
    check("fv6 LLEN missing", c.cmd("LLEN", rand()), 0)


def ef1(c):
    k = rand()
    c.cmd("RPUSH", k, "one", "two", "three", "four", "five")
    check("ef1 LPOP", c.cmd("LPOP", k), "one")
    check("ef1 LRANGE rest", c.cmd("LRANGE", k, 0, -1), ["two", "three", "four", "five"])
    check("ef1 LPOP missing", c.cmd("LPOP", rand()), None)


def jp1(c):
    k = rand()
    c.cmd("RPUSH", k, "one", "two", "three", "four", "five")
    check("jp1 LPOP 2", c.cmd("LPOP", k, 2), ["one", "two"])
    check("jp1 LRANGE rest", c.cmd("LRANGE", k, 0, -1), ["three", "four", "five"])
    check("jp1 LPOP more than length", c.cmd("LPOP", k, 10), ["three", "four", "five"])


def ec3(_c):
    k = rand()
    waiter = Client()
    waiter.send("BLPOP", k, 0)
    time.sleep(0.2)
    pusher = Client()
    check("ec3 RPUSH while blocked", pusher.cmd("RPUSH", k, "foo"), 1)
    check("ec3 BLPOP unblocks", waiter.read(), [k, "foo"])
    # FIFO: the client that blocked first is served first
    k2 = rand()
    first, second = Client(), Client()
    first.send("BLPOP", k2, 0)
    time.sleep(0.1)
    second.send("BLPOP", k2, 0)
    time.sleep(0.2)
    pusher.cmd("RPUSH", k2, "x")
    check("ec3 first waiter served", first.read(), [k2, "x"])
    second.sock.settimeout(0.5)
    try:
        got = second.read()
    except (socket.timeout, TimeoutError):
        got = "still blocked"
    check("ec3 second waiter still blocked", got, "still blocked")


def xj7(_c):
    k = rand()
    waiter = Client()
    t0 = time.monotonic()
    got = waiter.cmd("BLPOP", k, "0.1")
    elapsed = time.monotonic() - t0
    check("xj7 BLPOP 0.1 times out with null array", got, None)
    check("xj7 timeout honoured (0.1-1.0 s)", 0.08 <= elapsed < 1.0, True)
    k2 = rand()
    waiter.send("BLPOP", k2, "2")
    time.sleep(0.2)
    Client().cmd("RPUSH", k2, "foo")
    check("xj7 push before timeout", waiter.read(), [k2, "foo"])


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
        print(f"SUMMARY independent lists (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
              f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
              f"python {sys.version.split()[0]}, {os.uname().sysname})")
        return 0 if ok else 1
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
