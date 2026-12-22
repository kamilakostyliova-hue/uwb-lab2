import json
import copy
import os
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .core import Service, response
from .rules import decide


class MemoryStore:
    def __init__(self):
        self.items = {}
        self.lock = threading.Lock()

    def get(self, rid):
        with self.lock:
            item = self.items.get(rid)
            return copy.deepcopy(item)

    def create(self, item):
        with self.lock:
            rid = item['requestId']
            if rid in self.items:
                return copy.deepcopy(self.items[rid]), False
            self.items[rid] = copy.deepcopy(item)
            return copy.deepcopy(item), True

    def pending(self, rid):
        with self.lock:
            if self.items[rid]['status'] == 'DRAFT':
                self.items[rid]['status'] = 'PENDING'

    def complete(self, rid, result):
        with self.lock:
            if self.items[rid]['status'] != 'PENDING':
                return False
            self.items[rid].update(status='COMPLETED', result=result)
            return True


class LocalQueue:
    def __init__(self):
        self.messages = queue.Queue()

    def send(self, rid):
        self.messages.put((rid, 1))

    def consume(self, service):
        while True:
            rid, attempt = self.messages.get()
            try:
                service.process(rid, attempt)
            except RuntimeError:
                if attempt < 3:
                    self.messages.put((rid, attempt + 1))
            finally:
                self.messages.task_done()


def serve():
    messages = LocalQueue()
    svc = Service(MemoryStore(), messages, os.environ.get('API_VERSION', 'v1'))
    threading.Thread(target=messages.consume, args=(svc,), daemon=True).start()

    class Handler(BaseHTTPRequestHandler):
        def send_result(self, result):
            body = result['body'].encode()
            self.send_response(result['statusCode'])
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path == '/decision':
                try:
                    data = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
                    from .core import validate
                    import uuid
                    if not validate({'requestId': str(uuid.uuid4()), 'scenario': 'normal', 'payload': data}):
                        raise ValueError('Invalid payload')
                    return self.send_result(response(200, dict(decide(data), apiVersion=svc.version)))
                except (ValueError, UnicodeError):
                    return self.send_result(response(400, {'error': 'Invalid payload'}))
            if self.path != '/requests':
                return self.send_result(response(404, {}))
            try:
                data = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))))
            except (ValueError, UnicodeError):
                return self.send_result(response(400, {'error': 'Invalid JSON'}))
            self.send_result(svc.post(data))

        def do_GET(self):
            if self.path == '/health':
                return self.send_result(response(200, {'apiVersion': svc.version}))
            if self.path.startswith('/requests/'):
                return self.send_result(svc.get(self.path.removeprefix('/requests/')))
            self.send_result(response(404, {}))

    ThreadingHTTPServer((os.environ.get('HOST', '127.0.0.1'),
                         int(os.environ.get('PORT', '8080'))), Handler).serve_forever()


if __name__ == '__main__':
    serve()
