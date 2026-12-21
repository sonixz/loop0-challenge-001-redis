"""Independent checks for the CodeCrafters Redis *Replication* extension (stages BW1 to NA2).

INDEPENDENT tests written by the agent from the published stage instructions; NOT
CodeCrafters-validated. Standard library only. Uses ports 6390-6399, never 6379.

Usage: python3 tests/independent_replication.py <path-to-server-dir> [last_stage_slug]
"""

import os
from base64 import b64decode
import re
import socket
import subprocess
import sys
import time

ORDER = ["bw1", "ye5", "hc6", "xc1", "gl7", "eh4", "ju6", "fj0", "vm3", "cf8", "zn8", "hd5",
         "yg4", "xv6", "yd3", "my8", "tu8", "na2"]
RESULTS = []
PROCS = []


def check(name, got, want):
    ok = want(got) if callable(want) else got == want
    RESULTS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got!r}" + ("" if callable(want) else f" want {want!r}"))


def enc(*parts):
    out = b"*%d\r\n" % len(parts)
    for p in parts:
        p = p if isinstance(p, bytes) else str(p).encode()
        out += b"$%d\r\n%s\r\n" % (len(p), p)
    return out


class Conn:
    """Raw RESP connection with a byte buffer (works for both client and replica roles)."""

    def __init__(self, sock):
        self.sock, self.buf = sock, b""
        self.sock.settimeout(3)

    @classmethod
    def to(cls, port):
        for _ in range(50):
            try:
                return cls(socket.create_connection(("localhost", port), timeout=3))
            except OSError:
                time.sleep(0.05)
        raise ConnectionError(f"nothing listening on {port}")

    def fill(self):
        data = self.sock.recv(65536)
        if not data:
            raise ConnectionError("closed")
        self.buf += data

    def line(self):
        while b"\r\n" not in self.buf:
            self.fill()
        line, self.buf = self.buf.split(b"\r\n", 1)
        return line

    def exact(self, n):
        while len(self.buf) < n:
            self.fill()
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def value(self):
        line = self.line()
        kind, body = line[:1], line[1:]
        if kind in b"+-":
            return line.decode()
        if kind == b":":
            return int(body)
        if kind == b"$":
            n = int(body)
            return None if n < 0 else self.exact(n + 2)[:-2].decode()
        if kind == b"*":
            n = int(body)
            return None if n < 0 else [self.value() for _ in range(n)]
        raise ValueError(line)

    def cmd(self, *parts):
        self.sock.sendall(enc(*parts))
        return self.value()


def start(server_dir, *flags):
    proc = subprocess.Popen([sys.executable, "-m", "app.main", *map(str, flags)], cwd=server_dir,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    PROCS.append(proc)
    return proc


def stop_all():
    while PROCS:
        p = PROCS.pop()
        p.terminate()
        p.wait(timeout=5)


def as_replica(port):
    """Handshake with the server as a replica; returns the connection after the RDB file."""
    r = Conn.to(port)
    r.cmd("PING")
    r.cmd("REPLCONF", "listening-port", 6399)
    r.cmd("REPLCONF", "capa", "psync2")
    full = r.cmd("PSYNC", "?", "-1")
    header = r.line()
    rdb = r.exact(int(header[1:]))
    return r, full, rdb


def fake_master(port):
    s = socket.create_server(("localhost", port), reuse_port=True)
    s.settimeout(5)
    return s


def handshake_from(server_sock):
    """Accept the replica and record what it sends, answering like a master."""
    conn, _ = server_sock.accept()
    m = Conn(conn)
    seen = []
    for reply in (b"+PONG\r\n", b"+OK\r\n", b"+OK\r\n"):
        seen.append(m.value())
        conn.sendall(reply)
    seen.append(m.value())
    rdb = b64decode("UkVESVMwMDEx+glyZWRpcy12ZXIFNy4yLjD6CnJlZGlzLWJpdHPAQPoFY3RpbWXCbQi8ZfoIdXNlZC1tZW3CsMQQAPoI"
                    "YW9mLWJhc2XAAP/wbjv+wP9aog==")
    conn.sendall(b"+FULLRESYNC " + b"a" * 40 + b" 0\r\n$%d\r\n" % len(rdb) + rdb)
    return m, seen


def run(server_dir, stages):
    if "bw1" in stages:
        start(server_dir, "--port", 6391)
        c = Conn.to(6391)
        check("bw1 listens on --port", c.cmd("PING"), "+PONG")
        stop_all()
    if any(s in stages for s in ("ye5", "xc1")):
        start(server_dir, "--port", 6392)
        info = Conn.to(6392).cmd("INFO", "replication")
        check("ye5 role:master", "role:master" in info, True)
        if "xc1" in stages:
            check("xc1 master_replid 40 alphanumerics", bool(re.search(r"master_replid:[0-9a-zA-Z]{40}\b", info)), True)
            check("xc1 master_repl_offset:0", "master_repl_offset:0" in info, True)
        stop_all()
    if "gl7" in stages:
        master = fake_master(6393)
        start(server_dir, "--port", 6394, "--replicaof", "localhost 6393")
        m, seen = handshake_from(master)
        if "hc6" in stages:
            check("hc6 role:slave", "role:slave" in Conn.to(6394).cmd("INFO", "replication"), True)
        check("gl7 PING", seen[0], ["PING"])
        if "eh4" in stages:
            check("eh4 REPLCONF listening-port", seen[1], ["REPLCONF", "listening-port", "6394"])
            check("eh4 REPLCONF capa psync2", seen[2], ["REPLCONF", "capa", "psync2"])
        if "ju6" in stages:
            check("ju6 PSYNC ? -1", seen[3], ["PSYNC", "?", "-1"])
        if "yg4" in stages:
            # several commands in one TCP segment
            m.sock.sendall(enc("SET", "foo", 1) + enc("SET", "bar", 2) + enc("SET", "baz", 3))
            time.sleep(0.3)
            client = Conn.to(6394)
            check("yg4 replica applied SET foo", client.cmd("GET", "foo"), "1")
            check("yg4 replica applied SET baz", client.cmd("GET", "baz"), "3")
            check("yg4 replica sent no replies", m.buf, b"")
        stop_all()
        master.close()
    if "xv6" in stages:
        master = fake_master(6395)
        start(server_dir, "--port", 6396, "--replicaof", "localhost 6395")
        m, _ = handshake_from(master)
        check("xv6 GETACK -> ACK 0", m.cmd("REPLCONF", "GETACK", "*"), ["REPLCONF", "ACK", "0"])
        if "yd3" in stages:
            m.sock.sendall(enc("PING"))
            check("yd3 ACK 51 after PING", m.cmd("REPLCONF", "GETACK", "*"), ["REPLCONF", "ACK", "51"])
            m.sock.sendall(enc("SET", "foo", 1) + enc("SET", "bar", 2))
            check("yd3 ACK 146 after two SETs", m.cmd("REPLCONF", "GETACK", "*"), ["REPLCONF", "ACK", "146"])
        stop_all()
        master.close()
    if "fj0" in stages:
        start(server_dir, "--port", 6397)
        r = Conn.to(6397)
        check("fj0 PING", r.cmd("PING"), "+PONG")
        check("fj0 REPLCONF listening-port", r.cmd("REPLCONF", "listening-port", 6399), "+OK")
        check("fj0 REPLCONF capa", r.cmd("REPLCONF", "capa", "eof", "capa", "psync2"), "+OK")
        if "vm3" in stages:
            full = r.cmd("PSYNC", "?", "-1")
            check("vm3 FULLRESYNC <40-char id> 0", bool(re.fullmatch(r"\+FULLRESYNC [0-9a-zA-Z]{40} 0", full)), True)
            if "cf8" in stages:
                header = r.line()
                rdb = r.exact(int(header[1:]))
                check("cf8 RDB starts with REDIS and ends with EOF+checksum", rdb[:5] == b"REDIS" and rdb[-9] == 0xFF, True)
        stop_all()
    if "zn8" in stages:
        start(server_dir, "--port", 6398)
        replicas = [as_replica(6398)[0] for _ in range(3 if "hd5" in stages else 1)]
        client = Conn.to(6398)
        for k, v in (("foo", 1), ("bar", 2), ("baz", 3)):
            client.cmd("SET", k, v)
        for i, r in enumerate(replicas):
            got = [r.value() for _ in range(3)]
            check(f"zn8/hd5 replica {i + 1} got SETs in order", got,
                  [["SET", "foo", "1"], ["SET", "bar", "2"], ["SET", "baz", "3"]])
        stop_all()
    if "my8" in stages:
        start(server_dir, "--port", 6390)
        t0 = time.monotonic()
        check("my8 WAIT 0 60000 with no replicas", Conn.to(6390).cmd("WAIT", 0, 60000), 0)
        check("my8 returns immediately", time.monotonic() - t0 < 1, True)
        stop_all()
    if "tu8" in stages:
        start(server_dir, "--port", 6390)
        replicas = [as_replica(6390)[0] for _ in range(4)]
        client = Conn.to(6390)
        check("tu8 WAIT 3 500 -> 4", client.cmd("WAIT", 3, 500), 4)
        check("tu8 WAIT 9 500 -> 4", client.cmd("WAIT", 9, 500), 4)
        if "na2" in stages:
            client.cmd("SET", "foo", 123)
            for r in replicas:
                r.value()  # SET
            # two replicas answer GETACK, two stay silent
            client.sock.sendall(enc("WAIT", 2, 500))
            time.sleep(0.1)
            for r in replicas:
                getack = r.value()
                assert getack == ["REPLCONF", "GETACK", "*"], getack
            for r in replicas[:2]:
                r.sock.sendall(enc("REPLCONF", "ACK", len(enc("SET", "foo", 123))))
            t0 = time.monotonic()
            got = client.value()
            check("na2 WAIT 2 500 -> 2 acknowledged", got, 2)
            check("na2 returned before the timeout", time.monotonic() - t0 < 0.45, True)
            client.cmd("SET", "bar", 456)
            t0 = time.monotonic()
            got = client.cmd("WAIT", 3, 300)
            check("na2 WAIT 3 300 with no acks -> 0 after timeout", got, 0)
            check("na2 waited about 300 ms", 0.25 <= time.monotonic() - t0 < 1.0, True)
        stop_all()


def main():
    server_dir = sys.argv[1]
    last = sys.argv[2] if len(sys.argv) > 2 else ORDER[-1]
    stages = ORDER[: ORDER.index(last) + 1]
    try:
        run(server_dir, stages)
    except Exception as exc:  # report, never hide
        RESULTS.append(False)
        print(f"FAIL  {type(exc).__name__}: {exc}")
    finally:
        stop_all()
    ok = all(RESULTS)
    print(f"SUMMARY independent replication (not CodeCrafters-validated): stages {stages[0]}..{stages[-1]} "
          f"{'all passed' if ok else 'FAILED'} ({sum(RESULTS)}/{len(RESULTS)} checks, "
          f"python {sys.version.split()[0]}, {os.uname().sysname})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
