"""Run the 12 synthetic cases locally or against an explicitly supplied AWS API."""
import argparse
import csv
import io
import json
import random
import time
import uuid
import urllib.request
import urllib.error
from pathlib import Path
from app.core import Service
from app.local import MemoryStore


class LocalTransport:
    def __init__(self):
        self.messages = []
        self.service = Service(MemoryStore(), self)

    def send(self, rid):
        self.messages.append(rid)

    def post(self, data):
        return unpack(self.service.post(data))

    def get(self, rid):
        while self.messages:
            current = self.messages.pop(0)
            try:
                self.service.process(current, 1)
            except RuntimeError:
                self.service.process(current, 2)
        return unpack(self.service.get(rid))


def unpack(response):
    return response['statusCode'], json.loads(response['body'])


class AwsTransport:
    def __init__(self, url, region):
        import boto3
        self.session = boto3.Session(region_name=region)
        self.url = url.rstrip('/')
        if not self.url.startswith('https://'):
            raise ValueError('AWS API must use HTTPS')
        self.region = region

    def call(self, method, path, data=None):
        from botocore.auth import SigV4Auth
        from botocore.awsrequest import AWSRequest
        body = json.dumps(data).encode() if data is not None else None
        for attempt in range(9):
            req = AWSRequest(method=method, url=self.url + path, data=body,
                             headers={'Content-Type': 'application/json'})
            SigV4Auth(self.session.get_credentials().get_frozen_credentials(),
                      'execute-api', self.region).add_auth(req)
            http = urllib.request.Request(req.url, data=body, headers=dict(req.headers), method=method)
            try:
                with urllib.request.urlopen(http, timeout=30) as resp:
                    return resp.status, json.load(resp)
            except urllib.error.HTTPError as exc:
                raw = exc.read()
                try:
                    result = json.loads(raw)
                except ValueError:
                    result = {"error": raw.decode("utf-8", errors="replace")[:200]}
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 8:
                    return exc.code, result
            except urllib.error.URLError:
                if attempt == 8:
                    raise
            time.sleep(min(20, 2 ** attempt) + random.random())

    def post(self, data):
        return self.call('POST', '/requests', data)

    def get(self, rid):
        return self.call('GET', '/requests/' + rid)


def run(rows, transport):
    results = []
    for row in rows:
        rid = str(uuid.uuid4())
        data = {'requestId': rid, 'scenario': row['scenario'],
                'payload': {'sku': row['sku'], 'quantity': int(row['quantity'])}}
        code, result = transport.post(data)
        if code != 202:
            raise RuntimeError(f'POST {rid}: {code} {result}')
        deadline = time.monotonic() + 420
        while True:
            code, result = transport.get(rid)
            if code != 200:
                raise RuntimeError(f'GET {rid}: {code} {result}')
            if result['status'] == 'COMPLETED':
                break
            if time.monotonic() >= deadline:
                raise TimeoutError(f'{rid} still {result["status"]}')
            time.sleep(2)
        results.append(dict(row, requestId=rid, **result['result']))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--api-url')
    parser.add_argument('--region')
    parser.add_argument('--bucket')
    parser.add_argument('--key')
    parser.add_argument('--out', default='analysis-result.json')
    args = parser.parse_args()
    if args.api_url and not (args.region and args.bucket and args.key):
        parser.error('AWS mode requires --region, --bucket and --key')
    if args.api_url:
        transport = AwsTransport(args.api_url, args.region)
        obj = transport.session.client('s3').get_object(Bucket=args.bucket, Key=args.key)
        source = io.StringIO(obj['Body'].read().decode('utf-8-sig'))
    else:
        transport = LocalTransport()
        source = io.StringIO((Path(__file__).parent.parent / 'lab3/data/orders.csv').read_text(encoding='utf-8-sig'))
    results = run(list(csv.DictReader(source)), transport)
    summary = {}
    for group in ('standard', 'limit', 'retry'):
        selected = [r for r in results if r['group'] == group]
        rejected = sum(r['decision'] == 'REJECTED' for r in selected)
        summary[group] = {'completed': len(selected), 'rejected': rejected,
                          'rejectionPercent': 100 * rejected / len(selected) if selected else None}
    output = {'environment': 'aws' if args.api_url else 'local simulation',
              'results': results, 'summary': summary}
    Path(args.out).write_text(json.dumps(output, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
