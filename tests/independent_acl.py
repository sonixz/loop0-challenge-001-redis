"""Independent checks for the *Authentication* extension (JN4 to WS7). NOT CodeCrafters-validated.

Each stage restarts nothing, so the checks run in an order that keeps state meaningful.
Usage: python3 tests/independent_acl.py <path-to-server-dir> [last_stage_slug]
"""
import hashlib
import sys
from harness import Conn, check, run

ORDER = ["jn4", "gx8", "ql6", "pl7", "uv9", "hz3", "nm2", "ws7"]
HASH = hashlib.sha256(b"mypassword").hexdigest()
FIRST = []


def c():
    return Conn.to(6390)


def jn4():
    FIRST.append(c())
    check("jn4 ACL WHOAMI", FIRST[0].cmd("ACL", "WHOAMI"), "default")


def gx8():
    check("gx8 ACL GETUSER starts with flags", c().cmd("ACL", "GETUSER", "default")[0], "flags")


def ql6():
    check("ql6 nopass flag", c().cmd("ACL", "GETUSER", "default")[1], ["nopass"])


def pl7():
    check("pl7 passwords empty", c().cmd("ACL", "GETUSER", "default"), ["flags", ["nopass"], "passwords", []])


def uv9():
    x = FIRST[0]
    check("uv9 SETUSER", x.cmd("ACL", "SETUSER", "default", ">mypassword"), "+OK")
    check("uv9 GETUSER after", x.cmd("ACL", "GETUSER", "default"), ["flags", [], "passwords", [HASH]])


def hz3():
    x = FIRST[0]
    check("hz3 wrong password", x.cmd("AUTH", "default", "wrong"), lambda g: g.startswith("-WRONGPASS"))
    check("hz3 right password", x.cmd("AUTH", "default", "mypassword"), "+OK")


def nm2():
    check("nm2 first client still logged in", FIRST[0].cmd("ACL", "WHOAMI"), "default")
    check("nm2 new client gets NOAUTH", c().cmd("ACL", "WHOAMI"), lambda g: g.startswith("-NOAUTH"))


def ws7():
    x = c()
    check("ws7 NOAUTH before AUTH", x.cmd("GET", "k"), lambda g: g.startswith("-NOAUTH"))
    check("ws7 AUTH", x.cmd("AUTH", "default", "mypassword"), "+OK")
    check("ws7 WHOAMI after AUTH", x.cmd("ACL", "WHOAMI"), "default")


if __name__ == "__main__":
    sys.exit(run("authentication", ORDER, globals(), sys.argv))
