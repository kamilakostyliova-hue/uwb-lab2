"""LocalStack rehearsal only. Never prints STS credentials or the license token."""
import csv
import io
import json
import hashlib
import argparse
from pathlib import Path
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parent
BUCKET = "uwb-kamila-lab3"
OWN = "kamila/input/orders.csv"
CONTROL = "control/input/control.csv"
ROLE = "uwb-kamila-input-reader"
ENDPOINT = "http://localhost:4566"
REGION = "us-east-1"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--aws", action="store_true", help="Create resources in actual AWS; requires agreed settings")
parser.add_argument("--profile")
parser.add_argument("--bucket")
parser.add_argument("--region")
parser.add_argument("--prefix")
args = parser.parse_args()
if args.aws:
    if not all((args.profile, args.bucket, args.region, args.prefix)):
        parser.error("AWS requires --profile, --bucket, --region and --prefix agreed with the instructor")
    BUCKET, REGION = args.bucket, args.region
    prefix = args.prefix.strip("/")
    if not prefix or prefix.split("/")[0] == "control" or any(c in prefix for c in "*?"):
        parser.error("Use a distinct, literal personal prefix")
    OWN = prefix + "/input/orders.csv"
    ENDPOINT = None
report = {"environment": "AWS" if args.aws else "LocalStack; not AWS submission evidence", "timestamp": datetime.now(timezone.utc).isoformat(), "bucket": BUCKET, "own_key": OWN, "control_key": CONTROL, "checks": []}


def record(name, **data):
    report["checks"].append({"check": name, **data})
    print(json.dumps(report["checks"][-1], ensure_ascii=False), flush=True)


def client(service, session):
    return session.client(service, endpoint_url=ENDPOINT, region_name=REGION)


def main():
    admin = (boto3.Session(profile_name=args.profile, region_name=REGION) if args.aws else
             boto3.Session(aws_access_key_id="test", aws_secret_access_key="test", region_name=REGION))
    s3, iam, sts = (client(service, admin) for service in ("s3", "iam", "sts"))
    identity = sts.get_caller_identity()
    record("Preparation identity", arn=identity["Arn"])
    if args.aws:
        # This preparatory script supports a NEW dedicated bucket only.
        # Do not change access settings on a shared course bucket.
        try:
            s3.head_bucket(Bucket=BUCKET)
        except ClientError as error:
            if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
                raise
        else:
            raise RuntimeError("Bucket already exists. This script only prepares a new dedicated bucket.")
        create_args = {"Bucket": BUCKET}
        if REGION != "us-east-1":
            create_args["CreateBucketConfiguration"] = {"LocationConstraint": REGION}
        s3.create_bucket(**create_args)
    elif BUCKET not in [b["Name"] for b in s3.list_buckets()["Buckets"]]:
        s3.create_bucket(Bucket=BUCKET)
    block = dict(BlockPublicAcls=True, IgnorePublicAcls=True, BlockPublicPolicy=True, RestrictPublicBuckets=True)
    s3.put_public_access_block(Bucket=BUCKET, PublicAccessBlockConfiguration=block)
    actual = s3.get_public_access_block(Bucket=BUCKET)["PublicAccessBlockConfiguration"]
    assert actual == block
    record("Block Public Access", configuration=actual)
    try:
        s3.get_bucket_policy(Bucket=BUCKET)
    except ClientError as error:
        assert error.response["Error"]["Code"] == "NoSuchBucketPolicy"
    else:
        raise AssertionError("Unexpected existing bucket policy; inspect before continuing")
    acl = s3.get_bucket_acl(Bucket=BUCKET)
    assert all(g["Grantee"].get("Type") == "CanonicalUser" for g in acl["Grants"])
    record("Private bucket", public_policy=False, public_acl=False)
    data = (ROOT / "data/orders.csv").read_bytes()
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    assert len(rows) == 12 and list(rows[0]) == ["caseId", "group", "scenario", "sku", "quantity"]
    assert len({r["caseId"] for r in rows}) == 12
    s3.put_object(Bucket=BUCKET, Key=OWN, Body=data, ContentType="text/csv; charset=utf-8")
    s3.put_object(Bucket=BUCKET, Key=CONTROL, Body=(ROOT / "data/control.csv").read_bytes(), ContentType="text/csv; charset=utf-8")
    control = s3.get_object(Bucket=BUCKET, Key=CONTROL)
    record("Control object exists (administrator)", http=control["ResponseMetadata"]["HTTPStatusCode"], bytes=len(control["Body"].read()))
    trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"AWS": f"arn:aws:iam::{identity['Account']}:root"}, "Action": "sts:AssumeRole"}]}
    try:
        role = iam.create_role(RoleName=ROLE, AssumeRolePolicyDocument=json.dumps(trust))["Role"]
    except iam.exceptions.EntityAlreadyExistsException:
        role = iam.get_role(RoleName=ROLE)["Role"]
        iam.update_assume_role_policy(RoleName=ROLE, PolicyDocument=json.dumps(trust))
    policy_data = json.loads((ROOT / "policies/reader.json").read_text(encoding="utf-8"))
    policy_data["Statement"][0]["Resource"] = f"arn:aws:s3:::{BUCKET}/{OWN.rsplit('/', 1)[0]}/*"
    policy = json.dumps(policy_data)
    iam.put_role_policy(RoleName=ROLE, PolicyName="ReadOwnInputOnly", PolicyDocument=policy)
    assert not iam.list_attached_role_policies(RoleName=ROLE)["AttachedPolicies"]
    assert iam.list_role_policies(RoleName=ROLE)["PolicyNames"] == ["ReadOwnInputOnly"]
    credentials = sts.assume_role(RoleArn=role["Arn"], RoleSessionName="kamila-lab3-read-test")["Credentials"]
    reader = boto3.Session(aws_access_key_id=credentials["AccessKeyId"], aws_secret_access_key=credentials["SecretAccessKey"], aws_session_token=credentials["SessionToken"], region_name=REGION)
    reader_identity = client("sts", reader).get_caller_identity()
    report["reader_arn"] = reader_identity["Arn"]
    record("Same reader session for both reads", arn=reader_identity["Arn"])
    read_s3 = client("s3", reader)
    own = read_s3.get_object(Bucket=BUCKET, Key=OWN)
    downloaded = own["Body"].read()
    assert downloaded == data
    (ROOT / "dowody/downloaded-orders.csv").write_bytes(downloaded)
    record("Read own prefix", http=own["ResponseMetadata"]["HTTPStatusCode"], records=len(rows), sha256=hashlib.sha256(downloaded).hexdigest())
    try:
        read_s3.get_object(Bucket=BUCKET, Key=CONTROL)
    except ClientError as error:
        code = error.response["Error"]["Code"]
        record("Read control prefix", http=error.response["ResponseMetadata"]["HTTPStatusCode"], error=code)
        assert code == "AccessDenied", "A missing key is not a valid denial test"
    else:
        record("Read control prefix", result="UNEXPECTED ALLOW")
        raise AssertionError("IAM enforcement ineffective; this is NOT a successful Lab 3 test")
    try:
        read_s3.list_objects_v2(Bucket=BUCKET, Prefix="kamila/input/")
    except ClientError as error:
        assert error.response["Error"]["Code"] == "AccessDenied"
        record("Listing not granted", result="AccessDenied; known object key is sufficient")
    else:
        raise AssertionError("Unexpected listing permission")
    report["result"] = "PASS_AWS" if args.aws else "PASS_LOCAL_ONLY"


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        report["result"] = "FAIL"
        report["failure"] = str(error)
        raise
    finally:
        (ROOT / "dowody/result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
