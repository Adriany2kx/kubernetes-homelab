import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

DATA = Path(os.environ.get("DATA_DIR", "/data")) / "note.txt"


def save_note(text):
    if len(text.encode("utf-8")) > 4096:
        raise ValueError("Note exceeds 4096 bytes")
    DATA.parent.mkdir(parents=True, exist_ok=True)
    temporary = DATA.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(DATA)
    if os.name != "nt":
        fd = os.open(DATA.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def respond(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/healthz":
            self.respond(200, {"status": "ok"})
        elif self.path == "/":
            try:
                note = DATA.read_text(encoding="utf-8") if DATA.exists() else ""
            except OSError:
                self.log_error("Failed to read note")
                self.respond(500, {"error": "Storage unavailable"})
                return
            self.respond(200, {"release": os.environ.get("RELEASE", "v1"), "note": note})
        else:
            self.respond(404, {"error": "Not found"})

    def do_POST(self):
        if self.path != "/note":
            self.respond(404, {"error": "Not found"})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError("Body must contain 1 to 4096 bytes")
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("Incomplete body")
            text = raw.decode("utf-8")
            save_note(text)
        except (ValueError, UnicodeError) as error:
            self.respond(400, {"error": str(error)})
            return
        except OSError:
            self.log_error("Failed to persist note")
            self.respond(500, {"error": "Storage unavailable"})
            return
        self.respond(200, {"saved": True})


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
