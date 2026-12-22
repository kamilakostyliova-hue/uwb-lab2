import json
import uuid
from .rules import decide


def valid_id(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except (ValueError, AttributeError):
        return False


def validate(data):
    if not isinstance(data, dict) or set(data) != {'requestId', 'scenario', 'payload'}:
        return False
    p = data['payload']
    return (valid_id(data['requestId']) and data['scenario'] in ('normal', 'transient_once')
            and isinstance(p, dict) and set(p) == {'sku', 'quantity'}
            and isinstance(p['sku'], str) and bool(p['sku'].strip())
            and type(p['quantity']) is int and p['quantity'] > 0)


def response(code, body):
    return {'statusCode': code, 'headers': {'content-type': 'application/json'},
            'body': json.dumps(body, ensure_ascii=False)}


def log(request_id, stage):
    print(json.dumps({'requestId': request_id, 'stage': stage}))


class Service:
    def __init__(self, store, queue, version='v1'):
        self.store, self.queue, self.version = store, queue, version

    def post(self, data, draft=False):
        if not validate(data):
            return response(400, {'error': 'Invalid request'})
        rid = data['requestId']
        record = dict(data, status='DRAFT' if draft else 'PENDING')
        existing, created = self.store.create(record)
        if any(existing[k] != data[k] for k in ('scenario', 'payload')):
            return response(409, {'error': 'ID already used with different data'})
        result = {'requestId': rid, 'statusUrl': '/requests/' + rid}
        if existing['status'] == 'COMPLETED':
            return response(200, dict(result, **self.view(existing)))
        if draft:
            return response(201 if created else 200, dict(result, status='DRAFT'))
        if existing['status'] == 'DRAFT':
            self.store.pending(rid)
        try:
            self.queue.send(rid)
        except Exception:
            log(rid, 'send_unconfirmed')
            return response(503, {'error': 'Retry with the same ID and data', 'requestId': rid})
        log(rid, 'accepted')
        return response(202, result)

    def view(self, item):
        out = {k: item[k] for k in ('requestId', 'status')}
        out['apiVersion'] = self.version
        if 'result' in item:
            out['result'] = item['result']
        return out

    def get(self, rid):
        if not valid_id(rid):
            return response(400, {'error': 'Invalid ID'})
        item = self.store.get(rid)
        return response(200, self.view(item)) if item else response(404, {'error': 'Not found'})

    def process(self, rid, attempt=1):
        item = self.store.get(rid)
        if not item:
            raise ValueError('Unknown request')
        if item['status'] == 'COMPLETED':
            log(rid, 'already_completed')
            return False
        if item['status'] != 'PENDING':
            raise ValueError('Request is not pending')
        log(rid, 'processing')
        if item['scenario'] == 'transient_once' and attempt == 1:
            log(rid, 'transient_failure')
            raise RuntimeError('Simulated transient failure')
        written = self.store.complete(rid, decide(item['payload']))
        log(rid, 'completed' if written else 'already_completed')
        return written
