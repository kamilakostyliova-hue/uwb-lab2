import json
import os
import socket
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
import uuid


class HttpTests(unittest.TestCase):
    def test_local_http(self):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        proc = subprocess.Popen([sys.executable, '-m', 'app.local'],
            env=dict(os.environ, PORT=str(port)), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        url = f'http://127.0.0.1:{port}'

        def call(path, data=None):
            req = urllib.request.Request(url + path, data=json.dumps(data).encode() if data else None,
                headers={'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=3) as res:
                    return res.status, json.load(res)
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read())
        try:
            for _ in range(100):
                try:
                    call('/health')
                    break
                except OSError:
                    time.sleep(.05)
            else:
                self.fail('Server did not start')
            rid = str(uuid.uuid4())
            data = {'requestId': rid, 'scenario': 'transient_once',
                    'payload': {'sku': 'SKU-A', 'quantity': 2}}
            self.assertEqual(call('/requests', data)[0], 202)
            for _ in range(100):
                code, result = call('/requests/' + rid)
                if result['status'] == 'COMPLETED':
                    break
                time.sleep(.05)
            self.assertEqual(result['result']['decision'], 'APPROVED')
            self.assertEqual(call('/requests', data)[0], 200)
            self.assertEqual(call('/decision', {'sku': 'SKU-B', 'quantity': 3})[1]['decision'], 'REJECTED')
        finally:
            proc.terminate()
            proc.wait(timeout=10)
