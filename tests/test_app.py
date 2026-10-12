import importlib.util
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from http.server import HTTPServer
from pathlib import Path

spec = importlib.util.spec_from_file_location("app", Path(__file__).parents[1] / "charts/notebook/files/server.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class AppTest(unittest.TestCase):
    def setUp(self):
        (Path(__file__).parents[1] / "work").mkdir(exist_ok=True)
        self.directory = tempfile.TemporaryDirectory(dir=Path(__file__).parents[1] / "work")
        app.DATA = Path(self.directory.name) / "note.txt"
        self.server = HTTPServer(("127.0.0.1", 0), app.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.directory.cleanup()

    def request(self, method, path, body=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=2)
        connection.request(method, path, body)
        response = connection.getresponse()
        result = response.status, json.loads(response.read())
        connection.close()
        return result

    def test_write_read_and_reopen_persisted_file(self):
        self.assertEqual(self.request("POST", "/note", "persistent note"), (200, {"saved": True}))
        self.assertEqual(self.request("GET", "/")[1]["note"], "persistent note")
        self.assertEqual(app.DATA.read_text(), "persistent note")
        self.assertFalse(app.DATA.with_suffix(".tmp").exists())

    def test_invalid_input_preserves_previous_note(self):
        app.save_note("original")
        self.assertEqual(self.request("POST", "/note", b"\xff")[0], 400)
        self.assertEqual(self.request("POST", "/note", "x" * 4097)[0], 400)
        self.assertEqual(self.request("POST", "/note", "")[0], 400)
        self.assertEqual(app.DATA.read_text(), "original")

    def test_health_and_unknown_routes(self):
        self.assertEqual(self.request("GET", "/healthz"), (200, {"status": "ok"}))
        self.assertEqual(self.request("GET", "/missing")[0], 404)
        self.assertEqual(self.request("POST", "/missing", "x")[0], 404)

    def test_storage_failure_returns_error(self):
        app.DATA.parent.joinpath("note.txt").mkdir()
        self.assertEqual(self.request("POST", "/note", "x")[0], 500)
        self.assertEqual(self.request("GET", "/")[0], 500)


if __name__ == "__main__":
    unittest.main()
