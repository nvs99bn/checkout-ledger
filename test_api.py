import json
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from ledger_api import LedgerServer


class ApiTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.api = LedgerServer(Path(folder.name) / "test.sqlite")
        self.addCleanup(self.api.server_close)
        thread = Thread(target=self.api.serve_forever, args=(0.02,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.api.shutdown)

    def request(self, path, data=None, mime="application/json"):
        conn = HTTPConnection(*self.api.server_address, timeout=5)
        try:
            if data is None:
                conn.request("GET", path)
            else:
                conn.request("POST", path, json.dumps(data), {"Content-Type": mime})
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_lost_reply_and_conflict(self):
        data = dict(store="A", attempt="42", sale="7", amount=120000)
        self.assertEqual(self.request("/health"), (200, {"ready": True}))
        first = self.request("/checkout", data)
        self.assertEqual(first, (201, {"receipt": 1, "created": True}))
        self.assertEqual(self.request("/checkout", data), (200, {"receipt": 1, "created": False}))
        self.assertEqual(self.request("/checkout", dict(data, amount=1))[0], 409)
        self.assertEqual(self.request("/metrics"), (200, {"201": 1, "200": 1, "409": 1}))

    def test_rejects_invalid_input(self):
        self.assertEqual(self.request("/checkout", {})[0], 400)
        self.assertEqual(self.request("/checkout", {}, "text/plain")[0], 415)
        self.assertEqual(self.request("/checkout", "x" * 4097)[0], 413)
        self.assertEqual(self.request("/other")[0], 404)
