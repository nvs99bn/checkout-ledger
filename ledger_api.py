"""Loopback-only HTTP demo for the SQLite checkout ledger."""
from collections import Counter
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3
from threading import Lock
from checkout import AttemptConflict, checkout, create_ledger


class LedgerServer(ThreadingHTTPServer):
    def __init__(self, path, port=0):
        self.path = path
        self.counts = Counter()
        self.lock = Lock()
        with closing(sqlite3.connect(path)) as db:
            create_ledger(db)
        super().__init__(("127.0.0.1", port), Handler)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *args):
        pass  # Do not print request paths or purchase details.

    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/metrics":
            with self.server.lock:
                counts = dict(self.server.counts)
            return self.reply(200, counts)
        if self.path == "/health":
            try:
                with closing(sqlite3.connect(self.server.path)) as db:
                    db.execute("SELECT receipt FROM receipts LIMIT 1")
                return self.reply(200, {"ready": True})
            except sqlite3.Error:
                return self.reply(503, {"ready": False})
        self.reply(404, {})

    def do_POST(self):
        if self.path != "/checkout":
            return self.reply(404, {})
        if self.headers.get_content_type() != "application/json":
            return self.reply(415, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                return self.reply(413, {})
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or set(data) != {"store", "attempt", "sale", "amount"}:
                raise ValueError
            with closing(sqlite3.connect(self.server.path, timeout=2)) as db:
                receipt, created = checkout(db, **data)
            status = 201 if created else 200
            result = {"receipt": receipt, "created": created}
        except AttemptConflict:
            status, result = 409, {"error": "attempt_conflict"}
        except (ValueError, OverflowError, RecursionError):
            status, result = 400, {"error": "invalid_checkout"}
        except sqlite3.Error:
            status, result = 503, {"error": "ledger_unavailable"}
        with self.server.lock:
            self.server.counts[str(status)] += 1
        self.reply(status, result)


if __name__ == "__main__":
    with LedgerServer("demo.sqlite", 8766) as server:
        print("Serving fictional checkouts at http://127.0.0.1:8766")
        server.serve_forever()
