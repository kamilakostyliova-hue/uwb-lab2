"""Verify the running container against the shared business rules."""
import argparse
import json
import time
import urllib.error
import urllib.request

from app.rules import decide

parser = argparse.ArgumentParser()
parser.add_argument('--url', required=True)
parser.add_argument('--version', required=True)
args = parser.parse_args()
url = args.url.rstrip('/')

for _ in range(60):
    try:
        with urllib.request.urlopen(url + '/health', timeout=2) as response:
            health = json.load(response)
        break
    except (OSError, urllib.error.URLError):
        time.sleep(1)
else:
    raise SystemExit('Container did not become ready')
if health['apiVersion'] != args.version:
    raise SystemExit(f'Unexpected health response: {health}')

for payload in ({'sku': 'SKU-A', 'quantity': 2},
                {'sku': 'SKU-B', 'quantity': 3},
                {'sku': 'UNKNOWN', 'quantity': 1}):
    request = urllib.request.Request(url + '/decision', data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=5) as response:
        result = json.load(response)
    expected = dict(decide(payload), apiVersion=args.version)
    if result != expected:
        raise SystemExit(f'Expected {expected}, got {result}')
    print(json.dumps({'input': payload, 'response': result}, ensure_ascii=False))
