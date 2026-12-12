"""Two routes with a reversible checkout fault for the disposable cluster."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import os
from pathlib import Path

VERSION = os.environ["VERSION"].encode()


class Handler(BaseHTTPRequestHandler):
    def respond(self, status):
        self.send_response(status)
        self.send_header("Content-Length", str(len(VERSION)))
        self.end_headers()
        self.wfile.write(VERSION)

    def do_GET(self):
        self.respond(200 if self.path == "/catalog" else 404)

    def do_POST(self):
        if self.path != "/checkout":
            return self.respond(404)
        self.respond(503 if Path("/tmp/unavailable").exists() else 200)


HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
