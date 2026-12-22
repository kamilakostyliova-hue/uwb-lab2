import json
import unittest
import uuid
from app.core import Service, validate
from app.local import MemoryStore
from app.rules import decide


class Queue:
    def __init__(self):
        self.sent = []
        self.fail = False

    def send(self, rid):
        if self.fail:
            raise OSError('simulated')
        self.sent.append(rid)


def body(sku='SKU-A', quantity=1, scenario='normal'):
    return {'requestId': str(uuid.uuid4()), 'scenario': scenario,
            'payload': {'sku': sku, 'quantity': quantity}}


def content(response):
    return json.loads(response['body'])


class ProjectTests(unittest.TestCase):
    def setUp(self):
        self.store, self.queue = MemoryStore(), Queue()
        self.svc = Service(self.store, self.queue)

    def test_rules(self):
        for sku, qty, expected in [('SKU-A', 5, 'APPROVED'), ('SKU-A', 6, 'REJECTED'),
                                   ('SKU-B', 2, 'APPROVED'), ('SKU-X', 1, 'REJECTED')]:
            self.assertEqual(decide({'sku': sku, 'quantity': qty})['decision'], expected)

    def test_draft_and_conflict(self):
        data = body()
        rid = data['requestId']
        self.assertEqual(self.svc.post(data, draft=True)['statusCode'], 201)
        self.assertEqual(content(self.svc.get(rid))['status'], 'DRAFT')
        self.assertEqual(self.svc.post(data, draft=True)['statusCode'], 200)
        data['payload']['quantity'] = 2
        self.assertEqual(self.svc.post(data)['statusCode'], 409)

    def test_invalid_and_missing(self):
        self.assertFalse(validate(body(quantity=True)))
        self.assertEqual(self.svc.post(body(quantity=0))['statusCode'], 400)
        self.assertEqual(self.svc.get(str(uuid.uuid4()))['statusCode'], 404)

    def test_retry_and_duplicate(self):
        data = body(scenario='transient_once')
        rid = data['requestId']
        self.queue.fail = True
        self.assertEqual(self.svc.post(data)['statusCode'], 503)
        self.assertEqual(content(self.svc.get(rid))['status'], 'PENDING')
        self.queue.fail = False
        self.assertEqual(self.svc.post(data)['statusCode'], 202)
        with self.assertRaises(RuntimeError):
            self.svc.process(rid, 1)
        self.assertTrue(self.svc.process(rid, 2))
        self.assertFalse(self.svc.process(rid, 3))
        result = content(self.svc.get(rid))
        self.assertEqual(result['status'], 'COMPLETED')
        self.assertEqual(result['result']['decision'], 'APPROVED')
        self.assertEqual(self.svc.post(data)['statusCode'], 200)


if __name__ == '__main__':
    unittest.main()
