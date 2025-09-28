import http.server
import socketserver
import socket
import threading
import urllib.parse
import json
from datetime import datetime
from pathlib import Path

# Шляхи до файлів
BASE_DIR = Path(__file__).parent
STORAGE_DIR = BASE_DIR / "storage"
DATA_FILE = STORAGE_DIR / "data.json"

# =========================
# HTTP Server (порт 3000)
# =========================
class MyHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.path = "index.html"
        elif self.path == "/message.html":
            self.path = "message.html"
        elif self.path == "/style.css":
            self.path = "style.css"
        elif self.path == "/logo.png":
            self.path = "logo.png"

        try:
            return http.server.SimpleHTTPRequestHandler.do_GET(self)
        except Exception:
            self.send_error(404, "File Not Found")
            self.path = "error.html"
            return http.server.SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        if self.path == "/submit":
            content_length = int(self.headers["Content-Length"])
            post_data = self.rfile.read(content_length)
            form_data = urllib.parse.parse_qs(post_data.decode("utf-8"))

            username = form_data.get("username", [""])[0]
            message = form_data.get("message", [""])[0]

            # Відправка даних на UDP Socket сервер
            udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp_socket.sendto(
                json.dumps({"username": username, "message": message}).encode("utf-8"),
                ("localhost", 5000),
            )
            udp_socket.close()

            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()

# =========================
# UDP Socket Server (порт 5000)
# =========================
def socket_server():
    if not STORAGE_DIR.exists():
        STORAGE_DIR.mkdir()
    if not DATA_FILE.exists():
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("localhost", 5000))

    while True:
        data, _ = sock.recvfrom(1024)
        message = json.loads(data.decode("utf-8"))

        with open(DATA_FILE, "r") as f:
            try:
                all_data = json.load(f)
            except json.JSONDecodeError:
                all_data = {}

        all_data[str(datetime.now())] = message

        with open(DATA_FILE, "w") as f:
            json.dump(all_data, f, indent=2)

# =========================
# Запуск у потоках
# =========================
def run():
    # HTTP Server
    httpd = socketserver.TCPServer(("localhost", 3000), MyHandler)

    # Запуск Socket сервера в окремому потоці
    threading.Thread(target=socket_server, daemon=True).start()

    print("HTTP server запущено на порту 3000")
    print("UDP Socket server запущено на порту 5000")
    httpd.serve_forever()


if __name__ == "__main__":
    run()
