"""Deploy only to the local Docker Compose instance; record actual commands/results."""
import io
import json
from pathlib import Path
import subprocess
import threading
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
EVIDENCE = ROOT / "dowody"
STATIC = "uwb-raport-static"
TEMPLATES = "uwb-raport-templates"
FUNCTION = "uwb-raport"


def command(*args):
    print("> " + subprocess.list2cmdline(args), flush=True)
    with (EVIDENCE / "commands.txt").open("a", encoding="utf-8") as log:
        log.write("\n> " + subprocess.list2cmdline(args) + "\n")
        log.flush()
        process = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, encoding="utf-8", errors="replace")
        output = []
        def read_stream(stream, collect):
            for line in stream:
                print(line.rstrip(), flush=True)
                log.write(line)
                log.flush()
                if collect:
                    output.append(line)
        readers = [threading.Thread(target=read_stream, args=(process.stdout, True)),
                   threading.Thread(target=read_stream, args=(process.stderr, False))]
        for reader in readers:
            reader.start()
        while True:
            try:
                process.wait(timeout=15)
                break
            except subprocess.TimeoutExpired:
                print("Still running: " + " ".join(args[:4]), flush=True)
        for reader in readers:
            reader.join()
    if process.returncode:
        raise RuntimeError(f"Command failed: {args}. See dowody/commands.txt")
    return "".join(output)


def aws(*args):
    output = command("docker", "compose", "exec", "-T", "localstack", "awslocal", "--region", "us-east-1", *args)
    return json.loads(output) if output.strip() else {}


def copy(source, target):
    command("docker", "compose", "cp", str(source), "localstack:/tmp/" + target)


def upload(path, bucket, key, content_type):
    copy(path, key)
    aws("s3api", "put-object", "--bucket", bucket, "--key", key,
        "--body", "/tmp/" + key, "--content-type", content_type)


def fetch(url, expected_status, expected_text, label):
    try:
        response = urllib.request.urlopen(url, timeout=60)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = response.read().decode("utf-8")
        content_type = response.headers.get("Content-Type", "")
        with (EVIDENCE / "http.txt").open("a", encoding="utf-8") as log:
            log.write(f"\n{label}\nGET {url}\nHTTP {response.status}\nContent-Type: {content_type}\n{body}\n")
        assert response.status == expected_status, (label, response.status)
        assert expected_text in body, label
        if expected_status == 200 and label != "CSS":
            assert "text/html" in content_type, content_type
        return body


def main():
    BUILD.mkdir(exist_ok=True)
    EVIDENCE.mkdir(exist_ok=True)
    (EVIDENCE / "commands.txt").write_text("Actual deployment commands; dummy AWS credentials inside awslocal.\n", encoding="utf-8")
    (EVIDENCE / "http.txt").write_text("Actual HTTP responses.\n", encoding="utf-8")
    command("docker", "compose", "up", "-d", "--wait")
    command("docker", "compose", "images")
    # Download the runtime before Lambda's short activation waiter starts.
    command("docker", "pull", "public.ecr.aws/lambda/python:3.12")
    buckets = {item["Name"] for item in aws("s3api", "list-buckets")["Buckets"]}
    for bucket in (STATIC, TEMPLATES):
        if bucket not in buckets:
            aws("s3api", "create-bucket", "--bucket", bucket)
    copy(ROOT / "bucket-policy.json", "bucket-policy.json")
    aws("s3api", "put-bucket-policy", "--bucket", STATIC, "--policy", "file:///tmp/bucket-policy.json")
    aws("s3api", "put-bucket-website", "--bucket", STATIC,
        "--website-configuration", '{"IndexDocument":{"Suffix":"index.html"}}')
    final_html = (ROOT / "www/index.html").read_text(encoding="utf-8")
    initial_html = final_html.replace("Aktualizacja: raport uwzględnia najnowsze koszyki.", "Pierwsza wersja raportu koszyków.")
    (BUILD / "index.html").write_text(initial_html, encoding="utf-8")
    upload(BUILD / "index.html", STATIC, "index.html", "text/html; charset=utf-8")
    upload(ROOT / "www/style.css", STATIC, "style.css", "text/css; charset=utf-8")
    website = f"http://{STATIC}.s3-website.localhost.localstack.cloud:4566/"
    fetch(website, 200, "Pierwsza wersja", "S3 before update")
    upload(ROOT / "www/index.html", STATIC, "index.html", "text/html; charset=utf-8")
    fetch(website, 200, "Aktualizacja:", "S3 after update")
    fetch(website + "style.css", 200, "#dc9f3c", "CSS")
    final_template = (ROOT / "template.html").read_text(encoding="utf-8")
    (BUILD / "template.html").write_text(final_template.replace("Aktualizacja: raport uwzględnia najnowsze koszyki.", "Pierwsza wersja raportu koszyków."), encoding="utf-8")
    upload(BUILD / "template.html", TEMPLATES, "template.html", "text/html; charset=utf-8")
    with zipfile.ZipFile(BUILD / "function.zip", "w") as archive:
        archive.write(ROOT / "function/handler.py", "handler.py")
    copy(BUILD / "function.zip", "function.zip")
    roles = {item["RoleName"] for item in aws("iam", "list-roles")["Roles"]}
    if "uwb-lambda-role" not in roles:
        aws("iam", "create-role", "--role-name", "uwb-lambda-role", "--assume-role-policy-document",
            json.dumps({"Version":"2012-10-17", "Statement":[{"Effect":"Allow", "Principal":{"Service":"lambda.amazonaws.com"}, "Action":"sts:AssumeRole"}]}))
    aws("iam", "put-role-policy", "--role-name", "uwb-lambda-role", "--policy-name", "ReadTemplate", "--policy-document",
        json.dumps({"Version":"2012-10-17", "Statement":[{"Effect":"Allow", "Action":"s3:GetObject", "Resource":f"arn:aws:s3:::{TEMPLATES}/template.html"}]}))
    functions = {item["FunctionName"] for item in aws("lambda", "list-functions")["Functions"]}
    if FUNCTION in functions:
        aws("lambda", "update-function-code", "--function-name", FUNCTION, "--zip-file", "fileb:///tmp/function.zip")
        aws("lambda", "wait", "function-updated-v2", "--function-name", FUNCTION)
    else:
        aws("lambda", "create-function", "--function-name", FUNCTION, "--runtime", "python3.12", "--handler", "handler.handler",
            "--role", "arn:aws:iam::000000000000:role/uwb-lambda-role", "--zip-file", "fileb:///tmp/function.zip",
            "--timeout", "20", "--environment", json.dumps({"Variables":{"TEMPLATE_BUCKET":TEMPLATES}}))
        aws("lambda", "wait", "function-active-v2", "--function-name", FUNCTION)
    configs = aws("lambda", "list-function-url-configs", "--function-name", FUNCTION)["FunctionUrlConfigs"]
    if configs:
        url = configs[0]["FunctionUrl"]
    else:
        url = aws("lambda", "create-function-url-config", "--function-name", FUNCTION, "--auth-type", "NONE")["FunctionUrl"]
        aws("lambda", "add-permission", "--function-name", FUNCTION, "--statement-id", "PublicFunctionUrl", "--action", "lambda:InvokeFunctionUrl", "--principal", "*", "--function-url-auth-type", "NONE")
        aws("lambda", "add-permission", "--function-name", FUNCTION, "--statement-id", "PublicInvokeViaUrl", "--action", "lambda:InvokeFunction", "--principal", "*", "--invoked-via-function-url")
    fetch(url + "?imie=Ola", 200, "Raport dla Ola", "Lambda before template update")
    upload(ROOT / "template.html", TEMPLATES, "template.html", "text/html; charset=utf-8")
    for name in ("Ola", "Jan"):
        body = fetch(url + "?imie=" + name, 200, "Raport dla " + name, "Lambda " + name)
        assert "Aktualizacja:" in body
    fetch(url, 400, "Podaj", "Missing name")
    fetch(url + "?imie=", 400, "Podaj", "Empty name")
    fetch(url + "?imie=" + urllib.parse.quote('<script>alert(1)</script>'), 200, "&lt;script&gt;", "HTML escaping")
    aws("s3api", "get-object", "--bucket", TEMPLATES, "--key", "template.html", "/tmp/readback.html")
    command("docker", "compose", "cp", "localstack:/tmp/readback.html", str(EVIDENCE / "template-from-s3.html"))
    assert "{{IMIE}}" in (EVIDENCE / "template-from-s3.html").read_text(encoding="utf-8")
    urls = {"s3": website, "ola": url + "?imie=Ola", "jan": url + "?imie=Jan", "missing":url}
    (EVIDENCE / "urls.json").write_text(json.dumps(urls, indent=2), encoding="utf-8")
    print(json.dumps(urls, indent=2))
    print("HTTP checks passed. Capture browser screenshots and complete dowody/02-s3-lambda.md.")


if __name__ == "__main__":
    main()
