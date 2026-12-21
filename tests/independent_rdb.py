"""Independent checks for the CodeCrafters Redis *RDB persistence* extension (stages ZG5 to SM4).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only. Builds its own RDB files; uses port 6390.

Usage: python3 tests/independent_rdb.py <path-to-server-dir> [last_stage_slug]
"""

import os
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_replication import Conn  # noqa: E402

ORDER = ["zg5", "jz6", "gc6", "jw4", "dq3", "sm4"]
RESULTS = []


def check(name, got, want):
    ok = got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r} want {want!r}")


def s(text):
    data = text.encode()
    return bytes([len(data)]) + data


def rdb(entries):
    """entries: list of (key, value, expiry_ms or None)."""
    out = b"REDIS0011" + b"\xfa" + s("redis-ver") + s("7.2.0") + b"\xfe\x00"
    out += b"\xfb" + bytes([len(entries), sum(1 for e in entries if e[2] is not None)])
    for key, value, exp in entries:
        if exp is not None:
            out += b"\xfc" + struct.pack("<Q", exp)
        out += b"\x00" + s(key) + s(value)
    return out + b"\xff" + b"\x00" * 8


def serve(server_dir, directory, name):
    proc = subprocess.Popen([sys.executable, "-m", "app.main", "--port", "6390", "--dir", directory,
                             "--dbfilename", name], cwd=server_dir,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc, Conn.to(6390)


def stop(proc):
    proc.terminate()
    proc.wait(timeout=5)


def main():
    server_dir = sys.argv[1]
    last = sys.argv[2] if len(sys.argv) > 2 else ORDER[-1]
    stages = ORDER[: ORDER.index(last) + 1]
    tmp = tempfile.mkdtemp(prefix="rdb-check-")
    try:
        proc, c = serve(server_dir, tmp, "missing.rdb")
        check("zg5 CONFIG GET dir", c.cmd("CONFIG", "GET", "dir"), ["dir", tmp])
        check("zg5 CONFIG GET dbfilename", c.cmd("CONFIG", "GET", "dbfilename"), ["dbfilename", "missing.rdb"])
        if "jz6" in stages:
            check("jz6 missing file means empty", c.cmd("KEYS", "*"), [])
        stop(proc)
        if "jz6" in stages:
            open(os.path.join(tmp, "one.rdb"), "wb").write(rdb([("foo", "bar", None)]))
            proc, c = serve(server_dir, tmp, "one.rdb")
            check("jz6 KEYS * one key", c.cmd("KEYS", "*"), ["foo"])
            if "gc6" in stages:
                check("gc6 GET value", c.cmd("GET", "foo"), "bar")
            stop(proc)
        if "jw4" in stages:
            open(os.path.join(tmp, "many.rdb"), "wb").write(
                rdb([("apple", "red", None), ("banana", "yellow", None), ("grape", "purple", None)]))
            proc, c = serve(server_dir, tmp, "many.rdb")
            check("jw4 KEYS * several keys", sorted(c.cmd("KEYS", "*")), ["apple", "banana", "grape"])
            if "dq3" in stages:
                check("dq3 GET each value", [c.cmd("GET", k) for k in ("apple", "banana", "grape")],
                      ["red", "yellow", "purple"])
            stop(proc)
        if "sm4" in stages:
            # margins of an hour: the WSL wall clock was seen to jump back about a minute during runs
            now = int(time.time() * 1000)
            open(os.path.join(tmp, "exp.rdb"), "wb").write(
                rdb([("old", "gone", now - 3_600_000), ("future", "here", now + 3_600_000), ("plain", "kept", None)]))
            proc, c = serve(server_dir, tmp, "exp.rdb")
            check("sm4 expired key is null", c.cmd("GET", "old"), None)
            check("sm4 future key readable", c.cmd("GET", "future"), "here")
            check("sm4 key without expiry", c.cmd("GET", "plain"), "kept")
            stop(proc)
    except Exception as exc:  # report, never hide
        RESULTS.append(False)
        print(f"FAIL  {type(exc).__name__}: {exc}")
    ok = all(RESULTS)
    print(f"SUMMARY independent rdb (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
          f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
          f"python {sys.version.split()[0]}, {os.uname().sysname})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
