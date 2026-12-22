import json
import os
from .core import Service, response, log
from .version import VERSION


class DynamoStore:
    def __init__(self):
        import boto3
        self.table = boto3.resource('dynamodb').Table(os.environ['TABLE_NAME'])

    def get(self, rid):
        return self.table.get_item(Key={'requestId': rid}, ConsistentRead=True).get('Item')

    def create(self, item):
        from botocore.exceptions import ClientError
        try:
            self.table.put_item(Item=item, ConditionExpression='attribute_not_exists(requestId)')
            return item, True
        except ClientError as exc:
            if exc.response['Error']['Code'] != 'ConditionalCheckFailedException':
                raise
            return self.get(item['requestId']), False

    def pending(self, rid):
        from botocore.exceptions import ClientError
        try:
            self.table.update_item(Key={'requestId': rid}, UpdateExpression='SET #s = :p',
                ConditionExpression='#s = :d', ExpressionAttributeNames={'#s': 'status'},
                ExpressionAttributeValues={':p': 'PENDING', ':d': 'DRAFT'})
        except ClientError as exc:
            if exc.response['Error']['Code'] != 'ConditionalCheckFailedException':
                raise

    def complete(self, rid, result):
        from botocore.exceptions import ClientError
        try:
            self.table.update_item(Key={'requestId': rid}, UpdateExpression='SET #s = :c, #r = :r',
                ConditionExpression='#s = :p', ExpressionAttributeNames={'#s': 'status', '#r': 'result'},
                ExpressionAttributeValues={':c': 'COMPLETED', ':p': 'PENDING', ':r': result})
            return True
        except ClientError as exc:
            if exc.response['Error']['Code'] != 'ConditionalCheckFailedException':
                raise
            return False


class SqsQueue:
    def send(self, rid):
        import boto3
        boto3.client('sqs').send_message(QueueUrl=os.environ['QUEUE_URL'],
                                         MessageBody=json.dumps({'requestId': rid}))


def service():
    return Service(DynamoStore(), SqsQueue(), VERSION)


def api_handler(event, context):
    svc = service()
    method = event.get('requestContext', {}).get('http', {}).get('method')
    if method == 'POST':
        try:
            import base64
            body = event.get('body') or ''
            if event.get('isBase64Encoded'):
                body = base64.b64decode(body).decode('utf-8')
            data = json.loads(body)
        except (ValueError, UnicodeError):
            return response(400, {'error': 'Invalid JSON'})
        return svc.post(data, draft=os.environ.get('LAB_STAGE') == '4')
    if method == 'GET':
        return svc.get((event.get('pathParameters') or {}).get('id'))
    return response(405, {'error': 'Method not allowed'})


def worker_handler(event, context):
    svc = service()
    failures = []
    for record in event['Records']:
        try:
            rid = json.loads(record['body'])['requestId']
            attempt = int(record.get('attributes', {}).get('ApproximateReceiveCount', '1'))
            svc.process(rid, attempt)
        except Exception as exc:
            log(record['messageId'], 'worker_retry_' + type(exc).__name__)
            failures.append({'itemIdentifier': record['messageId']})
    return {'batchItemFailures': failures}
