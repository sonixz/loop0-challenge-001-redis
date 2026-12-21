"""Shared runner for the independent extension harnesses (INDEPENDENT, NOT CodeCrafters-validated)."""

import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from independent_replication import Conn  # noqa: E402,F401

RESULTS = []


def check(name, got, want):
    ok = want(got) if callable(want) else got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r}" + ("" if callable(want) else f" want {want!r}"))


def run(label, order, stages_by_slug, argv):
    """Start the server on port 6390 and run each stage function up to argv[2] (default: all)."""
    server_dir = argv[1]
    last = argv[2] if len(argv) > 2 else order[-1]
    stages = order[: order.index(last) + 1]
    proc = subprocess.Popen([sys.executable, "-m", "app.main", "--port", "6390"], cwd=server_dir,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.3)
        for slug in stages:
            try:
                stages_by_slug[slug]()
            except Exception as exc:  # report, never hide
                RESULTS.append(False)
                print(f"FAIL  {slug}: {type(exc).__name__}: {exc}")
    finally:
        proc.terminate()
        proc.wait(timeout=5)
    ok = all(RESULTS)
    print(f"SUMMARY independent {label} (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
          f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
          f"python {sys.version.split()[0]}, {os.uname().sysname})")
    return 0 if ok else 1
