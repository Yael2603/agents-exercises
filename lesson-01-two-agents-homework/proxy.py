import threading, requests, truststore
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
truststore.inject_into_ssl()

UPSTREAM = "https://openrouter.ai/api"
SKIP = {"host", "content-length", "accept-encoding", "connection",
        "transfer-encoding", "content-encoding"}


class Bridge(BaseHTTPRequestHandler):
    def forward(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        headers = {k: v for k, v in self.headers.items() if k.lower() not in SKIP}
        r = requests.request(self.command, UPSTREAM + self.path, headers=headers,
                             data=body, stream=True, timeout=300)
        self.send_response(r.status_code)
        for k, v in r.headers.items():
            if k.lower() not in SKIP:
                self.send_header(k, v)
        self.end_headers()
        for chunk in r.iter_content(chunk_size=None):
            self.wfile.write(chunk)
            self.wfile.flush()
    do_GET = do_POST = forward
    def log_message(self, *args): pass


def start_bridge(port=8787):
    server = ThreadingHTTPServer(("127.0.0.1", port), Bridge)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{port}"
