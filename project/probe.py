"""HTTP evidence for a deployed IAM-protected API or local HTTP server."""
import argparse
import json
import time
import uuid
import urllib.request
import urllib.error
from analyze import AwsTransport


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--url', required=True)
    p.add_argument('--region')
    p.add_argument('--draft', action='store_true')
    args = p.parse_args()
    aws = AwsTransport(args.url, args.region) if args.region else None

    def call(method, path, data=None):
        if aws:
            code, body = aws.call(method, path, data)
        else:
            raw = json.dumps(data).encode() if data is not None else None
            req = urllib.request.Request(args.url.rstrip('/') + path, data=raw,
                headers={'Content-Type': 'application/json'}, method=method)
            try:
                with urllib.request.urlopen(req, timeout=20) as res:
                    code, body = res.status, json.load(res)
            except urllib.error.HTTPError as exc:
                code, body = exc.code, json.loads(exc.read())
        print(json.dumps({'method': method, 'path': path, 'code': code, 'body': body}))
        return code, body

    data = {'requestId': str(uuid.uuid4()), 'scenario': 'normal',
            'payload': {'sku': 'SKU-A', 'quantity': 2}}
    code, _ = call('POST', '/requests', data)
    if code != (201 if args.draft else 202):
        raise SystemExit('Unexpected POST status')
    path = '/requests/' + data['requestId']
    deadline = time.monotonic() + 120
    while True:
        code, body = call('GET', path)
        if code != 200:
            raise SystemExit('GET failed')
        if body['status'] in ('DRAFT', 'COMPLETED'):
            break
        if time.monotonic() > deadline:
            raise SystemExit('Timed out')
        time.sleep(2)
    call('POST', '/requests', data)
    changed = dict(data, payload={'sku': 'SKU-A', 'quantity': 3})
    call('POST', '/requests', changed)
    call('POST', '/requests', dict(data, payload={'sku': 'SKU-A', 'quantity': 0}))
    call('GET', '/requests/' + str(uuid.uuid4()))


if __name__ == '__main__':
    main()
