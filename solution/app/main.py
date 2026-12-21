import socket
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


STORE = {}  # key -> (value, expires_at monotonic seconds or None)
STORE_LOCK = threading.Lock()


def bulk(value):
    if value is None:
        return b"$-1\r\n"
    return b"$" + str(len(value)).encode() + b"\r\n" + value + b"\r\n"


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
    return entry[0] if isinstance(entry[0], list) else None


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
            if isinstance(value, list):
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
    return b"-ERR unknown command '" + args[0] + b"'\r\n"


def handle_client(conn):
    buf = b""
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
                    conn.sendall(execute(args))


def main():
    server_socket = socket.create_server(("localhost", 6379), reuse_port=True)
    while True:
        conn, _ = server_socket.accept()
        threading.Thread(target=handle_client, args=(conn,), daemon=True).start()


if __name__ == "__main__":
    main()
