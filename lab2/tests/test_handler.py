import importlib.util
import io
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import Mock, patch

# No AWS access: unit tests deliberately use a fake S3 client.
fake_boto3 = types.ModuleType("boto3")
fake_boto3.client = Mock()
sys.modules["boto3"] = fake_boto3
spec = importlib.util.spec_from_file_location("handler", Path(__file__).resolve().parents[1] / "function/handler.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class HandlerTests(unittest.TestCase):
    def test_missing_and_blank_names(self):
        for query in (None, {}, {"imie": ""}, {"imie": "  "}):
            with self.subTest(query=query):
                self.assertEqual(module.handler({"queryStringParameters": query}, None)["statusCode"], 400)

    @patch.dict(os.environ, {"TEMPLATE_BUCKET": "test-template"})
    def test_escaping_and_fresh_template(self):
        s3 = fake_boto3.client.return_value
        s3.get_object.side_effect = [
            {"Body": io.BytesIO(b"<h1>Raport dla {{IMIE}}</h1>")},
            {"Body": io.BytesIO(b"<h1>Raport dla {{IMIE}}</h1><p>Updated</p>")},
        ]
        result = module.handler({"queryStringParameters": {"imie": '<b>Ola & Jan</b>'}}, None)
        self.assertEqual(result["statusCode"], 200)
        self.assertEqual(result["headers"]["Content-Type"], "text/html; charset=utf-8")
        self.assertIn("&lt;b&gt;Ola &amp; Jan&lt;/b&gt;", result["body"])
        second = module.handler({"queryStringParameters": {"imie": "Jan"}}, None)
        self.assertIn("Updated", second["body"])
        self.assertEqual(s3.get_object.call_count, 2)
        s3.put_object.assert_not_called()


if __name__ == "__main__":
    unittest.main()
