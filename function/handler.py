import html
import os

import boto3


def handler(event, context):
    name = (event.get("queryStringParameters") or {}).get("imie")
    if not isinstance(name, str) or not name.strip():
        return {"statusCode": 400,
                "headers": {"Content-Type": "text/plain; charset=utf-8"},
                "body": "Podaj imię w adresie, np. ?imie=Ola"}
    # LOCALSTACK_HOSTNAME is injected into LocalStack Lambda containers.
    host = os.environ.get("LOCALSTACK_HOSTNAME", "localhost.localstack.cloud")
    s3 = boto3.client("s3", endpoint_url=f"http://{host}:4566",
                      region_name="us-east-1",
                      aws_access_key_id="test", aws_secret_access_key="test")
    response = s3.get_object(Bucket=os.environ["TEMPLATE_BUCKET"], Key="template.html")
    template = response["Body"].read().decode("utf-8")
    return {"statusCode": 200,
            "headers": {"Content-Type": "text/html; charset=utf-8"},
            "body": template.replace("{{IMIE}}", html.escape(name, quote=True))}
