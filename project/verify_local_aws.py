"""Rehearse the deployed AWS flow against an isolated LocalStack container only."""
import json
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import boto3
from analyze import run
import csv

ROOT = Path(__file__).resolve().parent
ENDPOINT = "http://127.0.0.1:4567"
REGION = "us-east-1"
SESSION = boto3.Session(aws_access_key_id="test", aws_secret_access_key="test",
                        region_name=REGION)
ROLE = "arn:aws:iam::000000000000:role/local-test"
TABLE = "uwb-kamila-e2e"
QUEUE = "uwb-kamila-e2e"
API_FN = "uwb-kamila-e2e-api"
WORKER_FN = "uwb-kamila-e2e-worker"
BUCKET = "uwb-kamila-e2e-input"
evidence = []


def client(name):
    return SESSION.client(name, endpoint_url=ENDPOINT)


def record(check, **values):
    evidence.append(dict(check=check, **values))
    print(json.dumps(evidence[-1]), flush=True)


def ensure_absent():
    # Refuse to overwrite any existing emulator resources.
    if TABLE in client("dynamodb").list_tables()["TableNames"]:
        raise RuntimeError("Local resources already exist. Restart the isolated emulator without persistence.")


def http(url, method, data=None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def wait_state(check, timeout=180):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(2)
    raise TimeoutError("Local resource did not reach expected state")


class Transport:
    def __init__(self, url):
        self.url = url

    def post(self, data):
        return http(self.url + "/requests", "POST", data)

    def get(self, rid):
        return http(self.url + "/requests/" + rid, "GET")


def main():
    ensure_absent()
    ddb, sqs, lam, api, s3 = (client(n) for n in ("dynamodb", "sqs", "lambda", "apigateway", "s3"))
    ddb.create_table(TableName=TABLE, BillingMode="PAY_PER_REQUEST",
        AttributeDefinitions=[{"AttributeName": "requestId", "AttributeType": "S"}],
        KeySchema=[{"AttributeName": "requestId", "KeyType": "HASH"}])
    ddb.get_waiter("table_exists").wait(TableName=TABLE)
    queue_url = sqs.create_queue(QueueName=QUEUE, Attributes={"VisibilityTimeout": "30"})["QueueUrl"]
    # The Lambda containers share the compose network and use its service DNS.
    queue_url_internal = "http://localstack:4566/" + queue_url.split("/", 3)[-1]
    queue_arn = sqs.get_queue_attributes(QueueUrl=queue_url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    s3.create_bucket(Bucket=BUCKET)
    s3.put_public_access_block(Bucket=BUCKET, PublicAccessBlockConfiguration={
        "BlockPublicAcls": True, "IgnorePublicAcls": True,
        "BlockPublicPolicy": True, "RestrictPublicBuckets": True})
    key = "kamila/input/orders.csv"
    s3.put_object(Bucket=BUCKET, Key=key, Body=(ROOT.parent / "lab3/data/orders.csv").read_bytes())
    with s3.get_object(Bucket=BUCKET, Key=key)["Body"] as body:
        assert body.read() == (ROOT.parent / "lab3/data/orders.csv").read_bytes()
    record("S3 private sample round trip")
    import io
    from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
    buf = io.BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        def add(name, content):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = ZIP_DEFLATED
            z.writestr(entry, content)
        for path in (ROOT / "app").glob("*.py"):
            add(path.relative_to(ROOT).as_posix(), path.read_bytes())
        add("local_adapter.py", """from app.aws import api_handler
def handler(event, context):
    event['requestContext'] = {'http': {'method': event.get('httpMethod')}}
    return api_handler(event, context)
""")
    for name, handler in ((API_FN, "local_adapter.handler"), (WORKER_FN, "app.aws.worker_handler")):
        lam.create_function(FunctionName=name, Runtime="python3.12", Role=ROLE,
            Handler=handler, Code={"ZipFile": buf.getvalue()}, Timeout=15,
            Environment={"Variables": {"TABLE_NAME": TABLE, "QUEUE_URL": queue_url_internal,
                                       "LAB_STAGE": "5", "AWS_ENDPOINT_URL": "http://localstack:4566"}})
        lam.get_waiter("function_active_v2").wait(FunctionName=name)
    record("Lambda functions active")
    mapping = lam.create_event_source_mapping(EventSourceArn=queue_arn, FunctionName=WORKER_FN,
        BatchSize=1, FunctionResponseTypes=["ReportBatchItemFailures"], Enabled=False)
    mid = mapping["UUID"]
    wait_state(lambda: lam.get_event_source_mapping(UUID=mid)["State"] == "Disabled")
    api_id = api.create_rest_api(name="uwb-kamila-e2e")["id"]
    fn_arn = lam.get_function(FunctionName=API_FN)["Configuration"]["FunctionArn"]
    root_id = api.get_resources(restApiId=api_id)["items"][0]["id"]
    requests_id = api.create_resource(restApiId=api_id, parentId=root_id, pathPart="requests")["id"]
    id_resource = api.create_resource(restApiId=api_id, parentId=requests_id, pathPart="{id}")["id"]
    uri = "arn:aws:apigateway:us-east-1:lambda:path/2015-03-31/functions/" + fn_arn + "/invocations"
    for resource, method in ((requests_id, "POST"), (id_resource, "GET")):
        api.put_method(restApiId=api_id, resourceId=resource, httpMethod=method, authorizationType="NONE")
        api.put_integration(restApiId=api_id, resourceId=resource, httpMethod=method,
                            type="AWS_PROXY", integrationHttpMethod="POST", uri=uri)
    api.create_deployment(restApiId=api_id, stageName="local")
    lam.add_permission(FunctionName=API_FN, StatementId="local-api", Action="lambda:InvokeFunction",
                       Principal="apigateway.amazonaws.com", SourceArn="arn:aws:execute-api:us-east-1:000000000000:" + api_id + "/*")
    transport = Transport(ENDPOINT + "/restapis/" + api_id + "/local/_user_request_")
    rid = str(uuid.uuid4())
    data = {"requestId": rid, "scenario": "normal", "payload": {"sku": "SKU-A", "quantity": 2}}
    code, _ = transport.post(data)
    assert code == 202, code
    code, body = transport.get(rid)
    assert code == 200 and body["status"] == "PENDING", (code, body)
    record("API to DynamoDB and SQS with worker disabled", requestId=rid, post=202, get=body)
    lam.update_event_source_mapping(UUID=mid, Enabled=True)
    wait_state(lambda: lam.get_event_source_mapping(UUID=mid)["State"] == "Enabled")
    def completed():
        code, result = transport.get(rid)
        assert code == 200
        return result if result["status"] == "COMPLETED" else None
    body = wait_state(completed)
    assert body["result"]["decision"] == "APPROVED"
    assert transport.post(data)[0] == 200
    assert transport.post(dict(data, payload={"sku": "SKU-A", "quantity": 3}))[0] == 409
    assert transport.post(dict(data, payload={"sku": "SKU-A", "quantity": 0}))[0] == 400
    assert transport.get(str(uuid.uuid4()))[0] == 404
    record("Worker completion and API validation", get=body, duplicate=200, conflict=409, invalid=400, missing=404)
    with s3.get_object(Bucket=BUCKET, Key=key)["Body"] as body:
        rows = list(csv.DictReader(body.read().decode("utf-8").splitlines()))
    results = run(rows, transport)
    assert len(results) == 12
    from collections import Counter
    counts = Counter((r["group"], r["decision"]) for r in results)
    assert counts[("standard", "REJECTED")] == 1
    assert counts[("limit", "REJECTED")] == 3
    assert counts[("retry", "REJECTED")] == 0
    record("S3 sample through HTTP, SQS and worker", cases=len(results),
           counts={str(k): v for k, v in counts.items()}, results=results)
    retry_id = next(r["requestId"] for r in results if r["scenario"] == "transient_once")
    logs = client("logs")
    def retry_stages():
        stages = []
        pages = logs.get_paginator("filter_log_events").paginate(
            logGroupName="/aws/lambda/" + WORKER_FN)
        for page in pages:
            for event in page["events"]:
                try:
                    item = json.loads(event["message"].strip())
                except (ValueError, TypeError):
                    continue
                if isinstance(item, dict) and item.get("requestId") == retry_id:
                    stages.append(item["stage"])
        return stages if "transient_failure" in stages and "completed" in stages else None
    stages = wait_state(retry_stages, timeout=60)
    record("Worker log correlation", requestId=retry_id, stages=stages)


if __name__ == "__main__":
    try:
        main()
    finally:
        if evidence:
            (ROOT.parent / "lab6/analysis-localstack.json").write_text(
                json.dumps({"environment": "LocalStack 3.8.1; not AWS", "checks": evidence},
                           indent=2) + "\n", encoding="utf-8")
