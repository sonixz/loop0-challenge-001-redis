import socket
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
            if expires_at is not None and time.monotonic() >= expires_at:
                del STORE[args[1]]  # lazy expiry, as Redis does on access
                return bulk(None)
            return bulk(value)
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
