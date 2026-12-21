"""Independent stage checks for the CodeCrafters Redis challenge (stages 1-7).

INDEPENDENT tests written by the agent from the published stage instructions.
They are NOT CodeCrafters-validated: the official verdict is the CodeCrafters
tester output in ../logs/. Standard library only.

Usage: python3 tests/independent_stages.py <path-to-codecrafters-checkout> [max_stage]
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


def rand(n=8):
    return "".join(random.choices(string.ascii_lowercase, k=n))


def resp_cmd(*parts):
    out = f"*{len(parts)}\r\n"
    for p in parts:
        out += f"${len(p.encode())}\r\n{p}\r\n"
    return out.encode()


def connect():
    s = socket.create_connection((HOST, PORT), timeout=2)
    return s


def recv_reply(s):
    """Read exactly one RESP reply (simple string, error, null or bulk string)."""
    buf = b""
    while b"\r\n" not in buf:
        chunk = s.recv(1024)
        if not chunk:
            break
        buf += chunk
    if buf.startswith(b"$") and not buf.startswith(b"$-1"):
        length = int(buf[1:buf.index(b"\r\n")])
        need = buf.index(b"\r\n") + 2 + length + 2
        while len(buf) < need:
            buf += s.recv(1024)
    return buf


def check(name, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r} want {want!r}")
    return ok


FIRST = {}  # stages 1-3 share one connection: early servers accept only one client


def first():
    if "s" not in FIRST:
        FIRST["s"] = connect()
    return FIRST["s"]


def stage1():
    first()
    print("PASS  stage1 bind: connected to port 6379")
    return True


def stage2():
    s = first()
    s.sendall(resp_cmd("PING"))
    return check("stage2 PING", recv_reply(s), b"+PONG\r\n")


def stage3():
    s = first()
    ok = True
    for i in range(3):
        s.sendall(resp_cmd("PING"))
        ok &= check(f"stage3 PING #{i + 1} same connection", recv_reply(s), b"+PONG\r\n")
    return ok


def stage4():
    results = []
    a, b = connect(), connect()
    # interleave two connections: a server stuck on one client fails this
    b.sendall(resp_cmd("PING"))
    results.append(check("stage4 client B", recv_reply(b), b"+PONG\r\n"))
    a.sendall(resp_cmd("PING"))
    results.append(check("stage4 client A", recv_reply(a), b"+PONG\r\n"))

    def worker():
        c = connect()
        c.sendall(resp_cmd("PING"))
        results.append(recv_reply(c) == b"+PONG\r\n")

    ts = [threading.Thread(target=worker) for _ in range(5)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    print(f"{'PASS' if all(results) else 'FAIL'}  stage4 5 concurrent clients")
    return all(results)


def stage5():
    s = connect()
    word = rand()
    s.sendall(resp_cmd("ECHO", word))
    ok = check("stage5 ECHO", recv_reply(s), f"${len(word)}\r\n{word}\r\n".encode())
    s.sendall(resp_cmd("eChO", "hey"))
    return ok & check("stage5 ECHO case-insensitive", recv_reply(s), b"$3\r\nhey\r\n")


def stage6():
    s = connect()
    k, v = rand(), rand()
    ok = check("stage6 SET", (s.sendall(resp_cmd("SET", k, v)), recv_reply(s))[1], b"+OK\r\n")
    ok &= check("stage6 GET", (s.sendall(resp_cmd("GET", k)), recv_reply(s))[1], f"${len(v)}\r\n{v}\r\n".encode())
    ok &= check("stage6 GET missing", (s.sendall(resp_cmd("GET", rand())), recv_reply(s))[1], b"$-1\r\n")
    return ok


def stage7():
    s = connect()
    k, v = rand(), rand()
    ok = check("stage7 SET PX 100", (s.sendall(resp_cmd("SET", k, v, "px", "100")), recv_reply(s))[1], b"+OK\r\n")
    ok &= check("stage7 GET before expiry", (s.sendall(resp_cmd("GET", k)), recv_reply(s))[1], f"${len(v)}\r\n{v}\r\n".encode())
    time.sleep(0.2)
    ok &= check("stage7 GET after expiry", (s.sendall(resp_cmd("GET", k)), recv_reply(s))[1], b"$-1\r\n")
    k2 = rand()
    s.sendall(resp_cmd("SET", k2, "x", "EX", "10"))
    recv_reply(s)
    ok &= check("stage7 SET EX 10 still present", (s.sendall(resp_cmd("GET", k2)), recv_reply(s))[1], b"$1\r\nx\r\n")
    return ok


STAGES = [stage1, stage2, stage3, stage4, stage5, stage6, stage7]


def main():
    checkout = sys.argv[1]
    max_stage = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    proc = subprocess.Popen([sys.executable, "-m", "app.main"], cwd=checkout,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)  # no probe: a probe would consume single-accept servers (stages 1-3)
        passed = 0
        for i, fn in enumerate(STAGES[:max_stage], start=1):
            try:
                ok = fn()
            except Exception as exc:  # report, never hide
                print(f"FAIL  stage{i}: {type(exc).__name__}: {exc}")
                ok = False
            passed += ok
        print(f"SUMMARY independent (not CodeCrafters-validated): {passed}/{max_stage} stages passed "
              f"(python {sys.version.split()[0]}, {os.uname().sysname})")
        return 0 if passed == max_stage else 1
    finally:
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
