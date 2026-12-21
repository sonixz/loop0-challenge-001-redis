"""Independent checks for the CodeCrafters Redis *AOF persistence* extension (stages UJ3 to KN2).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only. Uses port 6390 and temporary directories.

Usage: python3 tests/independent_aof.py <path-to-server-dir> [last_stage_slug]
"""

import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_replication import Conn, enc  # noqa: E402

ORDER = ["uj3", "vd9", "fm0", "dw4", "pb9", "dc8", "fi1", "ep6", "xz2", "kn2"]
RESULTS = []


def check(name, got, want):
    ok = got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r} want {want!r}")


def serve(server_dir, *flags, cwd=None):
    proc = subprocess.Popen([sys.executable, os.path.join(os.path.abspath(server_dir), "app", "main.py"),
                             "--port", "6390", *flags], cwd=cwd or server_dir,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc, Conn.to(6390)


def stop(proc):
    proc.terminate()
    proc.wait(timeout=5)


def conf(c, name):
    return c.cmd("CONFIG", "GET", name)


def main():
    server_dir = sys.argv[1]
    last = sys.argv[2] if len(sys.argv) > 2 else ORDER[-1]
    stages = ORDER[: ORDER.index(last) + 1]
    try:
        cwd = tempfile.mkdtemp(prefix="aof-cwd-")
        proc, c = serve(server_dir, cwd=cwd)
        check("uj3 dir defaults to the working directory", conf(c, "dir"), ["dir", os.path.realpath(cwd)])
        check("uj3 defaults", [conf(c, n)[1] for n in ("appendonly", "appenddirname", "appendfilename", "appendfsync")],
              ["no", "appendonlydir", "appendonly.aof", "everysec"])
        check("uj3 no directory without appendonly", os.path.exists(os.path.join(cwd, "appendonlydir")), False)
        stop(proc)
        d = tempfile.mkdtemp(prefix="aof-")
        flags = ["--dir", d, "--appendonly", "yes", "--appenddirname", "adir", "--appendfilename", "log.aof",
                 "--appendfsync", "always"]
        proc, c = serve(server_dir, *flags)
        if "vd9" in stages:
            check("vd9 values from flags", [conf(c, n)[1] for n in ("dir", "appendonly", "appenddirname", "appendfilename", "appendfsync")],
                  [d, "yes", "adir", "log.aof", "always"])
        folder = os.path.join(d, "adir")
        if "fm0" in stages:
            check("fm0 directory created", os.path.isdir(folder), True)
        if "dw4" in stages:
            check("dw4 empty incr file", open(os.path.join(folder, "log.aof.1.incr.aof"), "rb").read(), b"")
        if "pb9" in stages:
            check("pb9 manifest", open(os.path.join(folder, "log.aof.manifest")).read(), "file log.aof.1.incr.aof seq 1 type i\n")
        stop(proc)
        if "dc8" in stages:
            d2 = tempfile.mkdtemp(prefix="aof-")
            folder = os.path.join(d2, "adir")
            os.makedirs(folder)
            open(os.path.join(folder, "log.aof.manifest"), "w").write("file random.1.incr.aof seq 1 type i\n")
            open(os.path.join(folder, "random.1.incr.aof"), "wb").close()
            proc, c = serve(server_dir, "--dir", d2, "--appendonly", "yes", "--appenddirname", "adir",
                            "--appendfilename", "log.aof", "--appendfsync", "always")
            c.cmd("SET", "foo", "100")
            target = os.path.join(folder, "random.1.incr.aof")
            check("dc8 SET written to the file named in the manifest", open(target, "rb").read(), enc("SET", "foo", "100"))
            if "fi1" in stages:
                c.cmd("SET", "bar", "200")
                for cmd in (("GET", "foo"), ("PING",), ("ECHO", "hi"), ("CONFIG", "GET", "dir")):
                    c.cmd(*cmd)
                c.cmd("SET", "baz", "300")
                check("fi1/ep6 only writes, in order", open(target, "rb").read(),
                      enc("SET", "foo", "100") + enc("SET", "bar", "200") + enc("SET", "baz", "300"))
            stop(proc)
            if "xz2" in stages:
                proc, c = serve(server_dir, "--dir", d2, "--appendonly", "yes", "--appenddirname", "adir",
                                "--appendfilename", "log.aof")
                check("xz2/kn2 replayed after restart", [c.cmd("GET", k) for k in ("foo", "bar", "baz")],
                      ["100", "200", "300"] if "fi1" in stages else ["100", None, None])
                stop(proc)
    except Exception as exc:  # report, never hide
        RESULTS.append(False)
        print(f"FAIL  {type(exc).__name__}: {exc}")
    ok = all(RESULTS)
    print(f"SUMMARY independent aof (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
          f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
          f"python {sys.version.split()[0]}, {os.uname().sysname})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
