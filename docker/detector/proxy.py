from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.request

VICTIM = "http://ddos-victim:8080"


class ProxyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            response = urllib.request.urlopen(
                VICTIM + self.path,
                timeout=3
            )

            body = response.read()

            self.send_response(response.status)
            self.send_header("Content-Type", "text/html")
            self.end_headers()

            self.wfile.write(body)

            print(
                f"FORWARD {self.client_address[0]} "
                f"{self.path} -> victim",
                flush=True
            )

        except Exception as e:
            self.send_response(502)
            self.end_headers()
            self.wfile.write(str(e).encode())

    def log_message(self, format, *args):
        pass


server = ThreadingHTTPServer(
    ("0.0.0.0", 8080),
    ProxyHandler
)

print("Detector proxy listening on :8080", flush=True)
server.serve_forever()
