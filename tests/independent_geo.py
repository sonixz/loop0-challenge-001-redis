"""Independent checks for the *Geospatial* extension (ZT4 to RM9). NOT CodeCrafters-validated.

Expected numbers come from the published stage instructions.
Usage: python3 tests/independent_geo.py <path-to-server-dir> [last_stage_slug]
"""
import sys
from harness import Conn, check, run

ORDER = ["zt4", "ck3", "tn5", "cr3", "xg4", "hb5", "ek6", "rm9"]


def c():
    return Conn.to(6390)


def close(a, b, places=6):
    return abs(float(a) - float(b)) < 10 ** -places


def zt4():
    check("zt4 GEOADD", c().cmd("GEOADD", "g1", "11.5030378", "48.164271", "Munich"), 1)


def ck3():
    x = c()
    check("ck3 bad latitude", x.cmd("GEOADD", "g2", "180", "90", "t1"), lambda g: g.startswith("-ERR") and "latitude" in g)
    check("ck3 bad longitude", x.cmd("GEOADD", "g2", "181", "0.3", "t2"), lambda g: g.startswith("-ERR") and "longitude" in g)
    check("ck3 limits are valid", x.cmd("GEOADD", "g2", "-180", "85.05112878", "edge"), 1)


def tn5():
    x = c()
    x.cmd("GEOADD", "g3", "2.2944692", "48.8584625", "Paris")
    check("tn5 stored in sorted set", x.cmd("ZRANGE", "g3", 0, -1), ["Paris"])


def cr3():
    x = c()
    x.cmd("GEOADD", "g4", "2.2944692", "48.8584625", "Paris")
    check("cr3 score", x.cmd("ZSCORE", "g4", "Paris"), "3663832614298053")


def xg4():
    x = c()
    x.cmd("GEOADD", "g5", "-0.0884948", "51.506479", "London")
    got = x.cmd("GEOPOS", "g5", "London", "missing")
    check("xg4 GEOPOS London", close(got[0][0], -0.08849412202835083) and close(got[0][1], 51.50647814139934), True)
    check("xg4 GEOPOS missing member", got[1], None)
    check("xg4 GEOPOS missing key", x.cmd("GEOPOS", "nokey", "a", "b"), [None, None])


def hb5():
    x = c()
    x.cmd("ZADD", "g6", "3663832614298053", "Foo")
    lon, lat = x.cmd("GEOPOS", "g6", "Foo")[0]
    check("hb5 decode", close(lon, 2.294471561908722) and close(lat, 48.85846255040141), True)


def ek6():
    x = c()
    x.cmd("GEOADD", "g7", "11.5030378", "48.164271", "Munich")
    x.cmd("GEOADD", "g7", "2.2944692", "48.8584625", "Paris")
    check("ek6 GEODIST", x.cmd("GEODIST", "g7", "Munich", "Paris"), "682477.7582")


def rm9():
    x = c()
    for lon, lat, m in (("11.5030378", "48.164271", "Munich"), ("2.2944692", "48.8584625", "Paris"),
                        ("-0.0884948", "51.506479", "London")):
        x.cmd("GEOADD", "g8", lon, lat, m)
    check("rm9 100 km", x.cmd("GEOSEARCH", "g8", "FROMLONLAT", 2, 48, "BYRADIUS", 100000, "m"), ["Paris"])
    check("rm9 500 km", sorted(x.cmd("GEOSEARCH", "g8", "FROMLONLAT", 2, 48, "BYRADIUS", 500000, "m")), ["London", "Paris"])
    check("rm9 300 km", x.cmd("GEOSEARCH", "g8", "FROMLONLAT", 11, 50, "BYRADIUS", 300000, "m"), ["Munich"])


if __name__ == "__main__":
    sys.exit(run("geospatial", ORDER, globals(), sys.argv))
