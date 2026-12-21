import base64
import hashlib
import math
import os
import random
import socket
import string
import struct
import sys
import collections
import threading
import time


def parse_command(buf):
    """Parse one RESP array of bulk strings from buf.

    Returns (args, rest) or (None, buf) if buf holds no complete command yet.
    """
    if not buf.startswith(b"*"):
        # inline command (e.g. "PING\r\n" typed in telnet)
        if b"\r\n" not in buf:
            return None, buf
        line, rest = buf.split(b"\r\n", 1)
        return line.split(), rest
    end = buf.find(b"\r\n")
    if end == -1:
        return None, buf
    count = int(buf[1:end])
    pos = end + 2
    args = []
    for _ in range(count):
        end = buf.find(b"\r\n", pos)
        if end == -1 or buf[pos:pos + 1] != b"$":
            return None, buf
        length = int(buf[pos + 1:end])
        start = end + 2
        if len(buf) < start + length + 2:
            return None, buf
        args.append(buf[start:start + length])
        pos = start + length + 2
    return args, buf[pos:]


VERSIONS = {}  # key -> write counter, read by WATCH; guarded by STORE_LOCK


def touch(key):
    """Record a write to key, so transactions watching it abort. Caller holds the lock."""
    VERSIONS[key] = VERSIONS.get(key, 0) + 1


class Store(dict):
    """The keyspace; every assignment or deletion counts as a write for WATCH."""

    def __setitem__(self, key, value):
        touch(key)
        super().__setitem__(key, value)

    def __delitem__(self, key):
        touch(key)
        super().__delitem__(key)

    def pop(self, key, *default):
        if key in self:
            touch(key)
        return super().pop(key, *default)


STORE = Store()  # key -> (value, expires_at monotonic seconds or None)
STORE_LOCK = threading.RLock()  # re-entrant: EXEC runs queued commands while holding it


def bulk(value):
    if value is None:
        return b"$-1\r\n"
    return b"$" + str(len(value)).encode() + b"\r\n" + value + b"\r\n"


NOT_INTEGER = b"-ERR value is not an integer or out of range\r\n"
WRONGTYPE = b"-WRONGTYPE Operation against a key holding the wrong kind of value\r\n"


WAITERS = {}  # key -> deque of Waiter, oldest first (BLPOP); guarded by STORE_LOCK


class Waiter:
    def __init__(self):
        self.event = threading.Event()
        self.value = None


def serve_waiters(key, items):
    """Hand elements to clients blocked in BLPOP, oldest first. Caller holds the lock."""
    queue = WAITERS.get(key)
    while queue and items:
        waiter = queue.popleft()
        waiter.value = items.pop(0)
        waiter.event.set()
        touch(key)
    if queue is not None and not queue:
        del WAITERS[key]
    if not items:
        STORE.pop(key, None)


def array(items):
    if items is None:
        return b"*-1\r\n"
    return b"*" + str(len(items)).encode() + b"\r\n" + b"".join(bulk(i) for i in items)


def list_at(key):
    """The list stored at key, [] if absent, or None if the key holds another type. Caller holds the lock."""
    entry = STORE.get(key)
    if entry is None:
        return []
    return entry[0] if isinstance(entry[0], list) else None  # strings and streams are the wrong type


def lrange(items, start, stop):
    n = len(items)
    if start < 0:
        start = max(n + start, 0)  # out-of-range negative start clamps to 0
    if stop < 0:
        stop = n + stop
    if start >= n or start > stop:
        return []
    return items[start:min(stop, n - 1) + 1]


def integer(n):
    return b":" + str(n).encode() + b"\r\n"


class Stream:
    """A Redis stream: entries in ID order, each ((ms, seq), [field, value, ...])."""

    def __init__(self):
        self.entries = []

    def last_id(self):
        return self.entries[-1][0] if self.entries else (0, 0)


STREAM_WAITERS = {}  # key -> set of threading.Event for clients blocked in XREAD; guarded by STORE_LOCK

XADD_SMALLER = b"-ERR The ID specified in XADD is equal or smaller than the target stream top item\r\n"
XADD_ZERO = b"-ERR The ID specified in XADD must be greater than 0-0\r\n"


def resp(value):
    """Encode nested lists of bytes as RESP arrays of bulk strings; None is a null array."""
    if value is None:
        return b"*-1\r\n"
    if isinstance(value, list):
        return b"*" + str(len(value)).encode() + b"\r\n" + b"".join(resp(v) for v in value)
    return bulk(value)


def format_id(entry_id):
    return b"%d-%d" % entry_id


def parse_range_id(raw, is_end):
    """XRANGE bound: '-' and '+' are the extremes; a missing sequence means 0 (start) or the maximum (end)."""
    if raw == b"-":
        return (0, 0)
    if raw == b"+":
        return (float("inf"), float("inf"))
    if b"-" in raw:
        ms, seq = raw.split(b"-", 1)
        return (int(ms), int(seq))
    return (int(raw), float("inf") if is_end else 0)


def stream_at(key):
    """The stream at key, None if absent, or False if the key holds another type. Caller holds the lock."""
    entry = STORE.get(key)
    if entry is None:
        return None
    return entry[0] if isinstance(entry[0], Stream) else False


def type_of(key):
    """Caller holds the lock."""
    entry = STORE.get(key)
    if entry is None:
        return b"none"
    value, expires_at = entry
    if expires_at is not None and time.monotonic() >= expires_at:
        del STORE[key]
        return b"none"
    if isinstance(value, Stream):
        return b"stream"
    if isinstance(value, SortedSet):
        return b"zset"
    if isinstance(value, list):
        return b"list"
    return b"string"


def xadd(args):
    key, raw_id, fields = args[1], args[2], list(args[3:])
    with STORE_LOCK:
        stream = stream_at(key)
        if stream is False:
            return WRONGTYPE
        last = stream.last_id() if stream else (0, 0)
        if raw_id == b"*":
            ms = int(time.time() * 1000)
            new_id = (ms, last[1] + 1 if last[0] == ms else 0)
        else:
            ms_raw, seq_raw = raw_id.split(b"-", 1)
            ms = int(ms_raw)
            if seq_raw == b"*":
                if stream and last[0] == ms:
                    seq = last[1] + 1
                else:
                    seq = 1 if ms == 0 else 0
            else:
                seq = int(seq_raw)
            new_id = (ms, seq)
        if new_id == (0, 0):
            return XADD_ZERO
        if new_id <= last:
            return XADD_SMALLER
        if stream is None:
            stream = Stream()
            STORE[key] = (stream, None)
        stream.entries.append((new_id, fields))
        touch(key)
        for event in STREAM_WAITERS.pop(key, ()):
            event.set()
        return bulk(format_id(new_id))


def xrange(args):
    start, end = parse_range_id(args[2], False), parse_range_id(args[3], True)
    with STORE_LOCK:
        stream = stream_at(args[1])
        if stream is False:
            return WRONGTYPE
        entries = stream.entries if stream else []
        return resp([[format_id(i), f] for i, f in entries if start <= i <= end])


def xread_now(keys, after):
    """Entries newer than after[n] for each key, streams with no new entries left out. Caller holds the lock."""
    result = []
    for key, last in zip(keys, after):
        stream = stream_at(key)
        new = [[format_id(i), f] for i, f in stream.entries if i > last] if stream else []
        if new:
            result.append([key, new])
    return result


def xread(args):
    block = None
    pos = 1
    while pos < len(args) and args[pos].upper() != b"STREAMS":
        if args[pos].upper() == b"BLOCK":
            block = int(args[pos + 1])
            pos += 2
        else:
            pos += 2  # COUNT and other options are not supported; skip them
    rest = args[pos + 1:]
    half = len(rest) // 2
    keys, raw_ids = rest[:half], rest[half:]
    with STORE_LOCK:
        after = []
        for key, raw in zip(keys, raw_ids):
            if raw == b"$":
                stream = stream_at(key)
                after.append(stream.last_id() if stream else (0, 0))
            else:
                after.append(parse_range_id(raw, False))
        result = xread_now(keys, after)
        if result or block is None:
            return resp(result or None)
    deadline = None if block == 0 else time.monotonic() + block / 1000  # BLOCK 0 waits forever
    while True:
        event = threading.Event()
        with STORE_LOCK:
            result = xread_now(keys, after)
            if result:
                return resp(result)
            for key in keys:
                STREAM_WAITERS.setdefault(key, set()).add(event)
        remaining = None if deadline is None else deadline - time.monotonic()
        if remaining is not None and remaining <= 0:
            woke = False
        else:
            woke = event.wait(remaining)
        with STORE_LOCK:
            for key in keys:
                waiters = STREAM_WAITERS.get(key)
                if waiters is not None:
                    waiters.discard(event)
                    if not waiters:
                        del STREAM_WAITERS[key]
            if not woke:
                result = xread_now(keys, after)
                return resp(result or None)


# ---------------------------------------------------------------- sorted sets

class SortedSet:
    """member -> score; order is (score, member), as in Redis."""

    def __init__(self):
        self.scores = {}

    def ordered(self):
        return sorted(self.scores, key=lambda m: (self.scores[m], m))


def zset_at(key):
    """The sorted set at key, None if absent, or False if the key holds another type. Caller holds the lock."""
    entry = STORE.get(key)
    if entry is None:
        return None
    return entry[0] if isinstance(entry[0], SortedSet) else False


def format_score(score):
    """Shortest round-trip form; integral values without a decimal point (Redis prints 100, not 100.0)."""
    if score == int(score) and abs(score) < 1e17:
        return str(int(score)).encode()
    return repr(score).encode()


def zadd(key, pairs):
    """pairs: [(score, member)]. Returns how many members were new. Caller holds the lock."""
    zset = zset_at(key)
    if zset is False:
        return None
    if zset is None:
        zset = SortedSet()
    added = 0
    for score, member in pairs:
        added += member not in zset.scores
        zset.scores[member] = score
    STORE[key] = (zset, None)
    return added


# ---------------------------------------------------------------- geospatial

GEO_MIN_LAT, GEO_MAX_LAT, GEO_MIN_LON, GEO_MAX_LON = -85.05112878, 85.05112878, -180.0, 180.0
GEO_STEP = 1 << 26
EARTH_RADIUS_M = 6372797.560856  # the value Redis uses
UNITS = {b"m": 1.0, b"km": 1000.0, b"mi": 1609.34, b"ft": 0.3048}


def spread_bits(v):
    v &= 0xFFFFFFFF
    v = (v | (v << 16)) & 0x0000FFFF0000FFFF
    v = (v | (v << 8)) & 0x00FF00FF00FF00FF
    v = (v | (v << 4)) & 0x0F0F0F0F0F0F0F0F
    v = (v | (v << 2)) & 0x3333333333333333
    return (v | (v << 1)) & 0x5555555555555555


def compact_bits(v):
    v &= 0x5555555555555555
    v = (v | (v >> 1)) & 0x3333333333333333
    v = (v | (v >> 2)) & 0x0F0F0F0F0F0F0F0F
    v = (v | (v >> 4)) & 0x00FF00FF00FF00FF
    v = (v | (v >> 8)) & 0x0000FFFF0000FFFF
    return (v | (v >> 16)) & 0x00000000FFFFFFFF


def geo_encode(lon, lat):
    """52-bit geohash score: latitude bits interleaved with longitude bits (longitude in the odd positions)."""
    nlat = int(GEO_STEP * (lat - GEO_MIN_LAT) / (GEO_MAX_LAT - GEO_MIN_LAT))
    nlon = int(GEO_STEP * (lon - GEO_MIN_LON) / (GEO_MAX_LON - GEO_MIN_LON))
    return spread_bits(nlat) | (spread_bits(nlon) << 1)


def geo_decode(score):
    """Centre of the geohash cell: (longitude, latitude)."""
    score = int(score)
    glat, glon = compact_bits(score), compact_bits(score >> 1)
    lat = GEO_MIN_LAT + (GEO_MAX_LAT - GEO_MIN_LAT) * (glat + 0.5) / GEO_STEP
    lon = GEO_MIN_LON + (GEO_MAX_LON - GEO_MIN_LON) * (glon + 0.5) / GEO_STEP
    return lon, lat


def geo_distance(a, b):
    """Haversine distance in metres between two (longitude, latitude) points."""
    lat1, lat2 = math.radians(a[1]), math.radians(b[1])
    u = math.sin((lat2 - lat1) / 2)
    v = math.sin(math.radians(b[0] - a[0]) / 2)
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(u * u + math.cos(lat1) * math.cos(lat2) * v * v))


# ---------------------------------------------------------------- bitmaps

def string_at(key):
    """The string at key as bytes, b"" if absent, or None if the key holds another type. Caller holds the lock."""
    entry = STORE.get(key)
    if entry is None:
        return b""
    value, expires_at = entry
    if expires_at is not None and time.monotonic() >= expires_at:
        del STORE[key]
        return b""
    return value if isinstance(value, bytes) else None


def get_bit(data, offset):
    byte = offset // 8
    return (data[byte] >> (7 - offset % 8)) & 1 if byte < len(data) else 0  # offset 0 is the most significant bit


# ---------------------------------------------------------------- ACL

USERS = {b"default": {"flags": [b"nopass"], "passwords": []}}  # guarded by STORE_LOCK


def acl(session, args):
    sub = args[1].upper()
    if sub == b"WHOAMI":
        return bulk(session.user)
    if sub == b"GETUSER":
        user = USERS.get(args[2])
        if user is None:
            return bulk(None)
        return resp([b"flags", list(user["flags"]), b"passwords", list(user["passwords"])])
    if sub == b"SETUSER":
        with STORE_LOCK:
            user = USERS.setdefault(args[2], {"flags": [], "passwords": []})
            for rule in args[3:]:
                if rule.startswith(b">"):
                    digest = hashlib.sha256(rule[1:]).hexdigest().encode()
                    if digest not in user["passwords"]:
                        user["passwords"].append(digest)
                    if b"nopass" in user["flags"]:
                        user["flags"].remove(b"nopass")
                elif rule == b"nopass":
                    user["passwords"].clear()
                    if b"nopass" not in user["flags"]:
                        user["flags"].append(b"nopass")
        return b"+OK\r\n"
    return b"-ERR unknown ACL subcommand\r\n"


def authenticate(name, password):
    user = USERS.get(name)
    if user is None:
        return False
    return b"nopass" in user["flags"] or hashlib.sha256(password).hexdigest().encode() in user["passwords"]


def resp_items(items):
    """Array whose elements may be null arrays (None) or arrays of bulk strings."""
    return b"*" + str(len(items)).encode() + b"\r\n" + b"".join(resp(i) for i in items)


def bytes_range(n, start, stop):
    """Inclusive byte range with Redis-style negative indexes, as a slice (start, stop)."""
    if start < 0:
        start = max(n + start, 0)
    if stop < 0:
        stop = n + stop
    stop = min(stop, n - 1)
    return (start, stop + 1) if start <= stop else (0, 0)


def execute(args):
    name = args[0].upper()
    if name == b"PING":
        return b"+PONG\r\n"
    if name == b"ECHO":
        return bulk(args[1])
    if name == b"SET":
        expires_at = None
        options = args[3:]
        for i in range(0, len(options) - 1, 2):
            option = options[i].upper()
            if option == b"PX":
                expires_at = time.monotonic() + int(options[i + 1]) / 1000
            elif option == b"EX":
                expires_at = time.monotonic() + int(options[i + 1])
        with STORE_LOCK:
            STORE[args[1]] = (args[2], expires_at)
        return b"+OK\r\n"
    if name == b"GET":
        with STORE_LOCK:
            entry = STORE.get(args[1])
            if entry is None:
                return bulk(None)
            value, expires_at = entry
            if isinstance(value, (list, Stream, SortedSet)):
                return WRONGTYPE
            if expires_at is not None and time.monotonic() >= expires_at:
                del STORE[args[1]]  # lazy expiry, as Redis does on access
                return bulk(None)
            return bulk(value)
    if name in (b"RPUSH", b"LPUSH"):
        with STORE_LOCK:
            items = list_at(args[1])
            if items is None:
                return WRONGTYPE
            if name == b"RPUSH":
                items.extend(args[2:])
            else:
                for value in args[2:]:
                    items.insert(0, value)  # each element goes to the head, so the order reverses
            STORE[args[1]] = (items, None)
            length = len(items)  # reply with the length after the push, before blocked clients take elements
            serve_waiters(args[1], items)
            return integer(length)
    if name == b"LRANGE":
        with STORE_LOCK:
            items = list_at(args[1])
            if items is None:
                return WRONGTYPE
            return array(lrange(items, int(args[2]), int(args[3])))
    if name == b"LLEN":
        with STORE_LOCK:
            items = list_at(args[1])
            return WRONGTYPE if items is None else integer(len(items))
    if name == b"LPOP":
        with STORE_LOCK:
            items = list_at(args[1])
            if items is None:
                return WRONGTYPE
            count = int(args[2]) if len(args) > 2 else None
            if not items:
                return bulk(None) if count is None else array(None)
            if count is None:
                popped = items.pop(0)
            else:
                popped, items[:] = items[:count], items[count:]
            touch(args[1])
            if not items:
                del STORE[args[1]]  # Redis deletes a list when it becomes empty
            return bulk(popped) if count is None else array(popped)
    if name == b"BLPOP":
        key = args[1]
        with STORE_LOCK:
            items = list_at(key)
            if items is None:
                return WRONGTYPE
            if items:
                value = items.pop(0)
                touch(key)
                if not items:
                    del STORE[key]
                return array([key, value])
            waiter = Waiter()
            WAITERS.setdefault(key, collections.deque()).append(waiter)
        timeout = float(args[2])
        waiter.event.wait(None if timeout == 0 else timeout)  # 0 means wait forever
        with STORE_LOCK:
            if not waiter.event.is_set():  # timed out and nobody served us: leave the queue
                queue = WAITERS.get(key)
                if queue is not None:
                    queue.remove(waiter)
                    if not queue:
                        del WAITERS[key]
                return array(None)
        return array([key, waiter.value])
    if name == b"ZADD":
        pairs = [(float(args[i]), args[i + 1]) for i in range(2, len(args) - 1, 2)]
        with STORE_LOCK:
            added = zadd(args[1], pairs)
            return WRONGTYPE if added is None else integer(added)
    if name in (b"ZRANK", b"ZSCORE", b"ZCARD", b"ZRANGE", b"ZREM", b"GEOPOS", b"GEODIST", b"GEOSEARCH"):
        with STORE_LOCK:
            zset = zset_at(args[1])
            if zset is False:
                return WRONGTYPE
            scores = zset.scores if zset else {}
            if name == b"ZRANK":
                return integer(zset.ordered().index(args[2])) if args[2] in scores else bulk(None)
            if name == b"ZSCORE":
                return bulk(format_score(scores[args[2]])) if args[2] in scores else bulk(None)
            if name == b"ZCARD":
                return integer(len(scores))
            if name == b"ZRANGE":
                return array(lrange(zset.ordered() if zset else [], int(args[2]), int(args[3])))
            if name == b"ZREM":
                removed = 0
                for member in args[2:]:
                    if member in scores:
                        del scores[member]
                        removed += 1
                if removed:
                    if scores:
                        touch(args[1])
                    else:
                        del STORE[args[1]]  # an empty sorted set disappears
                return integer(removed)
            if name == b"GEOPOS":
                out = []
                for member in args[2:]:
                    if member in scores:
                        lon, lat = geo_decode(scores[member])
                        out.append([repr(lon).encode(), repr(lat).encode()])
                    else:
                        out.append(None)
                return resp_items(out)
            if name == b"GEODIST":
                if args[2] not in scores or args[3] not in scores:
                    return bulk(None)
                metres = geo_distance(geo_decode(scores[args[2]]), geo_decode(scores[args[3]]))
                factor = UNITS.get(args[4].lower(), 1.0) if len(args) > 4 else 1.0
                return bulk(b"%.4f" % (metres / factor))
            # GEOSEARCH key FROMLONLAT lon lat BYRADIUS radius unit
            options = [a.upper() for a in args]
            i = options.index(b"FROMLONLAT")
            centre = (float(args[i + 1]), float(args[i + 2]))
            j = options.index(b"BYRADIUS")
            radius = float(args[j + 1]) * UNITS.get(args[j + 2].lower(), 1.0)
            return array([m for m in (zset.ordered() if zset else [])
                          if geo_distance(centre, geo_decode(scores[m])) <= radius])
    if name == b"GEOADD":
        pairs = []
        for i in range(2, len(args) - 2, 3):
            lon, lat = float(args[i]), float(args[i + 1])
            bad = [w for w, ok in ((b"longitude", -180 <= lon <= 180),
                                   (b"latitude", GEO_MIN_LAT <= lat <= GEO_MAX_LAT)) if not ok]
            if bad:
                return (b"-ERR invalid " + b",".join(bad) + b" pair " +
                        b"%f,%f" % (lon, lat) + b"\r\n")
            pairs.append((float(geo_encode(lon, lat)), args[i + 2]))
        with STORE_LOCK:
            added = zadd(args[1], pairs)
            return WRONGTYPE if added is None else integer(added)
    if name in (b"SETBIT", b"GETBIT", b"STRLEN", b"BITCOUNT"):
        with STORE_LOCK:
            data = string_at(args[1])
            if data is None:
                return WRONGTYPE
            if name == b"STRLEN":
                return integer(len(data))
            if name == b"GETBIT":
                return integer(get_bit(data, int(args[2])))
            if name == b"BITCOUNT":
                if len(args) >= 4:
                    data = data[slice(*bytes_range(len(data), int(args[2]), int(args[3])))]
                return integer(sum(bin(b).count("1") for b in data))
            offset, bit = int(args[2]), int(args[3])
            buf = bytearray(data)
            byte = offset // 8
            if byte >= len(buf):
                buf.extend(b"\x00" * (byte + 1 - len(buf)))
            old = get_bit(buf, offset)
            mask = 1 << (7 - offset % 8)
            buf[byte] = buf[byte] | mask if bit else buf[byte] & ~mask
            expires_at = STORE[args[1]][1] if args[1] in STORE else None
            STORE[args[1]] = (bytes(buf), expires_at)
            return integer(old)
    if name == b"BITOP":
        op, dest = args[1].upper(), args[2]
        with STORE_LOCK:
            sources = [string_at(k) for k in args[3:]]
            if any(src is None for src in sources):
                return WRONGTYPE
            width = max((len(src) for src in sources), default=0)
            padded = [src.ljust(width, b"\x00") for src in sources]  # missing bytes count as zero
            out = bytearray(padded[0]) if padded else bytearray()
            for src in padded[1:]:
                for i in range(width):
                    out[i] = out[i] & src[i] if op == b"AND" else out[i] | src[i] if op == b"OR" else out[i] ^ src[i]
            if width:
                STORE[dest] = (bytes(out), None)
            else:
                STORE.pop(dest, None)
            return integer(width)
    if name == b"INFO":
        return bulk(info_replication())
    if name == b"REPLCONF":
        return b"+OK\r\n"
    if name == b"WAIT":
        return integer(wait_for_replicas(int(args[1]), int(args[2])))
    if name == b"CONFIG" and len(args) > 2 and args[1].upper() == b"GET":
        param = args[2].decode().lower()
        readable = ("dir", "dbfilename", "appendonly", "appenddirname", "appendfilename", "appendfsync")
        return resp([args[2], CONFIG[param].encode()]) if param in readable else resp([])
    if name == b"KEYS":
        with STORE_LOCK:
            now = time.monotonic()
            return resp([k for k, (_, exp) in STORE.items() if exp is None or exp > now])
    if name == b"INCR":
        with STORE_LOCK:
            entry = STORE.get(args[1])
            if entry is not None and entry[1] is not None and time.monotonic() >= entry[1]:
                entry = None  # expired
            if entry is None:
                value, expires_at = b"0", None
            else:
                value, expires_at = entry
                if not isinstance(value, bytes):
                    return WRONGTYPE
            try:
                number = int(value) + 1
            except ValueError:
                return NOT_INTEGER
            STORE[args[1]] = (str(number).encode(), expires_at)  # INCR keeps the key's expiry
            return integer(number)
    if name == b"TYPE":
        with STORE_LOCK:
            return b"+" + type_of(args[1]) + b"\r\n"
    if name == b"XADD":
        return xadd(args)
    if name == b"XRANGE":
        return xrange(args)
    if name == b"XREAD":
        return xread(args)
    return b"-ERR unknown command '" + args[0] + b"'\r\n"


# ---------------------------------------------------------------- configuration

def parse_flags(argv):
    """--port, --replicaof "host port", --dir, --dbfilename and the AOF options."""
    config = {"port": "6379", "replicaof": None, "dir": os.getcwd(), "dbfilename": "dump.rdb",
              "appendonly": "no", "appenddirname": "appendonlydir", "appendfilename": "appendonly.aof",
              "appendfsync": "everysec"}
    i = 0
    while i < len(argv) - 1:
        flag = argv[i]
        if flag.startswith("--") and flag[2:] in config:
            config[flag[2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    return config


CONFIG = parse_flags(sys.argv[1:])

# ---------------------------------------------------------------- replication

# An empty RDB file (Redis 7.2 header and metadata, no keys), as sent after FULLRESYNC.
EMPTY_RDB = base64.b64decode(
    "UkVESVMwMDEx+glyZWRpcy12ZXIFNy4yLjD6CnJlZGlzLWJpdHPAQPoFY3RpbWXCbQi8ZfoIdXNlZC1tZW3CsMQQAPoI"
    "YW9mLWJhc2XAAP/wbjv+wP9aog==")
REPL_ID = "".join(random.choices(string.ascii_lowercase + string.digits, k=40)).encode()
WRITE_COMMANDS = {b"SET", b"INCR", b"RPUSH", b"LPUSH", b"LPOP", b"XADD", b"DEL", b"ZADD", b"ZREM",
                  b"GEOADD", b"SETBIT", b"BITOP"}  # BLPOP may block: never under the lock


class Replica:
    """A replica connected to this master; ack_offset is its last REPLCONF ACK."""

    def __init__(self, conn):
        self.conn = conn
        self.ack_offset = 0
        self.acked = threading.Event()


REPLICAS = []  # guarded by REPL_LOCK
REPL_LOCK = threading.Lock()
MASTER_OFFSET = [0]  # bytes of write commands propagated so far


def encode_command(args):
    return b"*" + str(len(args)).encode() + b"\r\n" + b"".join(bulk(a) for a in args)


def propagate(args):
    """Send a write command to every replica, in order. Caller holds STORE_LOCK."""
    data = encode_command(args)
    with REPL_LOCK:
        MASTER_OFFSET[0] += len(data)
        for replica in list(REPLICAS):
            try:
                replica.conn.sendall(data)
            except OSError:
                REPLICAS.remove(replica)


def wait_for_replicas(wanted, timeout_ms):
    """WAIT: how many replicas acknowledged every write propagated before this call."""
    with REPL_LOCK:
        replicas = list(REPLICAS)
        target = MASTER_OFFSET[0]
        if target == 0:
            return len(replicas)  # nothing written yet: every replica is up to date
        getack = encode_command([b"REPLCONF", b"GETACK", b"*"])
        for replica in replicas:
            replica.acked.clear()
            try:
                replica.conn.sendall(getack)
            except OSError:
                pass
        MASTER_OFFSET[0] += len(getack)
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        done = sum(1 for r in replicas if r.ack_offset >= target)
        if done >= wanted or time.monotonic() >= deadline:
            return done
        time.sleep(0.005)


def info_replication():
    role = b"slave" if CONFIG["replicaof"] else b"master"
    return b"# Replication\r\nrole:" + role + b"\r\nmaster_replid:" + REPL_ID + \
        b"\r\nmaster_repl_offset:" + str(MASTER_OFFSET[0]).encode()


def read_reply_line(sock, buf):
    """Read one CRLF-terminated line from sock (buffered); returns (line, rest)."""
    while b"\r\n" not in buf:
        data = sock.recv(4096)
        if not data:
            raise ConnectionError("master closed the connection")
        buf += data
    line, rest = buf.split(b"\r\n", 1)
    return line, rest


def replicate_from_master(host, port):
    """Replica side: handshake, receive the RDB snapshot, then apply the master's command stream."""
    sock = socket.create_connection((host, int(port)))
    buf = b""
    for command in ([b"PING"], [b"REPLCONF", b"listening-port", CONFIG["port"].encode()],
                    [b"REPLCONF", b"capa", b"psync2"], [b"PSYNC", b"?", b"-1"]):
        sock.sendall(encode_command(command))
        _, buf = read_reply_line(sock, buf)  # +PONG, +OK, +OK, +FULLRESYNC <id> <offset>
    header, buf = read_reply_line(sock, buf)  # $<length> of the RDB file, which has no trailing CRLF
    length = int(header[1:])
    while len(buf) < length:
        data = sock.recv(4096)
        if not data:
            return
        buf += data
    buf = buf[length:]
    offset = 0
    while True:
        while True:
            args, rest = parse_command(buf)
            if args is None:
                break
            size = len(buf) - len(rest)
            buf = rest
            if [a.upper() for a in args[:2]] == [b"REPLCONF", b"GETACK"]:
                sock.sendall(encode_command([b"REPLCONF", b"ACK", str(offset).encode()]))
            elif args:
                execute(args)  # commands from the master get no reply
            offset += size
        data = sock.recv(4096)
        if not data:
            return
        buf += data


# ---------------------------------------------------------------- RDB persistence

def load_rdb(path):
    """Load string keys (with optional expiry) from an RDB file into STORE; a missing file means empty."""
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return
    pos = 9  # "REDIS" + 4-digit version

    def size():
        nonlocal pos
        first = data[pos]
        kind = first >> 6
        if kind == 0:
            pos += 1
            return first & 0x3F, False
        if kind == 1:
            pos += 2
            return ((first & 0x3F) << 8) | data[pos - 1], False
        if kind == 2:
            pos += 5
            return struct.unpack(">I", data[pos - 4:pos])[0], False
        pos += 1
        return first & 0x3F, True  # special string encoding

    def text():
        nonlocal pos
        n, special = size()
        if special:
            width = {0: 1, 1: 2, 2: 4}.get(n)
            if width is None:
                raise ValueError("LZF-compressed strings are not supported")
            value = int.from_bytes(data[pos:pos + width], "little", signed=True)
            pos += width
            return str(value).encode()
        pos += n
        return data[pos - n:pos]

    expires_ms = None
    while pos < len(data):
        op = data[pos]
        pos += 1
        if op == 0xFF:
            break
        if op == 0xFA:
            text()
            text()
        elif op == 0xFE:
            size()
        elif op == 0xFB:
            size()
            size()
        elif op == 0xFC:
            expires_ms = struct.unpack("<Q", data[pos:pos + 8])[0]
            pos += 8
        elif op == 0xFD:
            expires_ms = struct.unpack("<I", data[pos:pos + 4])[0] * 1000
            pos += 4
        elif op == 0x00:
            key, value = text(), text()
            expires_at = None
            if expires_ms is not None:
                # convert the absolute Unix time to the monotonic clock the store uses
                expires_at = time.monotonic() + (expires_ms / 1000 - time.time())
            STORE[key] = (value, expires_at)
            expires_ms = None
        else:
            raise ValueError(f"unsupported RDB value type {op:#x}")


# ---------------------------------------------------------------- append-only file

AOF = [None]  # open file of the active incremental AOF when appendonly is yes


def open_aof():
    """Create <dir>/<appenddirname>, its manifest and incremental file if missing; replay what is there."""
    if CONFIG["appendonly"] != "yes":
        return
    folder = os.path.join(CONFIG["dir"], CONFIG["appenddirname"])
    os.makedirs(folder, exist_ok=True)
    manifest = os.path.join(folder, CONFIG["appendfilename"] + ".manifest")
    name = None
    if os.path.exists(manifest):
        for line in open(manifest):
            fields = line.split()
            info = dict(zip(fields[0::2], fields[1::2]))
            if info.get("type") == "i":
                name = info.get("file")
    if name is None:
        name = CONFIG["appendfilename"] + ".1.incr.aof"
        with open(manifest, "w") as f:
            f.write(f"file {name} seq 1 type i\n")
    path = os.path.join(folder, name)
    if os.path.exists(path):
        buf = open(path, "rb").read()
        while True:
            args, buf = parse_command(buf)
            if not args:
                break
            execute(args)  # replay without logging again
    AOF[0] = open(path, "ab")


def append_to_aof(args):
    """Log a successful write command. Caller holds STORE_LOCK."""
    f = AOF[0]
    if f is None:
        return
    f.write(encode_command(args))
    f.flush()
    if CONFIG["appendfsync"] == "always":
        os.fsync(f.fileno())  # durable before the client gets its reply


CHANNELS = {}  # channel -> set of subscribed Sessions; guarded by PUBSUB_LOCK
PUBSUB_LOCK = threading.Lock()
SUBSCRIBED_MODE_ALLOWED = {b"SUBSCRIBE", b"UNSUBSCRIBE", b"PSUBSCRIBE", b"PUNSUBSCRIBE", b"PING", b"QUIT", b"RESET"}


def publish(channel, message):
    """Deliver to every subscriber; returns how many clients were subscribed."""
    with PUBSUB_LOCK:
        sessions = list(CHANNELS.get(channel, ()))
    payload = resp([b"message", channel, message])
    for session in sessions:
        session.send(payload)
    return len(sessions)


class Session:
    """Per-connection state: transaction queue, watched keys, subscriptions."""

    def __init__(self, conn=None):
        self.conn = conn
        self.send_lock = threading.Lock()  # replies and published messages share the socket
        self.channels = set()
        # new connections are logged in as "default" only while that user has the nopass flag
        self.user = b"default" if b"nopass" in USERS[b"default"]["flags"] else None
        self.replica = None  # set when this connection is a replica (after PSYNC)
        self.queue = None  # list of queued commands while inside MULTI, else None
        self.watched = {}  # key -> VERSIONS value when WATCH ran


    def send(self, data):
        with self.send_lock:
            try:
                self.conn.sendall(data)
            except OSError:
                pass

    def unsubscribe_all(self):
        with PUBSUB_LOCK:
            for channel in self.channels:
                CHANNELS.get(channel, set()).discard(self)
            self.channels.clear()


def run(session, args):
    """Execute one command for a connection: pub/sub, transactions, replication, then the keyspace."""
    name = args[0].upper()
    if name == b"AUTH":
        username, password = (args[1], args[2]) if len(args) > 2 else (b"default", args[1])
        if not authenticate(username, password):
            return b"-WRONGPASS invalid username-password pair or user is disabled.\r\n"
        session.user = username
        return b"+OK\r\n"
    if session.user is None:
        return b"-NOAUTH Authentication required.\r\n"
    if name == b"ACL":
        return acl(session, args)
    if name == b"SUBSCRIBE":
        out = b""
        for channel in args[1:]:
            with PUBSUB_LOCK:
                session.channels.add(channel)
                CHANNELS.setdefault(channel, set()).add(session)
            out += b"*3\r\n" + bulk(b"subscribe") + bulk(channel) + integer(len(session.channels))
        return out
    if name == b"UNSUBSCRIBE":
        out = b""
        for channel in args[1:] or list(session.channels):
            with PUBSUB_LOCK:
                session.channels.discard(channel)
                CHANNELS.get(channel, set()).discard(session)
            out += b"*3\r\n" + bulk(b"unsubscribe") + bulk(channel) + integer(len(session.channels))
        return out
    if session.channels:
        if name not in SUBSCRIBED_MODE_ALLOWED:
            return (b"-ERR Can't execute '" + args[0].lower() + b"': only (P|S)SUBSCRIBE / "
                    b"(P|S)UNSUBSCRIBE / PING / QUIT / RESET are allowed in this context\r\n")
        if name == b"PING":
            return resp([b"pong", b""])
    if name == b"PUBLISH":
        return integer(publish(args[1], args[2]))
    if name == b"MULTI":
        if session.queue is not None:
            return b"-ERR MULTI calls can not be nested\r\n"
        session.queue = []
        return b"+OK\r\n"
    if name == b"EXEC":
        if session.queue is None:
            return b"-ERR EXEC without MULTI\r\n"
        queue, session.queue = session.queue, None
        with STORE_LOCK:
            dirty = any(VERSIONS.get(k, 0) != v for k, v in session.watched.items())
            session.watched = {}  # EXEC always clears the watch state
            if dirty:
                return b"*-1\r\n"
            replies = []
            for command in queue:  # atomic: the lock is held throughout
                reply = execute(command)
                replies.append(reply)
                if command[0].upper() in WRITE_COMMANDS and not reply.startswith(b"-"):
                    append_to_aof(command)
                    propagate(command)
        return b"*" + str(len(replies)).encode() + b"\r\n" + b"".join(replies)
    if name == b"DISCARD":
        if session.queue is None:
            return b"-ERR DISCARD without MULTI\r\n"
        session.queue = None
        session.watched = {}
        return b"+OK\r\n"
    if name == b"WATCH":
        if session.queue is not None:
            return b"-ERR WATCH inside MULTI is not allowed\r\n"
        with STORE_LOCK:
            for key in args[1:]:
                session.watched.setdefault(key, VERSIONS.get(key, 0))
        return b"+OK\r\n"
    if name == b"UNWATCH":
        session.watched = {}
        return b"+OK\r\n"
    if session.queue is not None:
        session.queue.append(args)
        return b"+QUEUED\r\n"
    if name == b"PSYNC":
        replica = Replica(session.conn)
        session.replica = replica
        with REPL_LOCK:
            session.conn.sendall(b"+FULLRESYNC " + REPL_ID + b" 0\r\n" +
                                 b"$" + str(len(EMPTY_RDB)).encode() + b"\r\n" + EMPTY_RDB)
            REPLICAS.append(replica)
        return b""
    if name == b"REPLCONF" and len(args) > 2 and args[1].upper() == b"ACK":
        if session.replica is not None:
            session.replica.ack_offset = int(args[2])
            session.replica.acked.set()
        return b""  # acknowledgements get no reply
    if name in WRITE_COMMANDS:
        with STORE_LOCK:
            reply = execute(args)
            if not reply.startswith(b"-"):
                append_to_aof(args)
                propagate(args)
            return reply
    return execute(args)


def handle_client(conn):
    session = Session(conn)
    buf = b""
    try:
        serve_connection(conn, session, buf)
    finally:
        session.unsubscribe_all()


def serve_connection(conn, session, buf):
    with conn:
        while True:
            data = conn.recv(4096)
            if not data:
                break
            buf += data
            while True:
                args, buf = parse_command(buf)
                if args is None:
                    break
                if args:
                    reply = run(session, args)
                    if reply:
                        session.send(reply)


def main():
    load_rdb(os.path.join(CONFIG["dir"], CONFIG["dbfilename"]))
    open_aof()
    server_socket = socket.create_server(("localhost", int(CONFIG["port"])), reuse_port=True)
    if CONFIG["replicaof"]:
        host, port = CONFIG["replicaof"].split()
        threading.Thread(target=replicate_from_master, args=(host, port), daemon=True).start()
    while True:
        conn, _ = server_socket.accept()
        threading.Thread(target=handle_client, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()
