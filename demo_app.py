"""Local-only booking demo for QA practice. State resets on restart."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

PAGE = Path(__file__).with_name('index.html')
SLOTS = ('09:00', '10:00', '11:00')

class BookingServer(ThreadingHTTPServer):
    request_queue_size = 64

    def __init__(self, address):
        self.bookings = {}
        self.booking_lock = Lock()
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, content_type='application/json'):
        body = json.dumps(data).encode() if content_type == 'application/json' else data
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/':
            self.reply(200, PAGE.read_bytes(), 'text/html; charset=utf-8')
        elif self.path == '/api/services':
            self.reply(200, [{'id': 'consultation', 'name': 'Consultation', 'price': 100}])
        elif self.path == '/api/availability':
            with self.server.booking_lock:
                slots = [
                    {'time': slot, 'available': slot not in self.server.bookings}
                    for slot in SLOTS
                ]
            self.reply(200, slots)
        elif self.path == '/api/bookings':
            with self.server.booking_lock:
                bookings = list(self.server.bookings.values())
            self.reply(200, bookings)
        else:
            self.reply(404, {'error': 'Not found'})

    def do_POST(self):
        if self.path != '/api/bookings':
            return self.reply(404, {'error': 'Not found'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, UnicodeDecodeError):
            return self.reply(400, {'error': 'Invalid JSON'})
        name, slot, service = (data.get(key) for key in ('name', 'slot', 'service'))
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
            return self.reply(400, {'error': 'Name is required'})
        if slot not in SLOTS or service != 'consultation':
            return self.reply(400, {'error': 'Invalid slot or service'})
        booking = {'name': name.strip(), 'slot': slot, 'service': service, 'price': 100}
        with self.server.booking_lock:
            taken = slot in self.server.bookings
            if not taken:
                self.server.bookings[slot] = booking
        if taken:
            return self.reply(409, {'error': 'Slot already booked'})
        self.reply(201, booking)

    def log_message(self, format, *args):
        pass


def make_server(port=0):
    return BookingServer(('127.0.0.1', port))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--open', action='store_true', help='Open the demo in your browser')
    args = parser.parse_args()
    with make_server(args.port) as server:
        url = f'http://127.0.0.1:{server.server_port}'
        print(f'Demo running at {url}', flush=True)
        if args.open:
            import webbrowser
            from threading import Timer
            Timer(0.5, lambda: webbrowser.open(url)).start()
        server.serve_forever()
