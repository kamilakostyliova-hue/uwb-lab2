"""Verify the existing UWB stack from an authenticated AWS session.

The optional --create-sample-bucket creates a new private S3 bucket containing
only synthetic course data. It never changes IAM permissions or deletes data.
"""
import argparse
import csv
import io
import json
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from analyze import AwsTransport, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stack", default="uwb-kamila-orders")
    parser.add_argument("--region", default="eu-north-1")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--create-sample-bucket", action="store_true")
    group.add_argument("--bucket", help="Existing bucket containing kamila/input/orders.csv")
    parser.add_argument("--out", default="aws-evidence.json")
    args = parser.parse_args()
    session = boto3.Session(region_name=args.region)
    stack = session.client("cloudformation").describe_stacks(StackName=args.stack)["Stacks"][0]
    outputs = {o["OutputKey"]: o["OutputValue"] for o in stack["Outputs"]}
    transport = AwsTransport(outputs["ApiUrl"], args.region)
    s3 = session.client("s3")
    evidence = {"environment": "AWS", "region": args.region,
                "stackStatus": stack["StackStatus"], "checks": []}
    out = Path(args.out)
    try:
        if args.create_sample_bucket:
            bucket = "uwb-kamila-lab3-" + uuid.uuid4().hex[:16]
            config = {"Bucket": bucket}
            if args.region != "us-east-1":
                config["CreateBucketConfiguration"] = {"LocationConstraint": args.region}
            s3.create_bucket(**config)
            for key, file in (("kamila/input/orders.csv", "orders.csv"),
                              ("control/input/control.csv", "control.csv")):
                data = (Path(__file__).resolve().parent.parent / "lab3/data" / file).read_bytes()
                s3.put_object(Bucket=bucket, Key=key, Body=data, ContentType="text/csv")
            block = s3.get_public_access_block(Bucket=bucket)["PublicAccessBlockConfiguration"]
            assert all(block.values()), block
            evidence["checks"].append({"check": "Private S3 sample created",
                "bucket": bucket, "publicAccessBlocked": True})
        else:
            bucket = args.bucket
        obj = s3.get_object(Bucket=bucket, Key="kamila/input/orders.csv")
        rows = list(csv.DictReader(io.StringIO(obj["Body"].read().decode("utf-8-sig"))))
        assert len(rows) == 12
        evidence["checks"].append({"check": "Read S3 sample", "http": 200, "records": len(rows)})
        # Submit independently so SQS visibility delays overlap for retry cases.
        def process(row):
            return run([row], AwsTransport(outputs["ApiUrl"], args.region))[0]
        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(process, rows))
        evidence["checks"].append({"check": "Signed API and worker", "results": results})
        retry = next(r["requestId"] for r in results if r["scenario"] == "transient_once")
        logs = session.client("logs")
        worker = outputs.get("WorkerFunctionName")
        if worker:
            stages = []
            for attempt in range(12):
                try:
                    response = logs.filter_log_events(logGroupName="/aws/lambda/" + worker,
                                                      filterPattern='"' + retry + '"')
                    stages = []
                    for event in response["events"]:
                        try:
                            item = json.loads(event["message"].strip())
                        except ValueError:
                            continue
                        if isinstance(item, dict) and item.get("requestId") == retry:
                            stages.append(item["stage"])
                    if "completed" in stages:
                        break
                except logs.exceptions.ResourceNotFoundException:
                    pass
                time.sleep(5)
            evidence["checks"].append({"check": "Worker log correlation",
                                      "requestId": retry, "stages": stages})
        evidence["result"] = "completed"
    except Exception as exc:
        evidence["result"] = "incomplete"
        evidence["errorType"] = type(exc).__name__
        raise
    finally:
        out.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"result": evidence.get("result"), "file": str(out),
                          "checks": [c["check"] for c in evidence["checks"]]}))


if __name__ == "__main__":
    main()
